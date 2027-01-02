import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path


class Flavor(StrEnum):
    """点数を付ける項目。地図の味、香り、参考の順に並べる。"""

    BITTER = "bitter"
    SOUR = "sour"
    RICH = "rich"
    LIGHT = "light"
    FRUITY = "fruity"
    NUTTY = "nutty"
    SPICY = "spicy"
    ROASTED = "roasted"
    SWEET = "sweet"
    CLEAR = "clear"


class Aroma(StrEnum):
    """好きな香りの選択肢。後ろの3つは、大きな分類をさらに分けたもの。"""

    FRUITY = "fruity"
    NUTTY = "nutty"
    SPICY = "spicy"
    ROASTED = "roasted"
    CITRUS_FLORAL = "citrus_floral"
    BERRY = "berry"
    WINEY = "winey"

    @property
    def family(self) -> Flavor:
        return DETAILED_AROMAS[self] if self in DETAILED_AROMAS else Flavor(self.value)


DETAILED_AROMAS = {
    Aroma.CITRUS_FLORAL: Flavor.FRUITY,
    Aroma.BERRY: Flavor.FRUITY,
    Aroma.WINEY: Flavor.SPICY,
}


@dataclass(frozen=True)
class Bean:
    id: int
    shop: str
    name: str
    roast: str
    scores: Mapping[Flavor, int]
    evidence: Mapping[Flavor, tuple[str, ...]]
    notes: frozenset[Aroma]
    url: str
    price: int | None
    grams: int | None
    grams_estimated: bool
    shipping_included: bool
    in_stock: bool
    checked_on: date

    @property
    def price_per_100g(self) -> int | None:
        if self.price is None or self.grams is None:
            return None
        return (self.price * 200 + self.grams) // (self.grams * 2)

    @property
    def x(self) -> float | None:
        """地図の横の位置。-1 がどっしり、+1 がさらっと。記載がなければ None。"""
        return self._between(Flavor.RICH, Flavor.LIGHT)

    @property
    def y(self) -> float | None:
        """地図の縦の位置。-1 が酸味、+1 が苦味。記載がなければ None。"""
        return self._between(Flavor.SOUR, Flavor.BITTER)

    def _between(self, low: Flavor, high: Flavor) -> float | None:
        if not self.scores[low] and not self.scores[high]:
            return None
        return (self.scores[high] - self.scores[low]) / 2

    def aroma_score(self, aroma: Aroma) -> int:
        if aroma in DETAILED_AROMAS and aroma not in self.notes:
            return 0
        return self.scores[aroma.family]

    @property
    def main_flavors(self) -> frozenset[Flavor]:
        return frozenset(f for f in Flavor if self.scores[f] == 2)

    @property
    def has_flavor_notes(self) -> bool:
        return any(self.scores.values())


def load_beans(path: Path) -> tuple[Bean, ...]:
    beans = tuple(_parse(row) for row in json.loads(path.read_text(encoding="utf-8")))
    if len({bean.id for bean in beans}) != len(beans):
        raise ValueError(f"{path}: 豆の id が重複しています")
    return beans


def _parse(row: dict) -> Bean:
    where = f"豆 {row.get('id')}"
    scores = {flavor: row["scores"][flavor] for flavor in Flavor}
    evidence = {flavor: tuple(row["evidence"].get(flavor, ())) for flavor in Flavor}
    for flavor in Flavor:
        if scores[flavor] not in (0, 1, 2):
            raise ValueError(
                f"{where}: {flavor} の点数 {scores[flavor]} は0〜2ではありません"
            )
        if scores[flavor] and not evidence[flavor]:
            raise ValueError(f"{where}: {flavor} に根拠の語がありません")
    notes = frozenset(map(Aroma, row["notes"]))
    for note in notes:
        if note not in DETAILED_AROMAS or not scores[note.family]:
            raise ValueError(
                f"{where}: 細かい香り {note} に対応する香りの点数がありません"
            )
    if not row["url"].startswith("https://item.rakuten.co.jp/"):
        raise ValueError(f"{where}: 楽天市場の商品ページではない URL です")
    for field in ("price", "grams"):
        if row[field] is not None and row[field] <= 0:
            raise ValueError(f"{where}: {field} は正の数にしてください")
    return Bean(
        id=row["id"],
        shop=row["shop"],
        name=row["name"],
        roast=row["roast"],
        scores=scores,
        evidence=evidence,
        notes=notes,
        url=row["url"],
        price=row["price"],
        grams=row["grams"],
        grams_estimated=row["grams_estimated"],
        shipping_included=row["shipping_included"],
        in_stock=row["in_stock"],
        checked_on=date.fromisoformat(row["checked_on"]),
    )
