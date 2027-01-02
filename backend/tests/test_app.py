import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import httpx
import pytest
from botocore.exceptions import ClientError
from fastapi.testclient import TestClient

from coffee_app.cloud import S3Shelf, read_secrets
from coffee_app.entrance import Entrance
from coffee_app.journal import FileShelf, Journal
from coffee_app.main import create_app
from coffee_app.words import Master

ANALYZE = Path(__file__).resolve().parents[1] / "scripts" / "analyze_log.py"
CONVERSATION = "3f1c1d52-0c55-4b0e-9d5b-0f4f3f6a7c11"


DARK = "bitter_rich"
BERRY = "sour_rich"
LEMON = "sour_light"


def answers(taste=DARK, aromas=(), dislikes=(), budget=None, **rest) -> dict:
    return {
        "taste": taste,
        "aromas": list(aromas),
        "dislikes": list(dislikes),
        "budget": budget,
        **rest,
    }


ORDER = answers(dislikes=["sour"], budget=800)


def analyze(*paths) -> str:
    done = subprocess.run(
        [sys.executable, ANALYZE, *paths], capture_output=True, text=True, check=True
    )
    return done.stdout


class FakeGemini:
    """Gemini の代わりに返事をし、受け取った依頼を残す。"""

    def __init__(self):
        self.requests: list[httpx.Request] = []
        self.reply = lambda request: httpx.Response(500)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.reply(request)

    def says(self, speech: dict | str) -> None:
        text = (
            speech
            if isinstance(speech, str)
            else json.dumps(speech, ensure_ascii=False)
        )
        body = {
            "status": "completed",
            "steps": [
                {"type": "thought", "signature": "x"},
                {"type": "model_output", "content": [{"type": "text", "text": text}]},
            ],
        }
        self.reply = lambda request: httpx.Response(200, json=body)


@pytest.fixture
def log_path(tmp_path):
    return tmp_path / "logs" / "recommendations.jsonl"


@pytest.fixture
def gemini():
    return FakeGemini()


@pytest.fixture
def start(real_beans, gemini, log_path):
    def start(api_key=None, shelf=None, entrance=None) -> TestClient:
        client = httpx.Client(transport=httpx.MockTransport(gemini))
        journal = Journal(shelf or FileShelf(log_path))
        return TestClient(
            create_app(real_beans, Master(api_key, client), journal, entrance),
            base_url="https://testserver",
        )

    return start


def ask_recommendation(client, order=ORDER, conversation=CONVERSATION) -> dict:
    response = client.post(
        "/api/recommendation", json={"conversation_id": conversation, "order": order}
    )
    assert response.status_code == 200
    return response.json()


def ask_words(client, step="result", order=ORDER) -> dict:
    response = client.post("/api/words", json={"step": step, "order": order})
    assert response.status_code == 200
    return response.json()


def good_speech(client) -> dict:
    picks = ask_recommendation(client)["picks"]
    return {
        "headline": "お待たせしました。",
        "note": "ゆっくりどうぞ。",
        "reasons": [
            {"bean_id": p["bean"]["id"], "text": "香ばしい豆です。"} for p in picks
        ],
    }


def test_選択肢は_地図と_選んだ側ごとの香りと_苦手の候補と_予算(start):
    menu = start().get("/api/menu").json()

    tastes = {t["name"]: t for t in menu["tastes"]}
    assert [name for name, t in tastes.items() if t["hint"]] == [
        "濃いビターチョコ",
        "香ばしい麦茶",
        "濃いベリージュース",
        "レモンティー",
    ]
    assert {
        name: (
            [a["id"] for a in t["aromas"]],
            [d["id"] for d in t["disliked_tastes"]],
        )
        for name, t in tastes.items()
    } == {
        "濃いビターチョコ": (["nutty", "roasted", "spicy"], ["sour"]),
        "香ばしい麦茶": (["nutty", "roasted", "spicy"], ["sour", "rich"]),
        "濃いベリージュース": (["citrus_floral", "berry", "winey"], ["bitter"]),
        "レモンティー": (["citrus_floral", "berry", "winey"], ["bitter", "rich"]),
        "真ん中くらい": (["fruity", "nutty", "spicy"], []),
        "よく分からない": (["fruity", "nutty", "spicy"], ["bitter", "sour", "rich"]),
    }
    assert [d["id"] for d in menu["disliked_aromas"]] == [
        "fruity",
        "nutty",
        "spicy",
        "roasted",
    ]
    assert [b["label"] for b in menu["budgets"]] == [
        "800円まで",
        "1,000円まで",
        "1,200円まで",
        "2,000円まで",
        "こだわらない",
    ]
    assert menu["checked_on"] == "2027-01-01"


