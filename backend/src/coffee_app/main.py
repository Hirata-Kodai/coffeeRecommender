import logging
import os
from pathlib import Path
from typing import Literal
from uuid import UUID

import httpx
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from coffee_recommender import (
    AROMAS_BY_SIDE,
    AVOIDABLE_AROMAS,
    Aroma,
    Bean,
    Flavor,
    Lowered,
    Order,
    PriceOrder,
    Role,
    Taste,
    Tweak,
    Waiver,
    WaiverKind,
    avoidable_tastes,
    lay_table,
    load_beans,
    recommend,
    tweaks_for,
)

from .journal import Journal
from .labels import (
    AROMAS,
    BUDGET_LABELS,
    EDGES,
    FLAVORS,
    PRICE_ORDERS,
    TASTES,
    TWEAKS,
    dislike_note,
    reason_text,
    taste_words,
)
from .words import (
    Master,
    ResultScene,
    Scene,
    TableScene,
    TableStep,
    Words,
    relaxation_text,
)

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[3]
BEANS_PATH = ROOT / "data" / "beans.json"
DEFAULT_LOG_PATH = ROOT / "data" / "logs" / "recommendations.jsonl"
FRONTEND_DIST = ROOT / "frontend" / "dist"


class WaiverIn(BaseModel):
    bean_id: int
    kind: WaiverKind


class OrderIn(BaseModel):
    taste: Taste
    aromas: list[Aroma]
    dislikes: list[Flavor]
    budget: int | None
    waivers: list[WaiverIn] = []
    tweak: Tweak | None = None
    price_order: PriceOrder = PriceOrder.LOW_FIRST

    def to_order(self) -> Order:
        try:
            return Order(
                taste=self.taste,
                aromas=frozenset(self.aromas),
                dislikes=frozenset(self.dislikes),
                budget=self.budget,
                waivers=frozenset(Waiver(w.bean_id, w.kind) for w in self.waivers),
                tweak=self.tweak,
                price_order=self.price_order,
            )
        except ValueError as error:
            raise RequestValidationError(
                [
                    {
                        "type": "value_error",
                        "loc": ("body",),
                        "msg": str(error),
                        "input": None,
                    }
                ]
            ) from error


class WordsIn(BaseModel):
    step: Literal["detail", "budget", "result"]
    order: OrderIn


class RecommendationIn(BaseModel):
    conversation_id: UUID
    order: OrderIn


class AromaOut(BaseModel):
    id: Aroma
    label: str
    family: Flavor


class DislikeOut(BaseModel):
    id: Flavor
    label: str


class TasteOut(BaseModel):
    """地図の答えと、それを選んだ人に出す香りと苦手な味。hint があるのは区画だけ。"""

    id: Taste
    name: str
    text: str
    hint: str | None
    aromas: list[AromaOut]
    disliked_tastes: list[DislikeOut]


class BudgetOut(BaseModel):
    value: int | None
    label: str


class PriceOrderOut(BaseModel):
    id: PriceOrder
    label: str


class MenuOut(BaseModel):
    edges: dict[str, str]
    tastes: list[TasteOut]
    disliked_aromas: list[DislikeOut]
    budgets: list[BudgetOut]
    price_orders: list[PriceOrderOut]
    checked_on: str


class BeanOut(BaseModel):
    id: int
    shop: str
    name: str
    roast: str
    url: str
    price_per_100g: int | None
    grams_estimated: bool
    shipping_included: bool
    taste: list[str]
    dislike_note: str | None
    restored: bool


class LoweredOut(BaseModel):
    bean: BeanOut
    reasons: list[str]
    waivers: list[WaiverIn]


class TableOut(BaseModel):
    stage: list[BeanOut]
    lowered: list[LoweredOut]


class PickOut(BaseModel):
    bean: BeanOut
    role: Role


class WaitingOut(BaseModel):
    bean: BeanOut
    rank: int | None


class TweakOut(BaseModel):
    id: Tweak
    label: str


class RecommendationOut(BaseModel):
    picks: list[PickOut]
    lowered: list[LoweredOut]
    waiting: list[WaitingOut]
    relaxations: list[str]
    tweaks: list[TweakOut]


