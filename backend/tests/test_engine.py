import pytest
from conftest import make_bean

from coffee_recommender import (
    Aroma,
    Flavor,
    Order,
    OverBudget,
    PriceOrder,
    Role,
    StrongDislike,
    Taste,
    Tweak,
    Waiver,
    WaiverKind,
    lay_table,
    recommend,
)

DARK = Taste.BITTER_RICH
LEMON = Taste.SOUR_LIGHT
DARK_BEAN = {"bitter": 2, "rich": 2}


def order(taste=DARK, aromas=(), dislikes=(), budget=None, **rest) -> Order:
    return Order(
        taste,
        frozenset(map(Aroma, aromas)),
        frozenset(map(Flavor, dislikes)),
        budget,
        **rest,
    )


def ids(beans) -> list[int]:
    return [b.id for b in beans]


def picks(beans, o) -> list[tuple[int, Role]]:
    return [(p.bean.id, p.role) for p in recommend(beans, o).picks]


class Test候補から外す:
    def test_味の記載がない豆と売り切れの豆は台に出ない(self):
        beans = [
            make_bean(1),
            make_bean(2, in_stock=False, **DARK_BEAN),
            make_bean(3, **DARK_BEAN),
        ]

        table = lay_table(beans, order())

        assert ids(table.stage) == [3]
        assert table.lowered == ()

    def test_予算ちょうどは残り_1円でも超えれば差額付きで下がる(self):
        beans = [make_bean(1, 800, **DARK_BEAN), make_bean(2, 801, **DARK_BEAN)]

        table = lay_table(beans, order(budget=800))

        assert ids(table.stage) == [1]
        assert [(item.bean.id, item.reasons) for item in table.lowered] == [
            (2, (OverBudget(1),))
        ]

    def test_苦手なものが2点なら下がり_1点なら残る(self):
        beans = [make_bean(1, nutty=2, **DARK_BEAN), make_bean(2, nutty=1, **DARK_BEAN)]

        result = recommend(beans, order(dislikes=["nutty"]))

        assert ids(p.bean for p in result.picks) == [2]
        assert result.lowered[0].bean.id == 1
        assert result.lowered[0].reasons == (StrongDislike((Flavor.NUTTY,)),)

    def test_価格不明の豆は予算を選ぶと外れ_こだわらないなら最後に残る(self):
        beans = [make_bean(1, None, **DARK_BEAN), make_bean(2, 9000, **DARK_BEAN)]

        with_budget = lay_table(beans, order(budget=1200))
        without = lay_table(beans, order())

        assert with_budget.stage == ()
        assert with_budget.lowered[1].reasons == (OverBudget(None),)
        assert ids(without.stage) == [2, 1]


class Test地図での近さ:
    beans = (
        make_bean(1, bitter=2, rich=2),
        make_bean(2, bitter=1, rich=1),
        make_bean(3, bitter=2),
        make_bean(4, bitter=2, light=2),
        make_bean(5, sour=2, rich=2),
        make_bean(6, sour=2, light=2),
        make_bean(7, nutty=2),
        make_bean(8, rich=2, bitter=1, sour=1),
    )

    def test_区画を選んだ人には区画の中を同じ近さとし_片方だけ合う豆を次にする(self):
        result = recommend(self.beans, order())

        assert ids(lay_table(self.beans, order()).stage) == [1, 2, 3, 8]
        assert (result.fit_count, result.partial_fit_count) == (2, 2)

    def test_真ん中が好きな人には_中心に近い豆を出し_記載のない豆は出さない(self):
        centered = make_bean(9, bitter=1, sour=1, rich=1, light=1)

        stage = lay_table([*self.beans, centered], order(Taste.MIDDLE)).stage

        assert ids(stage)[0] in (2, 9)
        assert {2, 9} <= set(ids(stage))
        assert 7 not in ids(stage)

    def test_よく分からない人は_香りだけで並べる(self):
        result = recommend(self.beans, order(Taste.UNKNOWN, ["nutty"]))

        assert picks(self.beans, order(Taste.UNKNOWN, ["nutty"])) == [(7, Role.BEST)]
        assert result.fit_count == 1

    def test_味も香りも決めていない人には_主役の違う豆を3件選ぶ(self, real_beans):
        result = recommend(real_beans, order(Taste.UNKNOWN))

        assert [p.role for p in result.picks] == [Role.VARIETY] * 3
        mains = [p.bean.main_flavors for p in result.picks]
        assert all(main - set().union(*mains[:i]) for i, main in enumerate(mains))


