"""マスターの言葉。Gemini が使えない時は定型文で答える。"""

import json
import logging
import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

import httpx
from pydantic import BaseModel, ValidationError

from coffee_recommender import (
    Bean,
    Lowered,
    Order,
    Recommendation,
    Relaxation,
    Role,
    Table,
    Taste,
    Tweak,
    WaiverKind,
)

from .labels import (
    AROMAS,
    BUDGET_LABELS,
    FLAVORS,
    PRICE_ORDERS,
    TASTES,
    TWEAKS,
    aromas_in_menu_order,
    dislike_note,
    in_menu_order,
    position_text,
    reason_text,
    taste_words,
)

logger = logging.getLogger(__name__)

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
GEMINI_MODEL = "gemini-3.8-flash"
GEMINI_API_REVISION = "2026-05-20"
GEMINI_TIMEOUT_SECONDS = 12


class TableStep(StrEnum):
    DETAIL = "detail"
    BUDGET = "budget"


@dataclass(frozen=True)
class TableScene:
    step: TableStep
    order: Order
    table: Table


@dataclass(frozen=True)
class ResultScene:
    order: Order
    recommendation: Recommendation


Scene = TableScene | ResultScene


class BeanReason(BaseModel):
    bean_id: int
    text: str


class Speech(BaseModel):
    headline: str
    note: str
    reasons: list[BeanReason]


class Words(Speech):
    source: Literal["gemini", "template"]


class UnusableSpeech(Exception):
    """Gemini の返事が、画面に出せる条件を満たさない。"""


