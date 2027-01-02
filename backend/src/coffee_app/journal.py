"""薦めた記録。1回のおすすめを1行の JSON で残す。"""

import json
import logging
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from threading import Lock
from uuid import UUID

from coffee_recommender import Bean, Order, Recommendation

from .labels import aromas_in_menu_order, in_menu_order

logger = logging.getLogger(__name__)


class Journal:
    def __init__(self, path: Path):
        self._path = path
        self._lock = Lock()

    def record(
        self,
        conversation_id: UUID,
        order: Order,
        result: Recommendation,
        beans: Sequence[Bean],
    ) -> None:
        entry = {
            "at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "conversation_id": str(conversation_id),
            "taste": order.taste,
            "aromas": aromas_in_menu_order(order.aromas),
            "dislikes": in_menu_order(order.dislikes),
            "budget": order.budget,
            "price_order": order.price_order,
            "waivers": sorted([w.bean_id, w.kind] for w in order.waivers),
            "tweak": order.tweak,
            "picks": [
                {
                    "id": p.bean.id,
                    "name": p.bean.name,
                    "role": p.role,
                    "price_per_100g": p.bean.price_per_100g,
                }
                for p in result.picks
            ],
            "fit_count": result.fit_count,
            "partial_fit_count": result.partial_fit_count,
            "bean_count": len(beans),
            "beans_checked_on": min(b.checked_on for b in beans).isoformat(),
        }
        try:
            with self._lock:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                with self._path.open("a", encoding="utf-8") as file:
                    file.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError as error:
            logger.warning("薦めた記録を残せませんでした: %s", error)
