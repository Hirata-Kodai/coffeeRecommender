from dataclasses import dataclass
from enum import StrEnum

from .beans import Aroma, Flavor

BUDGETS = (800, 1000, 1200, 2000)

AVOIDABLE_AROMAS = (Flavor.FRUITY, Flavor.NUTTY, Flavor.SPICY, Flavor.ROASTED)


class Taste(StrEnum):
    """味の地図で選べる答え。4つの区画と、「真ん中くらい」「よく分からない」。"""

    BITTER_RICH = "bitter_rich"
    BITTER_LIGHT = "bitter_light"
    SOUR_RICH = "sour_rich"
    SOUR_LIGHT = "sour_light"
    MIDDLE = "middle"
    UNKNOWN = "unknown"

    @property
    def flavor(self) -> Flavor | None:
        """地図の縦で、好きと分かった味。"""
        return _ZONES.get(self, (None, None))[0]

    @property
    def body(self) -> Flavor | None:
        """地図の横で、好きと分かった口当たり。"""
        return _ZONES.get(self, (None, None))[1]

    @property
    def is_zone(self) -> bool:
        return self in _ZONES


_ZONES = {
    Taste.BITTER_RICH: (Flavor.BITTER, Flavor.RICH),
    Taste.BITTER_LIGHT: (Flavor.BITTER, Flavor.LIGHT),
    Taste.SOUR_RICH: (Flavor.SOUR, Flavor.RICH),
    Taste.SOUR_LIGHT: (Flavor.SOUR, Flavor.LIGHT),
}

AROMAS_BY_SIDE: dict[Flavor | None, tuple[Aroma, ...]] = {
    Flavor.BITTER: (Aroma.NUTTY, Aroma.ROASTED, Aroma.SPICY),
    Flavor.SOUR: (Aroma.CITRUS_FLORAL, Aroma.BERRY, Aroma.WINEY),
    None: (Aroma.FRUITY, Aroma.NUTTY, Aroma.SPICY),
}


def avoidable_tastes(taste: Taste) -> tuple[Flavor, ...]:
    """苦手の候補に出す味。地図で好きと分かった味は出さない。"""
    if taste is Taste.UNKNOWN:
        return (Flavor.BITTER, Flavor.SOUR, Flavor.RICH)
    opposite = {Flavor.BITTER: (Flavor.SOUR,), Flavor.SOUR: (Flavor.BITTER,), None: ()}
    rich = (Flavor.RICH,) if taste.body is Flavor.LIGHT else ()
    return opposite[taste.flavor] + rich


class Tweak(StrEnum):
    """おすすめの後の「続けて相談」。"""

    MORE_BITTER = "more_bitter"
    CHEAPER = "cheaper"


class PriceOrder(StrEnum):
    """価格の好み。味と香りの近さが同じ豆を、どちらから並べるか。"""

    LOW_FIRST = "low_first"
    HIGH_FIRST = "high_first"


class WaiverKind(StrEnum):
    BUDGET = "budget"
    DISLIKE = "dislike"


@dataclass(frozen=True)
class Waiver:
    """「台に戻す」。その豆だけ、下げた理由になった条件を外す。"""

    bean_id: int
    kind: WaiverKind


def tweaks_for(taste: Taste, dislikes: frozenset[Flavor]) -> tuple[Tweak, ...]:
    if taste.flavor is Flavor.BITTER or Flavor.BITTER in dislikes:
        return (Tweak.CHEAPER,)
    return (Tweak.MORE_BITTER, Tweak.CHEAPER)


@dataclass(frozen=True)
class Order:
    """3つの画面への答え。

    aromas が空なら「おまかせ」、dislikes が空なら「特になし」、budget が None なら「こだわらない」。
    """

    taste: Taste = Taste.UNKNOWN
    aromas: frozenset[Aroma] = frozenset()
    dislikes: frozenset[Flavor] = frozenset()
    budget: int | None = None
    price_order: PriceOrder = PriceOrder.LOW_FIRST
    waivers: frozenset[Waiver] = frozenset()
    tweak: Tweak | None = None

    def __post_init__(self) -> None:
        if not self.aromas <= set(AROMAS_BY_SIDE[self.taste.flavor]):
            raise ValueError("地図で選んだ味では出していない香りです")
        if not self.dislikes <= {*avoidable_tastes(self.taste), *AVOIDABLE_AROMAS}:
            raise ValueError("地図で好きな側に選んだ味は、苦手なものには選べません")
        if self.dislikes & {aroma.family for aroma in self.aromas}:
            raise ValueError("好きな香りに選んだものは、苦手なものには選べません")
        if self.budget is not None and self.budget not in BUDGETS:
            raise ValueError("予算は選択肢から選んでください")
        if self.tweak is not None and self.tweak not in tweaks_for(
            self.taste, self.dislikes
        ):
            raise ValueError("いまの答えでは選べない相談です")

    @property
    def is_open(self) -> bool:
        """味も香りも決めていない。"""
        return self.taste is Taste.UNKNOWN and not self.aromas

    def waives(self, bean_id: int, kind: WaiverKind) -> bool:
        return Waiver(bean_id, kind) in self.waivers
