"""薦めた記録を集計し、どんな豆を足すとよいかを表にする。

uv run python scripts/analyze_log.py [記録のファイルかフォルダー ...]
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from coffee_app.labels import (
    AROMAS,
    BUDGET_LABELS,
    FLAVORS,
    PRICE_ORDERS,
    TASTES,
)
from coffee_app.main import BEANS_PATH, DEFAULT_LOG_PATH
from coffee_recommender import Bean, Taste, load_beans

ENOUGH_FITS = 2
ENOUGH_PICKS = 3

ROWS = {"苦み寄り": 1, "中くらい": 0, "酸味寄り": -1}
COLUMNS = {"どっしり寄り": -1, "中くらい": 0, "さらっと寄り": 1}


def read_lines(path: Path) -> list[str]:
    """フォルダーなら、中の記録を名前(日時)の順に全部読む。"""
    files = sorted(path.rglob("*.json*")) if path.is_dir() else [path]
    return [line for f in files for line in f.read_text("utf-8").splitlines()]


def load(paths: list[Path]) -> tuple[list[dict], list[dict]]:
    """地図で聞いた記録と、6つの瓶で聞いていた頃の記録に分ける。

    同じ相談で同じ答えの記録は、最後の1件だけを使う。
    """
    entries = {}
    for line in (line for path in paths for line in read_lines(path)):
        entry = json.loads(line)
        asked = ("conversation_id", "taste", "aromas", "likes", "dislikes", "budget")
        key = [entry.get(k) for k in (*asked, "price_order", "waivers", "tweak")]
        entries[json.dumps(key)] = entry
    current = [e for e in entries.values() if "taste" in e]
    return current, [e for e in entries.values() if "taste" not in e]


def place(entry: dict) -> str:
    return TASTES[entry["taste"]].name


def has_detour(entry: dict) -> bool:
    return any(pick["role"] == "detour" for pick in entry["picks"])


def is_open(entry: dict) -> bool:
    return entry["taste"] == Taste.UNKNOWN and not entry["aromas"]


def is_short(entry: dict) -> bool:
    if len(entry["picks"]) < ENOUGH_PICKS:
        return True
    if is_open(entry):
        return False
    missing_detour = Taste(entry["taste"]).is_zone and not has_detour(entry)
    return entry["fit_count"] < ENOUGH_FITS or missing_detour


def table(title: str, header: list[str], rows: list[list]) -> None:
    print(f"\n## {title}\n")
    if not rows:
        print("該当なし")
        return
    print(f"| {' | '.join(header)} |")
    print(f"|{' --- |' * len(header)}")
    for row in rows:
        print(f"| {' | '.join(map(str, row))} |")


def map_rows(beans: list[Bean]) -> list[list]:
    """販売中の豆が地図のどこに何件あるか。0件の場所は足す豆の候補。"""

    def sign(value: float) -> int:
        return (value > 0) - (value < 0)

    placed = Counter(
        (sign(b.y), sign(b.x)) for b in beans if b.x is not None and b.y is not None
    )
    return [
        [row, *(placed[y, x] or "0 候補" for x in COLUMNS.values())]
        for row, y in ROWS.items()
    ]


def gap_rows(entries: list[dict]) -> list[list]:
    groups = defaultdict(list)
    for entry in entries:
        answers = [place(entry), entry["aromas"], entry["dislikes"], entry["budget"]]
        groups[json.dumps(answers)].append(entry)
    short = [group for group in groups.values() if is_short(group[-1])]
    short.sort(key=lambda group: (-len(group), group[-1]["fit_count"]))
    return [
        [
            len(group),
            place(latest := group[-1]),
            "、".join(AROMAS[a] for a in latest["aromas"]) or "おまかせ",
            "、".join(FLAVORS[f] for f in latest["dislikes"]) or "特になし",
            BUDGET_LABELS[latest["budget"]],
            "-" if is_open(latest) else latest["fit_count"],
            "-" if is_open(latest) else latest["partial_fit_count"],
            len(latest["picks"]),
            "あり" if has_detour(latest) else "なし",
        ]
        for group in short
    ]


def main() -> None:
    paths = [Path(arg) for arg in sys.argv[1:]] or [DEFAULT_LOG_PATH]
    beans = [b for b in load_beans(BEANS_PATH) if b.in_stock]
    table("地図の場所ごとの、販売中の豆の数", ["", *COLUMNS], map_rows(beans))
    unplaced = sum(b.x is None or b.y is None for b in beans)
    print(f"\nほかに、縦か横の記載がなく場所が決まらない豆が{unplaced}件あります。")

    if missing := [str(path) for path in paths if not path.exists()]:
        raise SystemExit(f"\n記録がまだありません: {'、'.join(missing)}")
    entries, old = load(paths)
    answers = [e for e in entries if not e["waivers"] and e["tweak"] is None]

    conversations = len({e["conversation_id"] for e in entries})
    print(f"\n相談 {conversations}回、おすすめの表示 {len(entries)}回")
    if old:
        print(
            f"ほかに、6つの瓶で味を聞いていた頃の記録が{len(old)}件あります。集計には入れません。"
        )
    table(
        "豆を足すとよい条件",
        [
            "回数",
            "地図の場所",
            "好きな香り",
            "苦手なもの",
            "予算",
            "合う豆",
            "やや合う豆",
            "薦めた数",
            "寄り道",
        ],
        gap_rows(answers),
    )
    table(
        "地図で選ばれた場所",
        ["場所", "回数"],
        [list(row) for row in Counter(map(place, answers)).most_common()],
    )
    aromas = Counter(a for e in answers for a in e["aromas"])
    table(
        "好きな香りに選ばれた回数",
        ["香り", "回数"],
        [[AROMAS[a], n] for a, n in aromas.most_common()],
    )
    dislikes = Counter(f for e in answers for f in e["dislikes"])
    table(
        "苦手なものに選ばれた回数",
        ["苦手なもの", "回数"],
        [[FLAVORS[f], n] for f, n in dislikes.most_common()],
    )
    budgets = Counter((e["budget"], e["price_order"]) for e in answers)
    table(
        "予算と価格の好みに選ばれた回数",
        ["予算", *PRICE_ORDERS.values()],
        [
            [label, *(budgets[yen, p] for p in PRICE_ORDERS)]
            for yen, label in BUDGET_LABELS.items()
        ],
    )
    picks = Counter((p["id"], p["name"]) for e in entries for p in e["picks"])
    table(
        "薦めた回数が多い豆",
        ["No", "豆", "回数"],
        [[*bean, n] for bean, n in picks.most_common(10)],
    )


if __name__ == "__main__":
    main()
