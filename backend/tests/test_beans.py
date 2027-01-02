import copy
import json

import pytest
from conftest import BEANS_JSON, make_bean

from coffee_recommender import load_beans


@pytest.fixture
def load_edited(tmp_path):
    original = json.loads(BEANS_JSON.read_text(encoding="utf-8"))

    def load(edit):
        rows = copy.deepcopy(original)
        edit(rows)
        path = tmp_path / "beans.json"
        path.write_text(json.dumps(rows), encoding="utf-8")
        return load_beans(path)

    return load


def test_仕様書に書かれた件数と一致する(real_beans):
    usable = [b for b in real_beans if b.has_flavor_notes]
    within = {
        budget: sum(b.price_per_100g <= budget for b in usable)
        for budget in (800, 1000, 1200, 2000)
    }

    assert len(real_beans) == 48
    assert len(usable) == 45
    assert within == {800: 8, 1000: 25, 1200: 37, 2000: 43}
    assert sum(not b.in_stock for b in real_beans) == 4
    assert sum(b.grams_estimated for b in real_beans) == 6


def test_点数が0から2でなければ読み込まない(load_edited):
    with pytest.raises(ValueError, match="0〜2"):
        load_edited(lambda rows: rows[0]["scores"].update(fruity=3))


def test_1点以上なのに根拠の語がなければ読み込まない(load_edited):
    with pytest.raises(ValueError, match="根拠の語"):
        load_edited(lambda rows: rows[0]["evidence"].clear())


def test_idが重複していれば読み込まない(load_edited):
    with pytest.raises(ValueError, match="重複"):
        load_edited(lambda rows: rows.append(rows[0]))


def test_楽天以外のURLは読み込まない(load_edited):
    with pytest.raises(ValueError, match="楽天"):
        load_edited(lambda rows: rows[0].update(url="javascript:alert(1)"))


def test_細かい香りは_対応する香りの点数がなければ読み込まない(load_edited):
    with pytest.raises(ValueError, match="細かい香り"):
        load_edited(lambda rows: rows[0].update(notes=["winey"]))


@pytest.mark.parametrize(
    ("scores", "y", "x"),
    [
        ({"bitter": 2, "rich": 1}, 1, -0.5),
        ({"sour": 2, "light": 2}, -1, 1),
        ({"bitter": 1, "sour": 1}, 0, None),
        ({"nutty": 2}, None, None),
    ],
    ids=[
        "苦くてどっしり",
        "すっぱくてさらっと",
        "両方の記載は真ん中",
        "記載なしは場所なし",
    ],
)
def test_地図の位置は反対の味との差で決まり_記載なしと真ん中を区別する(scores, y, x):
    bean = make_bean(1, **scores)

    assert (bean.y, bean.x) == (y, x)
