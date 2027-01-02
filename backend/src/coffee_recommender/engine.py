import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum

from .beans import Bean, Flavor
from .order import (
    BUDGETS,
    Order,
    PriceOrder,
    Taste,
    Tweak,
    WaiverKind,
)

TABLE_SIZE = 4
NEAR_PICKS = 2
TOTAL_PICKS = 3


class Role(StrEnum):
    BEST = "best"
    NEAR = "near"
    DETOUR = "detour"
    VARIETY = "variety"


@dataclass(frozen=True)
class OverBudget:
    """excess が None なら、100g価格が不明で予算と比べられない。"""

    excess: int | None
    kind = WaiverKind.BUDGET


@dataclass(frozen=True)
class StrongDislike:
    flavors: tuple[Flavor, ...]
    kind = WaiverKind.DISLIKE


@dataclass(frozen=True)
class Lowered:
    bean: Bean
    reasons: tuple[OverBudget | StrongDislike, ...]


@dataclass(frozen=True)
class Table:
    stage: tuple[Bean, ...]
    lowered: tuple[Lowered, ...]


@dataclass(frozen=True)
class Pick:
    bean: Bean
    role: Role


@dataclass(frozen=True)
class Waiting:
    """台に戻したが、おすすめには入らなかった豆。おまかせでは順位がない。"""

    bean: Bean
    rank: int | None


@dataclass(frozen=True)
class Relaxation:
    """この条件にすると、薦められる豆が pick_count 件に増える。"""

    change: WaiverKind
    budget: int | None
    flavor: Flavor | None
    pick_count: int


@dataclass(frozen=True)
class Recommendation:
    """fit_count は「合う」、partial_fit_count は「やや合う」候補の数。"""

    picks: tuple[Pick, ...]
    fit_count: int
    partial_fit_count: int
    lowered: tuple[Lowered, ...]
    waiting: tuple[Waiting, ...]
    relaxations: tuple[Relaxation, ...]
    tweak_changed_picks: bool


def lay_table(beans: Iterable[Bean], order: Order) -> Table:
    sellable = _sellable(beans)
    shown = _top(_eligible(sellable, order), order)
    return Table(
        stage=shown + _restored_outside(sellable, order, shown),
        lowered=_lowered(sellable, order),
    )


def recommend(beans: Iterable[Bean], order: Order) -> Recommendation:
    sellable = _sellable(beans)
    picks = _pick(sellable, order)
    ranking = _near(_eligible(sellable, order), order)
    outside = _restored_outside(sellable, order, [pick.bean for pick in picks])
    return Recommendation(
        picks=picks,
        fit_count=sum(_match(b, order) == 2 for b in ranking),
        partial_fit_count=sum(_match(b, order) == 1 for b in ranking),
        lowered=_lowered(sellable, order),
        waiting=tuple(
            Waiting(b, ranking.index(b) + 1 if b in ranking else None) for b in outside
        ),
        relaxations=_relaxations(sellable, order, len(picks)),
        tweak_changed_picks=picks != _pick(sellable, replace(order, tweak=None)),
    )


def _sellable(beans: Iterable[Bean]) -> tuple[Bean, ...]:
    return tuple(b for b in beans if b.in_stock and b.has_flavor_notes)


def _eligible(beans: Iterable[Bean], order: Order) -> tuple[Bean, ...]:
    return tuple(b for b in beans if not _reasons(b, order))


def _reasons(bean: Bean, order: Order) -> tuple[OverBudget | StrongDislike, ...]:
    reasons: list[OverBudget | StrongDislike] = []
    price = bean.price_per_100g
    if order.budget is not None and not order.waives(bean.id, WaiverKind.BUDGET):
        if price is None:
            reasons.append(OverBudget(None))
        elif price > order.budget:
            reasons.append(OverBudget(price - order.budget))
    if not order.waives(bean.id, WaiverKind.DISLIKE):
        strong = tuple(f for f in Flavor if f in order.dislikes and bean.scores[f] == 2)
        if strong:
            reasons.append(StrongDislike(strong))
    return tuple(reasons)


def _match(bean: Bean, order: Order) -> int:
    """2 = 合う、1 = やや合う、0 = 合わない。"""
    if order.taste is Taste.UNKNOWN:
        return max((bean.aroma_score(a) for a in order.aromas), default=0)
    return _map_match(bean, order.taste)


def _map_match(bean: Bean, taste: Taste) -> int:
    """縦と横がどちらも近ければ2、片方だけ近く、もう片方も遠くなければ1。"""
    fits = [
        _axis_fit(bean.y, {Flavor.BITTER: 1, Flavor.SOUR: -1, None: 0}[taste.flavor]),
        _axis_fit(bean.x, {Flavor.LIGHT: 1, Flavor.RICH: -1, None: 0}[taste.body]),
    ]
    return 0 if 0 in fits else sum(fits) - 2


def _axis_fit(bean: float | None, side: int) -> int:
    """2 = 近い、1 = 少し離れているか記載がない、0 = 反対側。

    side は好きな側の向き。0 なら真ん中が好き。
    """
    if bean is None:
        return 1
    if side == 0:
        return 2 if abs(bean) <= 0.5 else 1
    if bean == 0:
        return 1
    return 2 if bean * side > 0 else 0


def _tweak_key(bean: Bean, order: Order) -> float:
    match order.tweak:
        case Tweak.MORE_BITTER:
            return -bean.scores[Flavor.BITTER]
        case Tweak.CHEAPER:
            return _price(bean)
        case None:
            return 0


def _price(bean: Bean) -> float:
    return math.inf if bean.price_per_100g is None else bean.price_per_100g


