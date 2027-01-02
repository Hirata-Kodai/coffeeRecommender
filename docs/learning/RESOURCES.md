# コーヒー豆の推薦ロジック Resources

## Knowledge

- [このアプリの仕様書](../spec.md)
  規則そのものの一次資料。「薦める豆の決め方」と「好みの判定」を読む。Use for: 規則が何で、なぜそう決めたか。
- [engine.py](../../backend/src/coffee_recommender/engine.py)
  規則を実装したコード。`_map_match` が地図での近さ、`_rank_key` が並べ方、`_pick` と `_detour` が3件の選び方。Use for: 仕様書だけでは決まらない細部。
- [Python 公式: ソートのテクニック](https://docs.python.org/ja/3/howto/sorting.html#decorate-sort-undecorate)
  タプルは辞書式順序で比べる、という説明。Use for: 並べ方の仕組み。
- [main.py](../../backend/src/coffee_app/main.py)
  API の側から推薦部品を呼ぶコード。`OrderIn.to_order` と `recommendation` を読む。Use for: 入口と出口の変換。
- [FastAPI 公式: リクエストボディ](https://fastapi.tiangolo.com/ja/tutorial/body/#results)
  JSON を読み、型を変換し、検査する流れ。Use for: `OrderIn` の働き。
- [FastAPI 公式: Response Model](https://fastapi.tiangolo.com/tutorial/response-model/#response-model-return-type)
  戻り値の型で返事を検査し、項目を絞る仕組み。英語。Use for: `RecommendationOut` の働き。
- [Python 公式: dataclasses の初期化後の処理](https://docs.python.org/ja/3/library/dataclasses.html#post-init-processing)
  `__post_init__` が呼ばれる時点。Use for: `Order` が作る時に検査する仕組み。
- [Wikipedia: Knowledge-based recommender system](https://en.wikipedia.org/wiki/Knowledge-based_recommender_system)
  条件を直接聞いて選ぶ方式の概説。利点と、知識を人が用意する手間の両方に触れている。Use for: このアプリの方式の位置づけ。入り口として使い、根拠には一次資料を当たる。

## Wisdom (Communities)

- [ACM RecSys](https://recsys.acm.org/)
  推薦システムの国際会議。Use for: 実務者と研究者の議論を追う。

## Gaps

- コーヒーの好みを少ない項目で表す時の妥当性を確かめた、信頼できる資料は未調査。