def test_下げた豆の理由と_台に戻した後の順位(start):
    client = start()
    order = answers(budget=800)

    lowered = client.post("/api/table", json=order).json()["lowered"]
    assert [(x["bean"]["id"], x["reasons"]) for x in lowered] == [
        (17, ["ご予算を30円超えます"]),
    ]

    waivers = [w for item in lowered for w in item["waivers"]]
    restored = ask_recommendation(client, {**order, "waivers": waivers})
    assert restored["lowered"] == []
    assert [(w["bean"]["id"], w["rank"]) for w in restored["waiting"]] == [
        (17, 4),
    ]


def test_おすすめの豆には苦手なものの記載の有無が付く(start):
    order = answers(BERRY, dislikes=["nutty"])
    picks = ask_recommendation(start(), order)["picks"]

    notes = {p["bean"]["id"]: p["bean"]["dislike_note"] for p in picks}
    assert "苦手な「ナッツやチョコの香り」は記載なし" in notes.values()
    assert all("主な特徴" not in note for note in notes.values())


@pytest.mark.parametrize(
    "change",
    [
        {"dislikes": ["bitter"]},
        {"budget": 500},
        {"aromas": ["berry"]},
        {"aromas": ["x"]},
        {"taste": "somewhere"},
    ],
)
def test_仕様にない答えは422で断る(start, change):
    body = {"conversation_id": CONVERSATION, "order": {**ORDER, **change}}
    assert start().post("/api/recommendation", json=body).status_code == 422


class Testマスターの言葉:
    def test_キーがなければ通信せず定型文で答える(self, start, gemini):
        client = start()

        words = ask_words(client)

        assert words["source"] == "template"
        assert [r["bean_id"] for r in words["reasons"]] == [
            r["bean_id"] for r in good_speech(client)["reasons"]
        ]
        assert gemini.requests == []

    def test_Geminiの言葉を使い_順位と豆は変えない(self, start, gemini):
        client = start("test-key")
        speech = good_speech(client)
        gemini.says(speech)

        assert ask_words(client) == {**speech, "source": "gemini"}

    @pytest.mark.parametrize("step", ["detail", "budget"])
    def test_途中の画面ではキーがあっても通信せず定型文で答える(
        self, start, gemini, step
    ):
        assert ask_words(start("test-key"), step=step)["source"] == "template"
        assert gemini.requests == []

    def test_Geminiには保存しない指定と仕様のモデルで送る(self, start, gemini):
        client = start("test-key")
        gemini.says(good_speech(client))
        ask_words(client)

        [request] = gemini.requests
        body = json.loads(request.content)
        assert request.headers["x-goog-api-key"] == "test-key"
        assert body["model"] == "gemini-3.8-flash"
        assert body["store"] is False
        assert "ハウスブレンド" in body["input"]
        assert "濃いビターチョコ" in body["input"]

    @pytest.mark.parametrize(
        "spoil",
        [
            lambda s: {**s, "reasons": s["reasons"][:-1]},
            lambda s: {**s, "headline": "100g 555円の豆です。"},
            lambda s: {**s, "note": ""},
            lambda s: {**s, "headline": "あ" * 200},
            lambda s: "こちらです",
        ],
        ids=["理由が足りない", "渡していない価格", "空", "長すぎる", "JSONではない"],
    )
    def test_画面に出せない返事なら定型文にする(self, start, gemini, spoil):
        client = start("test-key")
        gemini.says(spoil(good_speech(client)))

        assert ask_words(client)["source"] == "template"

    def test_つながらなければ定型文にする(self, start, gemini):
        def timeout(request):
            raise httpx.ConnectTimeout("timeout", request=request)

        gemini.reply = timeout

        assert ask_words(start("test-key"))["source"] == "template"

    def test_足りない時は緩めるとよい条件を伝える(self, start):
        order = answers(LEMON, budget=800)
        client = start()

        assert ask_recommendation(client, order)["relaxations"] == [
            "ご予算を1,000円までにすると、3つお薦めできます。"
        ]
        assert "緩める" in ask_words(client, order=order)["note"]

    @pytest.mark.parametrize(
        ("taste", "opening"),
        [
            (LEMON, "「レモンティー」のような味なら"),
            ("middle", "そのあたりのお味なら"),
            ("unknown", "では、味の違う豆を"),
        ],
        ids=["区画", "真ん中", "分からない"],
    )
    def test_地図の答えに合わせて呼びかける(self, start, taste, opening):
        words = ask_words(start(), "detail", answers(taste))

        assert words["headline"].startswith(opening)

    def test_苦手なもので下げた豆を伝える(self, start):
        words = ask_words(start(), "budget", answers(LEMON, dislikes=["nutty"]))

        assert "ブラジル バウー農園" in words["headline"]
        assert "苦手なもの" in words["headline"]

    def test_ぴったりの豆がない時は_近い豆だと正直に伝える(self, start):
        words = ask_words(start(), order=answers("bitter_light"))

        assert (
            words["note"] == "いまの条件にぴったりの豆はなく、近いものから選びました。"
        )


