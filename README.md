# マスターの豆えらび

喫茶店のマスターが3つの質問で好みを聞き、楽天市場の豆から3件を薦めます。仕様は [docs/spec.md](docs/spec.md) にあります。

## 動かす

[uv](https://docs.astral.sh/uv/) と Node.js が要ります。

```bash
cd frontend && npm install && npm run build
```

```bash
cd backend && uv run uvicorn --factory coffee_app.main:app --host 127.0.0.1 --port 8000
```

http://127.0.0.1:8000 を開きます。

### おすすめの言葉を Gemini に作らせる

おすすめを出す時のマスターの言葉と、豆ごとの理由文だけに使います。モデルは Gemini 3.8 Flash です。キーがない時や、Gemini から使える返事が来ない時は、定型文になります。

1. [Google AI Studio](https://aistudio.google.com/apikey) で API キーを作ります。
2. リポジトリ直下に `.env` を作り、次の1行を書きます。`.env` は git に入りません。

   ```
   GEMINI_API_KEY=ここにキー
   ```

3. `.env` を読む形でサーバーを起動します。

   ```bash
   cd backend && uv run --env-file ../.env uvicorn --factory coffee_app.main:app --host 127.0.0.1 --port 8000
   ```

定型文になった時は、サーバーを起動したターミナルに理由が出ます。

### 画面を直しながら確かめる

サーバーを動かしたまま `frontend` で `npm run dev` を実行します。

## テスト

```bash
cd backend && uv run pytest
```

```bash
cd frontend && npx playwright install chromium && npm run e2e
```

e2e は Gemini を使わず、撮った画面を `docs/screenshots/` に上書きします。薦めた記録は一時フォルダーに書くので、実際の記録には混ざりません。

## 構成

| 場所 | 役割 |
| --- | --- |
| `backend/src/coffee_recommender` | 豆の絞り込みと順位付け。FastAPI と画面には依存しない |
| `backend/src/coffee_app` | API と、マスターの言葉(Gemini と定型文) |
| `frontend/src` | 3つの質問とおすすめの画面 |
| `data/taste_scores.json` | 苦味、酸味、コク、ライト、香りの点数と根拠の語。手で直す |
| `data/beans.json` | アプリが読む豆の表 |

## 薦めた記録を集計する

おすすめを出すたびに、答えと薦めた豆を `data/logs/recommendations.jsonl` に1行ずつ残します。git には入りません。次のコマンドで、豆が足りなかった条件、豆のない地図の場所、選ばれた場所、香り、苦手なもの、予算と価格の好み、薦めた回数の多い豆を表にします。

```bash
cd backend && uv run python scripts/analyze_log.py
```

「豆を足すとよい条件」には、薦めた豆が3件未満、「合う」豆が2件未満、寄り道の豆がない、のどれかに当てはまる答えの組み合わせが出ます。6つの瓶で聞いていた頃の記録は件数だけを出し、集計には混ぜません。1行が1つの JSON なので、pandas の `read_json(path, lines=True)` でも読めます。

記録の場所は、環境変数 `COFFEE_LOG_PATH` で変えられます。

## 豆の表を直す

価格、在庫、甘み、すっきりは `data/beans_48.xlsx`、それ以外の味と香りは `data/taste_scores.json` を直し、次を実行します。点数や根拠の語に不備があるか、2つのファイルの豆が食い違えば止まります。

```bash
cd backend && uv run python scripts/import_beans.py
```