class Test並べ方:
    def test_地図で近い豆は_香りが合う豆より上になる(self):
        beans = [
            make_bean(1, 300, bitter=2, nutty=2),
            make_bean(2, 2000, **DARK_BEAN),
        ]

        assert ids(lay_table(beans, order(aromas=["nutty"])).stage) == [2, 1]

    def test_同じ近さなら_香りが合う豆_価格の順に並べる(self):
        beans = [
            make_bean(1, 500, **DARK_BEAN),
            make_bean(2, 900, nutty=2, **DARK_BEAN),
            make_bean(3, 700, nutty=2, **DARK_BEAN),
        ]

        assert ids(lay_table(beans, order(aromas=["nutty"])).stage) == [3, 2, 1]

    def test_苦手なものが1点の豆は同じ近さの中だけで後ろになる(self):
        beans = [
            make_bean(1, 300, bitter=2),
            make_bean(2, 500, nutty=1, **DARK_BEAN),
            make_bean(3, 900, **DARK_BEAN),
        ]

        assert ids(lay_table(beans, order(dislikes=["nutty"])).stage) == [3, 2, 1]

    def test_細かい香りは_その香りの記載がある豆だけを上げる(self):
        sour = {"sour": 2, "light": 2, "fruity": 2}
        beans = [make_bean(1, 500, **sour), make_bean(2, 900, notes=["berry"], **sour)]

        assert ids(lay_table(beans, order(LEMON, ["berry"])).stage) == [2, 1]
        assert ids(lay_table(beans, order(LEMON, ["citrus_floral"])).stage) == [1, 2]

    def test_台に並べるのは4つまで(self):
        beans = [make_bean(i, **DARK_BEAN) for i in range(1, 8)]

        assert ids(lay_table(beans, order()).stage) == [1, 2, 3, 4]

    def test_豆の並び順を変えても結果は同じ(self, real_beans):
        o = order(aromas=["nutty"], dislikes=["sour"], budget=1200)

        assert picks(real_beans, o) == picks(real_beans[::-1], o)


class Test3件の選び方:
    near = (
        make_bean(1, **DARK_BEAN),
        make_bean(2, **DARK_BEAN),
        make_bean(3, **DARK_BEAN),
    )
    light = make_bean(4, 2000, bitter=2, light=2)
    sour = make_bean(5, 300, sour=2, rich=2)
    far = make_bean(6, 100, sour=2, light=2)

    def test_寄り道は口当たりが違う区画を先に見て_なければ味が反対の区画を見る(self):
        both = [*self.near, self.light, self.sour, self.far]

        assert picks(both, order()) == [
            (1, Role.BEST),
            (2, Role.NEAR),
            (4, Role.DETOUR),
        ]
        assert picks([*self.near, self.sour, self.far], order())[2] == (5, Role.DETOUR)

    def test_斜め向かいの区画は寄り道にせず_近い豆で3件にする(self):
        assert picks([*self.near, self.far], order())[2] == (3, Role.NEAR)

    def test_苦手なものに少しでも触れている豆は寄り道にしない(self):
        slightly = make_bean(5, rich=2, sour=1)

        assert picks([*self.near, slightly], order(dislikes=["sour"]))[2] == (
            3,
            Role.NEAR,
        )
        assert picks([*self.near, slightly], order())[2] == (5, Role.DETOUR)

    def test_足りない時は合わない豆で埋めず_緩めるとよい条件を返す(self):
        beans = [
            make_bean(1, 700, **DARK_BEAN),
            make_bean(2, 900, **DARK_BEAN),
            make_bean(3, 600, sour=2, light=2),
            make_bean(4, 700, nutty=2, **DARK_BEAN),
        ]

        result = recommend(beans, order(dislikes=["nutty"], budget=800))

        assert ids(p.bean for p in result.picks) == [1]
        assert [
            (r.change, r.budget, r.flavor, r.pick_count) for r in result.relaxations
        ] == [
            (WaiverKind.BUDGET, 1000, None, 2),
            (WaiverKind.DISLIKE, None, Flavor.NUTTY, 2),
        ]


class Test台に戻す:
    beans = (
        make_bean(1, 700, **DARK_BEAN),
        make_bean(2, 750, **DARK_BEAN),
        make_bean(3, 900, nutty=2, **DARK_BEAN),
        make_bean(4, 950, **DARK_BEAN),
    )

    def test_戻した豆だけ予算を外して順位を付け直す(self):
        o = order(
            aromas=["nutty"],
            budget=800,
            waivers=frozenset({Waiver(3, WaiverKind.BUDGET)}),
        )

        result = recommend(self.beans, o)

        assert ids(p.bean for p in result.picks) == [3, 1, 2]
        assert ids(item.bean for item in result.lowered) == [4]

    def test_戻してもおすすめに入らない豆は順位付きで返す(self):
        o = order(budget=800, waivers=frozenset({Waiver(4, WaiverKind.BUDGET)}))

        result = recommend([*self.beans, make_bean(5, 780, **DARK_BEAN)], o)

        assert [(w.bean.id, w.rank) for w in result.waiting] == [(4, 4)]

    def test_予算で戻した豆も_苦手なものが2点なら改めて下がる(self):
        o = order(
            dislikes=["nutty"],
            budget=800,
            waivers=frozenset({Waiver(3, WaiverKind.BUDGET)}),
        )

        lowered = {
            item.bean.id: item.reasons for item in recommend(self.beans, o).lowered
        }

        assert lowered[3] == (StrongDislike((Flavor.NUTTY,)),)