class Test薦めた記録:
    def test_答えと薦めた豆と候補の数を1行ずつ残す(self, start, log_path):
        client = start()
        ask_recommendation(client, answers(LEMON, ["berry"], ["bitter"], 800))
        ask_recommendation(client, answers("middle"))

        first, second = [
            json.loads(line) for line in log_path.read_text("utf-8").splitlines()
        ]
        assert datetime.fromisoformat(first.pop("at")).tzinfo is not None
        assert first == {
            "conversation_id": CONVERSATION,
            "taste": "sour_light",
            "aromas": ["berry"],
            "dislikes": ["bitter"],
            "budget": 800,
            "price_order": "low_first",
            "waivers": [],
            "tweak": None,
            "picks": [
                {
                    "id": 5,
                    "name": "ブラジル バウー農園",
                    "role": "best",
                    "price_per_100g": 756,
                },
                {
                    "id": 18,
                    "name": "takechiyoブレンド",
                    "role": "detour",
                    "price_per_100g": 680,
                },
            ],
            "fit_count": 1,
            "partial_fit_count": 0,
            "bean_count": 48,
            "beans_checked_on": "2027-01-01",
        }
        assert second["taste"] == "middle"

    def test_書き込めなくても薦める(self, start, log_path):
        log_path.parent.write_text("フォルダーを作れない")

        assert ask_recommendation(start())["picks"]

    def test_集計は_足りない条件を相談の数で並べ_同じ表示を重ねて数えない(
        self, start, log_path
    ):
        client = start()
        few = answers(LEMON, ["berry"], ["bitter"], 800)
        for conversation in (
            CONVERSATION,
            CONVERSATION,
            CONVERSATION.replace("3f", "aa"),
        ):
            ask_recommendation(client, few, conversation)
        ask_recommendation(client, answers())

        output = analyze(log_path)

        assert "相談 2回、おすすめの表示 3回" in output
        gaps = output.split("## 豆を足すとよい条件")[1].split("##")[0]
        assert (
            "| 2 | レモンティー | ベリーやぶどう | ビターチョコのような苦み "
            "| 800円まで | 1 | 0 | 2 | あり |" in gaps
        )
        assert "濃いビターチョコ" not in gaps

    def test_集計は_区画と_真ん中と_分からないを分けて数える(self, start, log_path):
        client = start()
        for i, taste in enumerate([DARK, DARK, "middle", "unknown"]):
            ask_recommendation(client, answers(taste), CONVERSATION[:-1] + str(i))

        output = analyze(log_path)

        places = output.split("## 地図で選ばれた場所")[1].split("##")[0]
        assert "| 濃いビターチョコ | 2 |" in places
        assert "| 真ん中くらい | 1 |" in places
        assert "| よく分からない | 1 |" in places

    def test_集計は_6つの瓶で聞いていた頃の記録を混ぜない(self, start, log_path):
        ask_recommendation(start(), answers(budget=2000, price_order="high_first"))
        old = {
            "at": "2027-01-02T10:00:00+09:00",
            "conversation_id": "old",
            "likes": ["floral"],
            "budget": 2000,
            "dislikes": [],
            "waivers": [],
            "tweak": None,
            "picks": [],
            "fit_count": 0,
            "partial_fit_count": 0,
        }
        with log_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(old) + "\n")

        output = analyze(log_path)

        assert "頃の記録が1件あります" in output
        assert "相談 1回、おすすめの表示 1回" in output
        assert "| 2,000円まで | 0 | 1 |" in output

    def test_集計は_豆のない場所を足す豆の候補として出す(self, start, log_path):
        ask_recommendation(start())

        assert "| 苦み寄り | 13 | 0 候補 | 0 候補 |" in analyze(log_path)