def _price_key(bean: Bean, order: Order) -> float:
    """価格が分からない豆は、どちらの好みでも後ろに並べる。"""
    price = _price(bean)
    if order.price_order is PriceOrder.HIGH_FIRST and price != math.inf:
        return -price
    return price


def _disliked_points(bean: Bean, order: Order) -> int:
    if order.waives(bean.id, WaiverKind.DISLIKE):
        return 0
    return sum(bean.scores[f] for f in order.dislikes)


def _rank_key(bean: Bean, order: Order) -> tuple[float, ...]:
    return (
        _tweak_key(bean, order),
        -_match(bean, order),
        _disliked_points(bean, order),
        -sum(bean.aroma_score(a) for a in order.aromas),
        _price_key(bean, order),
        bean.id,
    )


def _near(beans: Iterable[Bean], order: Order) -> list[Bean]:
    return sorted(
        (b for b in beans if _match(b, order)), key=lambda b: _rank_key(b, order)
    )


def _variety(beans: Iterable[Bean], order: Order, size: int) -> tuple[Bean, ...]:
    """まだ出ていない味が主役の豆を、味の重なりが少ない順に選ぶ。"""
    chosen: list[Bean] = []
    covered: frozenset[Flavor] = frozenset()
    while len(chosen) < size:
        fresh = [b for b in beans if b.main_flavors - covered]
        if not fresh:
            break
        best = min(
            fresh,
            key=lambda b: (
                _tweak_key(b, order),
                len(b.main_flavors & covered),
                *_rank_key(b, order),
            ),
        )
        chosen.append(best)
        covered |= best.main_flavors
    return tuple(chosen)


def _top(beans: Sequence[Bean], order: Order) -> tuple[Bean, ...]:
    if order.is_open:
        return _variety(beans, order, TABLE_SIZE)
    return tuple(_near(beans, order)[:TABLE_SIZE])


def _pick(sellable: Sequence[Bean], order: Order) -> tuple[Pick, ...]:
    beans = _eligible(sellable, order)
    if order.is_open:
        return tuple(Pick(b, Role.VARIETY) for b in _variety(beans, order, TOTAL_PICKS))
    ranking = _near(beans, order)
    near = ranking[:NEAR_PICKS]
    detour = _detour([b for b in beans if b not in near], order)
    if detour is None:
        near = ranking[:TOTAL_PICKS]
    picks = [Pick(b, Role.NEAR if i else Role.BEST) for i, b in enumerate(near)]
    if detour:
        picks.append(Pick(detour, Role.DETOUR))
    return tuple(picks)


def _detour(beans: Iterable[Bean], order: Order) -> Bean | None:
    """隣の区画の豆。苦手なものに少しでも触れている豆は選ばない。"""
    others = [
        b for b in beans if not _match(b, order) and not _disliked_points(b, order)
    ]
    for zone in _neighbor_zones(order):
        candidates = [b for b in others if _zone(b) == zone]
        if candidates:
            return min(candidates, key=lambda b: _rank_key(b, order))
    return None


def _zone(bean: Bean) -> tuple[Flavor, Flavor] | None:
    if not bean.x or not bean.y:
        return None
    return (
        Flavor.BITTER if bean.y > 0 else Flavor.SOUR,
        Flavor.LIGHT if bean.x > 0 else Flavor.RICH,
    )


def _neighbor_zones(order: Order) -> list[tuple[Flavor, Flavor]]:
    """口当たりだけが違う区画を、味が反対の区画より先に見る。"""
    taste, body = order.taste.flavor, order.taste.body
    if taste is None or body is None:
        return []
    other_taste = Flavor.SOUR if taste is Flavor.BITTER else Flavor.BITTER
    other_body = Flavor.LIGHT if body is Flavor.RICH else Flavor.RICH
    return [(taste, other_body), (other_taste, body)]


def _lowered(sellable: Sequence[Bean], order: Order) -> tuple[Lowered, ...]:
    """前の質問までに台に並んだ豆のうち、いまの答えで外れたもの。"""
    after_map = Order(taste=order.taste)
    after_detail = replace(order, budget=None, tweak=None)
    shown = (
        _top(sellable, after_map)
        + _top(_eligible(sellable, after_detail), after_detail)
        + _restored(sellable, order)
    )
    seen = {b.id: b for b in shown}.values()
    return tuple(Lowered(b, reasons) for b in seen if (reasons := _reasons(b, order)))


def _restored(beans: Iterable[Bean], order: Order) -> tuple[Bean, ...]:
    ids = {waiver.bean_id for waiver in order.waivers}
    return tuple(b for b in beans if b.id in ids)


def _restored_outside(
    sellable: Sequence[Bean], order: Order, shown: Iterable[Bean]
) -> tuple[Bean, ...]:
    shown = list(shown)
    return tuple(
        b for b in _eligible(_restored(sellable, order), order) if b not in shown
    )


def _relaxations(
    sellable: Sequence[Bean], order: Order, pick_count: int
) -> tuple[Relaxation, ...]:
    if pick_count >= TOTAL_PICKS:
        return ()
    found: list[Relaxation] = []
    if order.budget is not None:
        for budget in (*(b for b in BUDGETS if b > order.budget), None):
            count = len(_pick(sellable, replace(order, budget=budget)))
            if count > pick_count:
                found.append(Relaxation(WaiverKind.BUDGET, budget, None, count))
                break
    for flavor in Flavor:
        if flavor in order.dislikes:
            count = len(
                _pick(sellable, replace(order, dislikes=order.dislikes - {flavor}))
            )
            if count > pick_count:
                found.append(Relaxation(WaiverKind.DISLIKE, None, flavor, count))
    return tuple(found)
