"""data/beans_48.xlsx と data/taste_scores.json を、アプリが読む data/beans.json に変換する。

表からは商品、価格、甘み、すっきりを、taste_scores.json からは地図の味と香りを読む。

uv run python scripts/import_beans.py
"""

import json
from pathlib import Path

import openpyxl

from coffee_recommender import Flavor, load_beans

DATA = Path(__file__).resolve().parents[2] / "data"
SOURCE = DATA / "beans_48.xlsx"
TASTE_SCORES = DATA / "taste_scores.json"
TARGET = DATA / "beans.json"

SHEET_COLUMNS = {Flavor.SWEET: "甘み・まろやか", Flavor.CLEAR: "すっきり・さわやか"}
NO_NOTES = "味の記載なし(候補から除外)"
SHIPPING = {"込み": True, "別": False}
STOCK = {"販売中": True, "売り切れ": False}
ESTIMATED = {"推定": True, "表示どおり": False}


def sheet_evidence(text: str) -> dict[str, list[str]]:
    if text == NO_NOTES:
        return {}
    parts = (part.split(": ", 1) for part in text.split(" / "))
    return {label: words.split("、") for label, words in parts}


def flavors_of(record: dict, taste: dict) -> tuple[dict, dict]:
    scores = dict.fromkeys(Flavor, 0)
    evidence = {}
    for flavor, scored in taste["scores"].items():
        scores[Flavor(flavor)] = scored["points"]
        evidence[Flavor(flavor)] = scored["evidence"]
    words = sheet_evidence(record["根拠の語"])
    for flavor, column in SHEET_COLUMNS.items():
        scores[flavor] = record[column]
        if record[column]:
            evidence[flavor] = words[column]
    return scores, evidence


def main() -> None:
    sheet = openpyxl.load_workbook(SOURCE, data_only=True)["商品48件"]
    header, *rows = sheet.iter_rows(values_only=True)
    records = [dict(zip(header, row)) for row in rows]
    tastes = {t["id"]: t for t in json.loads(TASTE_SCORES.read_text(encoding="utf-8"))}
    if set(tastes) != {r["No"] for r in records}:
        raise SystemExit("表と taste_scores.json の豆の番号が一致しません")
    beans = []
    for r in records:
        taste = tastes[r["No"]]
        if taste["name"] != r["商品"]:
            raise SystemExit(
                f"豆 {r['No']}: 表と taste_scores.json の商品名が一致しません"
            )
        scores, evidence = flavors_of(r, taste)
        beans.append(
            {
                "id": r["No"],
                "shop": r["店"],
                "name": r["商品"],
                "roast": r["焙煎度"],
                "scores": scores,
                "evidence": evidence,
                "notes": taste["notes"],
                "url": r["URL"],
                "price": r["価格(円)"],
                "grams": r["内容量(g)"],
                "grams_estimated": ESTIMATED[r["内容量の根拠"]],
                "shipping_included": SHIPPING[r["送料"]],
                "in_stock": STOCK[r["在庫"]],
                "checked_on": r["調べた日"],
            }
        )
    TARGET.write_text(
        json.dumps(beans, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    for bean, record in zip(load_beans(TARGET), records, strict=True):
        if bean.price_per_100g != record["100gあたり(円)"]:
            raise SystemExit(f"豆 {bean.id}: 100g価格が元の表と一致しません")
    print(f"{len(beans)}件を {TARGET} に書きました")


if __name__ == "__main__":
    main()
