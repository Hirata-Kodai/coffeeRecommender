from collections.abc import Collection
from dataclasses import dataclass

from coffee_recommender import (
    BUDGETS,
    Aroma,
    Bean,
    Flavor,
    Order,
    OverBudget,
    PriceOrder,
    StrongDislike,
    Taste,
    Tweak,
)


@dataclass(frozen=True)
class TasteLabel:
    """hint は区画だけにある、地図の中の短い説明。"""

    name: str
    text: str
    hint: str | None = None


EDGES = {
    "top": "ビターチョコの苦み",
    "bottom": "果物のすっぱさ",
    "left": "どっしり",
    "right": "さらっと",
}

TASTES = {
    Taste.BITTER_RICH: TasteLabel(
        "濃いビターチョコ",
        "ビターチョコのように苦く、どっしりした味です。",
        "苦くて、どっしり",
    ),
    Taste.BITTER_LIGHT: TasteLabel(
        "香ばしい麦茶",
        "麦茶のように香ばしくほろ苦く、さらっと飲める味です。",
        "ほろ苦くて、さらっと",
    ),
    Taste.SOUR_RICH: TasteLabel(
        "濃いベリージュース",
        "ベリーのジュースのようにすっぱく、どっしりした味です。",
        "すっぱくて、どっしり",
    ),
    Taste.SOUR_LIGHT: TasteLabel(
        "レモンティー",
        "レモンティーのようにさわやかで、さらっと飲める味です。",
        "さわやかで、さらっと",
    ),
    Taste.MIDDLE: TasteLabel(
        "真ん中くらい", "苦みにもすっぱさにも寄らず、口当たりも中くらいの味です。"
    ),
    Taste.UNKNOWN: TasteLabel("よく分からない", "味の違う豆を並べます。"),
}

FLAVORS = {
    Flavor.BITTER: "ビターチョコのような苦み",
    Flavor.SOUR: "果物のようなすっぱさ",
    Flavor.RICH: "どっしりした濃さ",
    Flavor.LIGHT: "さらっとした軽さ",
    Flavor.FRUITY: "花や果物の香り",
    Flavor.NUTTY: "ナッツやチョコの香り",
    Flavor.SPICY: "スパイスや、発酵した香り",
    Flavor.ROASTED: "こんがり焼けた香り",
    Flavor.SWEET: "甘み",
    Flavor.CLEAR: "すっきりした後味",
}

AROMAS = {
    Aroma.FRUITY: "花や果物",
    Aroma.NUTTY: "ナッツやチョコ",
    Aroma.SPICY: "スパイスや、発酵した香り",
    Aroma.ROASTED: "こんがり焼けた香り",
    Aroma.CITRUS_FLORAL: "花やレモン",
    Aroma.BERRY: "ベリーやぶどう",
    Aroma.WINEY: "ワインのような香り",
}

TWEAKS = {Tweak.MORE_BITTER: "もう少し苦めがいい", Tweak.CHEAPER: "もっと安いのは？"}

BUDGET_LABELS = {**{yen: f"{yen:,}円まで" for yen in BUDGETS}, None: "こだわらない"}

PRICE_ORDERS = {
    PriceOrder.LOW_FIRST: "お手頃な方から",
    PriceOrder.HIGH_FIRST: "高めの方から",
}


def in_menu_order(flavors: Collection[Flavor]) -> list[Flavor]:
    return [f for f in Flavor if f in flavors]


def aromas_in_menu_order(aromas: Collection[Aroma]) -> list[Aroma]:
    return [a for a in Aroma if a in aromas]


def position_text(bean: Bean) -> str | None:
    """豆が地図のどこにあるか。記載のない軸は、ないと書く。"""
    if bean.x is None and bean.y is None:
        return None

    def side(
        value: float | None, low: str, middle: str, high: str, missing: str
    ) -> str:
        if value is None:
            return missing
        return middle if value == 0 else high if value > 0 else low

    taste = side(
        bean.y,
        "酸味寄りで",
        "苦みと酸味が同じくらいで",
        "苦み寄りで",
        "苦みや酸味の記載はなく",
    )
    body = side(
        bean.x,
        "どっしりした豆です",
        "口当たりは中くらいの豆です",
        "さらっとした豆です",
        "口当たりの記載はない豆です",
    )
    return f"{taste}、{body}"


def reason_text(reason: OverBudget | StrongDislike) -> str:
    match reason:
        case OverBudget(excess=None):
            return "100gの価格が分かりません"
        case OverBudget(excess=excess):
            return f"ご予算を{excess:,}円超えます"
        case StrongDislike(flavors=flavors):
            names = "」「".join(FLAVORS[f] for f in flavors)
            return f"苦手な「{names}」が主な特徴です"


def taste_words(bean: Bean, order: Order, limit: int = 3) -> list[str]:
    """根拠の語を、選んだ味と香り、点数の高い項目の順に選ぶ。"""
    wanted = {order.taste.flavor, order.taste.body}
    wanted |= {a.family for a in order.aromas}
    flavors = sorted(
        (f for f in Flavor if bean.scores[f]),
        key=lambda f: (f not in wanted, -bean.scores[f]),
    )
    # 項目ごとに1語ずつ取り、味と香りが両方見えるようにする。
    longest = max((len(bean.evidence[f]) for f in flavors), default=0)
    words = [
        bean.evidence[f][i]
        for i in range(longest)
        for f in flavors
        if i < len(bean.evidence[f])
    ]
    return list(dict.fromkeys(words))[:limit]


def dislike_note(bean: Bean, order: Order) -> str | None:
    disliked = in_menu_order(order.dislikes)
    if not disliked:
        return None

    def names(score: int) -> str:
        return "」「".join(FLAVORS[f] for f in disliked if bean.scores[f] == score)

    parts = []
    if strong := names(2):
        parts.append(f"苦手な「{strong}」が主な特徴です")
    if slight := names(1):
        parts.append(f"苦手な「{slight}」に少し触れています")
    if absent := names(0):
        parts.append(f"苦手な「{absent}」は記載なし")
    return "。".join(parts)