class Test続けて相談:
    def test_もっと安いのは_地図で近い豆を安い順に選び直す(self):
        beans = [
            make_bean(1, 900, **DARK_BEAN),
            make_bean(2, 800, **DARK_BEAN),
            make_bean(3, 400, bitter=2),
            make_bean(4, 100, sour=2, light=2),
        ]

        result = recommend(beans, order(tweak=Tweak.CHEAPER))

        assert ids(p.bean for p in result.picks) == [3, 2, 1]
        assert result.tweak_changed_picks

    def test_苦めがいい_苦みの点数が高い豆を先に選ぶ(self):
        beans = [
            make_bean(1, 500, light=2, sour=2),
            make_bean(2, 900, light=2, sour=2, bitter=1),
            make_bean(3, 900, light=2),
        ]

        result = recommend(beans, order(LEMON, tweak=Tweak.MORE_BITTER))

        assert ids(p.bean for p in result.picks) == [2, 1, 3]

    def test_選び直しても同じなら変わらなかったと分かる(self):
        beans = [make_bean(1, 500, **DARK_BEAN), make_bean(2, 900, **DARK_BEAN)]

        assert not recommend(beans, order(tweak=Tweak.CHEAPER)).tweak_changed_picks


@pytest.mark.parametrize(
    "answers",
    [
        {"dislikes": ["bitter"]},
        {"taste": Taste.SOUR_RICH, "dislikes": ["rich"]},
        {"taste": Taste.MIDDLE, "dislikes": ["sour"]},
        {"dislikes": ["sweet"]},
        {"aromas": ["nutty"], "dislikes": ["nutty"]},
        {"taste": LEMON, "aromas": ["winey"], "dislikes": ["spicy"]},
        {"taste": LEMON, "aromas": ["roasted"]},
        {"budget": 500},
        {"tweak": Tweak.MORE_BITTER},
        {"taste": Taste.UNKNOWN, "dislikes": ["bitter"], "tweak": Tweak.MORE_BITTER},
    ],
    ids=[
        "好きな味が苦手",
        "好きな口当たりが苦手",
        "真ん中なのに味が苦手",
        "候補にない苦手",
        "好きな香りが苦手",
        "好きな香りの仲間が苦手",
        "選んだ側で出さない香り",
        "選択肢にない予算",
        "苦い側なのに苦め",
        "苦みが苦手なのに苦め",
    ],
)
def test_仕様にない答えは受け付けない(answers):
    with pytest.raises(ValueError):
        order(**answers)


class Test価格の好み:
    HIGH = PriceOrder.HIGH_FIRST

    def test_高い豆でも_地図と香りで近い豆を追い越さない(self):
        beans = [
            make_bean(1, 500, nutty=2, **DARK_BEAN),
            make_bean(2, 900, nutty=2, **DARK_BEAN),
            make_bean(3, 1100, **DARK_BEAN),
            make_bean(4, 1900, bitter=2),
        ]

        stage = lay_table(beans, order(aromas=["nutty"], price_order=self.HIGH)).stage

        assert ids(stage) == [2, 1, 3, 4]

    def test_寄り道も高い方から選ぶ(self):
        beans = [
            make_bean(1, 500, **DARK_BEAN),
            make_bean(2, 600, **DARK_BEAN),
            make_bean(3, 500, bitter=2, light=2),
            make_bean(4, 900, bitter=2, light=2),
        ]

        assert picks(beans, order(price_order=self.HIGH))[-1] == (4, Role.DETOUR)

    def test_価格が分からない豆は_高めの方からでも後ろに並べる(self):
        beans = [make_bean(1, None, **DARK_BEAN), make_bean(2, 500, **DARK_BEAN)]

        assert ids(
            p.bean for p in recommend(beans, order(price_order=self.HIGH)).picks
        ) == [2, 1]

    def test_もっと安いのは_と相談したら安い方を優先する(self):
        beans = [make_bean(1, 500, **DARK_BEAN), make_bean(2, 900, **DARK_BEAN)]

        result = recommend(beans, order(price_order=self.HIGH, tweak=Tweak.CHEAPER))

        assert ids(p.bean for p in result.picks) == [1, 2]