class Test入口:
    PHRASE = "aoi-yane-no-kissaten"
    API = (
        ("GET", "/api/menu", None),
        ("POST", "/api/table", ORDER),
        ("POST", "/api/words", {"step": "result", "order": ORDER}),
        (
            "POST",
            "/api/recommendation",
            {"conversation_id": CONVERSATION, "order": ORDER},
        ),
    )

    @pytest.fixture
    def guarded(self, start) -> TestClient:
        other = "chiisana-hoshi-no-mise"
        return start(api_key="key", entrance=Entrance([self.PHRASE, other]))

    @pytest.mark.parametrize("cookie", [None, "あてずっぽう", PHRASE])
    def test_合言葉がなければどの_api_も断り_Geminiも記録も使わない(
        self, guarded, gemini, log_path, cookie
    ):
        headers = {"cookie": f"guest={cookie}".encode()} if cookie else {}
        for method, path, body in self.API:
            response = guarded.request(method, path, json=body, headers=headers)
            assert response.status_code == 401, path
        assert gemini.requests == []
        assert not log_path.exists()

    def test_合言葉を一度入れれば使える(self, guarded):
        assert self.enter(guarded, f" {self.PHRASE} ").status_code == 204
        for method, path, body in self.API:
            assert guarded.request(method, path, json=body).status_code == 200, path

    def test_違う合言葉は断る(self, guarded):
        assert self.enter(guarded, "chigau-aikotoba-desu").status_code == 401
        assert guarded.get("/api/menu").status_code == 401

    def test_クッキーは画面のプログラムから読めず_合言葉も入らない(self, guarded):
        cookie = self.enter(guarded, self.PHRASE).headers["set-cookie"]
        assert "HttpOnly" in cookie and "Secure" in cookie
        assert self.PHRASE not in cookie

    def test_外した人の合言葉は使えなくなる(self, start, guarded):
        self.enter(guarded, self.PHRASE)
        later = start(entrance=Entrance(["chiisana-hoshi-no-mise"]))
        later.cookies = guarded.cookies
        assert later.get("/api/menu").status_code == 401

    @pytest.mark.parametrize("phrases", [[], [""], ["mijikai"], [PHRASE, "mijikai"]])
    def test_合言葉がないか短ければ開店しない(self, phrases):
        with pytest.raises(ValueError):
            Entrance(phrases)

    @staticmethod
    def enter(client, phrase):
        return client.post("/api/entrance", json={"phrase": phrase})


class FakeS3:
    def __init__(self):
        self.files: dict[str, bytes] = {}

    def put_object(self, *, Bucket, Key, Body):
        self.files[f"{Bucket}/{Key}"] = Body


class TestAWS:
    def test_記録を1件ずつ別のファイルに置き_フォルダーごと集計できる(
        self, start, tmp_path
    ):
        s3 = FakeS3()
        client = start(shelf=S3Shelf("shelf", s3))
        ask_recommendation(client)
        ask_recommendation(client, answers("middle"))
        assert len(s3.files) == 2
        for name, body in s3.files.items():
            assert name.startswith("shelf/records/")
            (tmp_path / Path(name).name).write_bytes(body)
        assert "おすすめの表示 2回" in analyze(tmp_path)

    def test_S3に書けなくても薦める(self, start):
        class Broken:
            def put_object(self, **_):
                raise ClientError({"Error": {"Code": "AccessDenied"}}, "PutObject")

        assert ask_recommendation(start(shelf=S3Shelf("shelf", Broken())))["picks"]

    def test_秘密の値を_ページをまたいで読む(self):
        class Pages:
            def get_paginator(self, _):
                return self

            def paginate(self, **_):
                yield {"Parameters": [{"Name": "/coffee/gemini-api-key", "Value": "k"}]}
                yield {"Parameters": [{"Name": "/coffee/guests/me", "Value": "p"}]}

        assert read_secrets("/coffee", Pages()) == {
            "gemini-api-key": "k",
            "guests/me": "p",
        }