def _bean_out(bean: Bean, order: Order) -> BeanOut:
    return BeanOut(
        id=bean.id,
        shop=bean.shop,
        name=bean.name,
        roast=bean.roast,
        url=bean.url,
        price_per_100g=bean.price_per_100g,
        grams_estimated=bean.grams_estimated,
        shipping_included=bean.shipping_included,
        taste=taste_words(bean, order),
        dislike_note=dislike_note(bean, order),
        restored=any(w.bean_id == bean.id for w in order.waivers),
    )


def _lowered_out(lowered: tuple[Lowered, ...], order: Order) -> list[LoweredOut]:
    return [
        LoweredOut(
            bean=_bean_out(item.bean, order),
            reasons=[reason_text(reason) for reason in item.reasons],
            waivers=[
                WaiverIn(bean_id=item.bean.id, kind=reason.kind)
                for reason in item.reasons
            ],
        )
        for item in lowered
    ]


def _taste_out(taste: Taste) -> TasteOut:
    label = TASTES[taste]
    return TasteOut(
        id=taste,
        name=label.name,
        text=label.text,
        hint=label.hint,
        aromas=[
            AromaOut(id=a, label=AROMAS[a], family=a.family)
            for a in AROMAS_BY_SIDE[taste.flavor]
        ],
        disliked_tastes=_dislikes_out(avoidable_tastes(taste)),
    )


def _dislikes_out(flavors: tuple[Flavor, ...]) -> list[DislikeOut]:
    return [DislikeOut(id=f, label=FLAVORS[f]) for f in flavors]


def create_app(beans: tuple[Bean, ...], master: Master, journal: Journal) -> FastAPI:
    app = FastAPI(title="マスターの豆えらび")

    @app.get("/api/menu")
    def menu() -> MenuOut:
        return MenuOut(
            edges=EDGES,
            tastes=[_taste_out(taste) for taste in TASTES],
            disliked_aromas=_dislikes_out(AVOIDABLE_AROMAS),
            budgets=[
                BudgetOut(value=v, label=label) for v, label in BUDGET_LABELS.items()
            ],
            price_orders=[
                PriceOrderOut(id=p, label=label) for p, label in PRICE_ORDERS.items()
            ],
            checked_on=min(bean.checked_on for bean in beans).isoformat(),
        )

    @app.post("/api/table")
    def table(body: OrderIn) -> TableOut:
        order = body.to_order()
        laid = lay_table(beans, order)
        return TableOut(
            stage=[_bean_out(bean, order) for bean in laid.stage],
            lowered=_lowered_out(laid.lowered, order),
        )

    @app.post("/api/recommendation")
    def recommendation(body: RecommendationIn) -> RecommendationOut:
        order = body.order.to_order()
        result = recommend(beans, order)
        journal.record(body.conversation_id, order, result, beans)
        return RecommendationOut(
            picks=[
                PickOut(bean=_bean_out(p.bean, order), role=p.role)
                for p in result.picks
            ],
            lowered=_lowered_out(result.lowered, order),
            waiting=[
                WaitingOut(bean=_bean_out(w.bean, order), rank=w.rank)
                for w in result.waiting
            ],
            relaxations=[relaxation_text(r) for r in result.relaxations],
            tweaks=[
                TweakOut(id=tweak, label=TWEAKS[tweak])
                for tweak in tweaks_for(order.taste, order.dislikes)
            ],
        )

    @app.post("/api/words")
    def words(body: WordsIn) -> Words:
        order = body.order.to_order()
        scene: Scene
        if body.step == "result":
            scene = ResultScene(order, recommend(beans, order))
        else:
            scene = TableScene(TableStep(body.step), order, lay_table(beans, order))
        return master.speak(scene)

    if FRONTEND_DIST.is_dir():
        app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True))
    return app


def app() -> FastAPI:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        logger.warning("GEMINI_API_KEY がないため、マスターの言葉は定型文になります")
    journal = Journal(Path(os.environ.get("COFFEE_LOG_PATH", DEFAULT_LOG_PATH)))
    return create_app(load_beans(BEANS_PATH), Master(api_key, httpx.Client()), journal)
