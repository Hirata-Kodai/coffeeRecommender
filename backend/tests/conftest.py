from datetime import date
from pathlib import Path

import pytest

from coffee_recommender import Aroma, Bean, Flavor, load_beans

BEANS_JSON = Path(__file__).resolve().parents[2] / "data" / "beans.json"


@pytest.fixture(scope="session")
def real_beans():
    return load_beans(BEANS_JSON)


def make_bean(
    id: int, price: int | None = 1000, *, in_stock: bool = True, notes=(), **scores: int
) -> Bean:
    """100g入りの豆。味は bitter=2 のように渡す。"""
    return Bean(
        id=id,
        shop="試験店",
        name=f"豆{id}",
        roast="中",
        scores={f: scores.get(f, 0) for f in Flavor},
        evidence={f: (f"{f}の語",) if scores.get(f) else () for f in Flavor},
        notes=frozenset(map(Aroma, notes)),
        url="https://item.rakuten.co.jp/test/1/",
        price=price,
        grams=100,
        grams_estimated=False,
        shipping_included=True,
        in_stock=in_stock,
        checked_on=date(2027, 1, 1),
    )