class Master:
    def __init__(self, api_key: str | None, client: httpx.Client):
        self._api_key = api_key
        self._client = client

    def speak(self, scene: Scene) -> Words:
        template = _template(scene)
        if self._api_key:
            try:
                speech = self._ask_gemini(scene, template)
                return Words(source="gemini", **speech.model_dump())
            except (httpx.HTTPError, UnusableSpeech) as error:
                logger.warning("Gemini の言葉を使えないため定型文にします: %s", error)
        return Words(source="template", **template.model_dump())

    def _ask_gemini(self, scene: Scene, template: Speech) -> Speech:
        facts = json.dumps(_facts(scene, template), ensure_ascii=False)
        response = self._client.post(
            GEMINI_URL,
            headers={
                "x-goog-api-key": self._api_key,
                "Api-Revision": GEMINI_API_REVISION,
            },
            json={
                "model": GEMINI_MODEL,
                "system_instruction": INSTRUCTION,
                "input": facts,
                "store": False,
                "generation_config": {"thinking_level": "low"},
                "response_format": {
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": Speech.model_json_schema(),
                },
            },
            timeout=GEMINI_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return _check(_read_speech(response), facts, template)


INSTRUCTION = """\
あなたは喫茶店のマスターです。白髪に丸眼鏡、口ひげの、穏やかで丁寧な人です。
渡された JSON の事実だけを使い、お客様にかける言葉を日本語で書いてください。

- headline は45字以内、note は70字以内、reasons の text は1件90字以内。
- 「見本」は同じ場面の定型文です。伝える内容は見本にそろえ、言い回しを自然にしてください。
- note が質問で終わる見本なら、同じ質問で終えてください。
- reasons は「おすすめ」にある豆の bean_id ごとに1件ずつ書きます。おすすめがなければ空にします。
- 味、産地、価格、件数は、JSON にないことを書かないでください。順位も変えないでください。
- 絵文字、箇条書き、英語の前置きは使わないでください。
"""

LIMITS = {"headline": 60, "note": 100, "reason": 130}


def _read_speech(response: httpx.Response) -> Speech:
    try:
        text = "".join(
            part["text"]
            for step in response.json()["steps"]
            if step["type"] == "model_output"
            for part in step["content"]
            if part["type"] == "text"
        )
        return Speech.model_validate_json(text)
    except (KeyError, TypeError, ValueError, ValidationError) as error:
        raise UnusableSpeech("返事の形が違います") from error


def _check(speech: Speech, facts: str, template: Speech) -> Speech:
    wanted = sorted(reason.bean_id for reason in template.reasons)
    if sorted(reason.bean_id for reason in speech.reasons) != wanted:
        raise UnusableSpeech("薦めた豆と理由が1対1になっていません")
    texts = [("headline", speech.headline), ("note", speech.note)]
    texts += [("reason", reason.text) for reason in speech.reasons]
    for kind, text in texts:
        if not text.strip() or len(text) > LIMITS[kind]:
            raise UnusableSpeech(f"{kind} の長さが範囲外です")
        if invented := _numbers(text) - _numbers(facts):
            raise UnusableSpeech(f"渡していない数字があります: {sorted(invented)}")
    return speech


def _numbers(text: str) -> set[int]:
    plain = re.sub(r"(?<=\d),(?=\d{3})", "", unicodedata.normalize("NFKC", text))
    return {int(number) for number in re.findall(r"\d+", plain)}


def _facts(scene: Scene, template: Speech) -> dict:
    order = scene.order
    answers = {
        "好きな味": TASTES[order.taste].name,
        "好きな香り": [AROMAS[a] for a in aromas_in_menu_order(order.aromas)]
        or "おまかせ",
        "苦手なもの": [FLAVORS[f] for f in in_menu_order(order.dislikes)] or "特になし",
        "100gの予算": BUDGET_LABELS[order.budget],
        "価格の好み": PRICE_ORDERS[order.price_order],
        "続けての相談": TWEAKS[order.tweak] if order.tweak else None,
    }
    sample = template.model_dump()
    match scene:
        case TableScene(step=step, table=table):
            return {
                "場面": STEP_NAMES[step],
                "答え": answers,
                "台の豆": [
                    {
                        "名前": b.name,
                        "味": taste_words(b, order),
                        "100g価格": b.price_per_100g,
                    }
                    for b in table.stage
                ],
                "下げた豆": _lowered_facts(table.lowered),
                "見本": sample,
            }
        case ResultScene(recommendation=recommendation):
            return {
                "場面": "おすすめを伝える",
                "答え": answers,
                "おすすめ": [
                    {
                        "bean_id": p.bean.id,
                        "名前": p.bean.name,
                        "役割": ROLE_NAMES[p.role],
                        "味と根拠の語": {
                            FLAVORS[f]: p.bean.evidence[f]
                            for f, score in p.bean.scores.items()
                            if score
                        },
                        "地図の位置": position_text(p.bean),
                        "100g価格": p.bean.price_per_100g,
                        "苦手なもの": dislike_note(p.bean, order),
                    }
                    for p in recommendation.picks
                ],
                "下げた豆": _lowered_facts(recommendation.lowered),
                "見本": sample,
            }


def _lowered_facts(lowered: tuple[Lowered, ...]) -> list[dict]:
    return [
        {"名前": item.bean.name, "理由": [reason_text(r) for r in item.reasons]}
        for item in lowered
    ]


STEP_NAMES = {
    TableStep.DETAIL: "好きな香りと苦手なものを聞く",
    TableStep.BUDGET: "予算を聞く",
}

ROLE_NAMES = {
    Role.BEST: "いちばんのおすすめ",
    Role.NEAR: "味の近いもう一品",
    Role.DETOUR: "少し違う味の寄り道",
    Role.VARIETY: "味の違う一品",
}


def _template(scene: Scene) -> Speech:
    match scene:
        case TableScene(step=TableStep.DETAIL, order=order, table=table):
            return Speech(
                headline=_map_headline(order, table),
                note="好きな香りと、苦手なものを教えてください。",
                reasons=[],
            )
        case TableScene(step=TableStep.BUDGET, table=table):
            return Speech(
                headline=_lowered_headline(table),
                note="100gのご予算と、価格のお好みを教えてください。",
                reasons=[],
            )
        case ResultScene(order=order, recommendation=recommendation):
            return _result_template(order, recommendation)


def _map_headline(order: Order, table: Table) -> str:
    if order.taste is Taste.UNKNOWN:
        return f"では、味の違う豆を{len(table.stage)}つ。棚から出してきました。"
    if not table.stage:
        return "そのお味に近い豆が、いま棚にありません。"
    name = TASTES[order.taste].name
    place = f"「{name}」のような味" if order.taste.is_zone else "そのあたりのお味"
    return f"{place}なら、この{len(table.stage)}つ。棚から出してきました。"


def _lowered_headline(table: Table) -> str:
    if not table.stage:
        return "苦手なものを外すと、台に豆が残りませんでした。"
    if not table.lowered:
        return f"いまの候補は、この{len(table.stage)}つです。"
    first, *rest = table.lowered
    others = f"など{len(table.lowered)}つ" if rest else ""
    return f"{first.bean.name}{others}は苦手なものに当たるので、いったん下げますね。"


def _result_template(order: Order, recommendation: Recommendation) -> Speech:
    picks = recommendation.picks
    detour = next((p.bean for p in picks if p.role is Role.DETOUR), None)
    if not picks:
        headline = "あいにく、条件に合う豆がありません。"
    elif order.tweak and not recommendation.tweak_changed_picks:
        headline = {
            Tweak.MORE_BITTER: "苦めで選び直しても、同じ豆になりました。",
            Tweak.CHEAPER: "いまの豆が、いちばんお求めやすいところです。",
        }[order.tweak]
    elif order.tweak:
        headline = {
            Tweak.MORE_BITTER: f"では、苦みのある順に{len(picks)}つ選び直しました。",
            Tweak.CHEAPER: f"では、お安い順に{len(picks)}つ選び直しました。",
        }[order.tweak]
    else:
        headline = f"お待たせしました。おすすめはこの{len(picks)}つです。"

    if picks and not order.is_open and not recommendation.fit_count:
        note = "いまの条件にぴったりの豆はなく、近いものから選びました。"
    elif recommendation.relaxations:
        note = "条件を少し緩めると、お薦めできる豆が増えます。"
    elif len(picks) < 3:
        note = "ほかに味の合う豆が見つからず、無理には足していません。"
    elif detour:
        note = f"{detour.name}は、少し違う味の寄り道です。"
    elif not order.is_open:
        note = "お好みに近い豆で3つそろえました。"
    else:
        note = "味の違う豆を選びました。飲み比べてみてください。"
    return Speech(
        headline=headline,
        note=note,
        reasons=[
            BeanReason(bean_id=p.bean.id, text=_reason_template(p.bean, p.role, order))
            for p in picks
        ],
    )


def relaxation_text(relaxation: Relaxation) -> str:
    match relaxation.change:
        case WaiverKind.BUDGET if relaxation.budget is None:
            change = "ご予算にこだわらなければ"
        case WaiverKind.BUDGET:
            change = f"ご予算を{relaxation.budget:,}円までにすると"
        case WaiverKind.DISLIKE:
            change = f"苦手なものから「{FLAVORS[relaxation.flavor]}」を外すと"
    return f"{change}、{relaxation.pick_count}つお薦めできます。"


def _reason_template(bean: Bean, role: Role, order: Order) -> str:
    parts = [position_text(bean) or "苦みや酸味、口当たりの記載がない豆です"]
    liked = [
        AROMAS[a] for a in aromas_in_menu_order(order.aromas) if bean.aroma_score(a)
    ]
    if role is Role.DETOUR:
        parts.append("お好みとは少し違う一杯です")
    if liked:
        parts.append(f"お好きな「{'」「'.join(liked)}」にも触れています")
    parts.append(f"味の記載は、{'、'.join(taste_words(bean, order))}")
    return "。".join(parts) + "。"
