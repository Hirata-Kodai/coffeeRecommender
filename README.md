# マスターの豆えらび

喫茶店のマスターが3つの質問で好みを聞き、楽天市場の豆から3件を薦めます。仕様は [docs/spec.md](docs/spec.md) にあります。

## 画面

| 1 好きな味を地図で選ぶ | 2 香りと苦手なものを選ぶ |
| --- | --- |
| ![味の地図から、近い味を選ぶ画面](docs/screenshots/2-map-chosen.png) | ![好きな香りと、苦手なものを選ぶ画面](docs/screenshots/3-detail.png) |
| **3 予算と価格の好みを選ぶ** | **4 おすすめの3件と、その理由** |
| ![100gあたりの予算と、価格の好みを選ぶ画面](docs/screenshots/4-budget.png) | ![おすすめの豆3件と、予算などで下げた豆の画面](docs/screenshots/5-result.png) |

スマホでも使えます。AWS に置いた時は、最初に合言葉を聞きます。

<p>
  <img align="top" src="docs/screenshots/10-mobile-map.png" width="200" alt="スマホの味の地図">
  <img align="top" src="docs/screenshots/11-mobile-detail.png" width="200" alt="スマホの香りと苦手なもの">
  <img align="top" src="docs/screenshots/13-entrance.png" width="360" alt="合言葉の画面">
</p>

画像は e2e テストで撮ったもので、おすすめの言葉は定型文です。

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

## AWS に公開する

自分と知人だけが使う形で、東京の AWS Lambda に置きます。AWS CLI と Docker が要ります。コマンドはリポジトリ直下で実行します。

### 使っている AWS のサービス

実線はアプリを使う時、点線は公開する時の流れです。

```mermaid
flowchart LR
  browser["ブラウザ"]
  mac["自分の Mac<br>infra/deploy.sh"]
  gemini["Gemini API<br>おすすめの言葉"]

  subgraph aws["AWS 東京リージョン"]
    lambda["Lambda + 関数 URL<br>画面と API"]
    ssm["SSM パラメータストア<br>合言葉と Gemini のキー"]
    s3["S3<br>薦めた記録"]
    logs["CloudWatch Logs<br>動作ログ"]
    ecr["ECR<br>コンテナ"]
    cfn["CloudFormation<br>AWS の設定"]
  end

  browser -->|"HTTPS"| lambda
  lambda -->|"起動時に読む"| ssm
  lambda -->|"1件ずつ書く"| s3
  lambda --> logs
  lambda -->|"HTTPS"| gemini
  mac -.->|"docker push"| ecr
  mac -.->|"deploy"| cfn
  cfn -.->|"作る、更新する"| lambda
  ecr -.->|"コンテナを渡す"| lambda
```

| サービス | 使い方 | 設定 |
| --- | --- | --- |
| Lambda | 画面と API を1つのコンテナで動かす。使われていない時は止まる | arm64、メモリ 1024 MB、30秒で打ち切り、同時に20まで |
| Lambda 関数 URL | ブラウザから開く URL。誰でも届くので、合言葉はアプリが確かめる | 認証なし(`NONE`) |
| SSM パラメータストア | `/coffee/guests/` に合言葉、`/coffee/gemini-api-key` にキーを置く | 暗号化(`SecureString`) |
| S3 | 薦めた記録を `records/` に1件1ファイルで残す | 非公開。スタックを消しても残る |
| CloudWatch Logs | 起動の失敗や、Gemini を使えなかった理由を見る | 30日で消える |
| ECR | コンテナのイメージを置く | 新しい3つだけ残す |
| IAM | Lambda に許すのは、上の SSM を読む、S3 の `records/` に書く、ログを書く、の3つだけ | 専用のロール |
| CloudFormation | Lambda、関数 URL、S3、ログ、IAM をまとめて作る | [infra/template.yaml](infra/template.yaml) |

SSM の値は手順2と3で、ECR は `infra/deploy.sh` が作ります。この2つは CloudFormation の外にあります。

### 1. AWS にログインする

```bash
aws login --region ap-northeast-1
```

アクセスキーなどを設定済みなら、この手順は要りません。アカウントを使い分けている時は、先に `export AWS_PROFILE=プロファイル名` を実行し、以降のコマンドを同じターミナルで実行します。

### 2. 合言葉を決める

1人に1つ、16文字以上で決めます。`me` の所は人ごとに変えます。次を実行し、合言葉を入力して Enter を押します。入力した文字は画面に出ません。

```bash
read -rs V && aws ssm put-parameter --region ap-northeast-1 --type SecureString --overwrite --name /coffee/guests/me --value "$V"; unset V
```

### 3. Gemini のキーを置く

置かなければ、おすすめの言葉は定型文になります。

```bash
read -rs V && aws ssm put-parameter --region ap-northeast-1 --type SecureString --overwrite --name /coffee/gemini-api-key --value "$V"; unset V
```

### 4. 公開する

```bash
./infra/deploy.sh
```

最後に出る `Url` を開きます。プログラム、豆の表、合言葉、キーのどれを変えた時も、もう一度これを実行します。

大量に開かれた時の料金を抑えるため、同時に動く数は20までにしています。変える時は `MAX_CONCURRENCY=10 ./infra/deploy.sh` のように指定します。新しい AWS アカウントでは、アカウントの上限がもともと小さく、20の指定が断られることがあります。その時は `MAX_CONCURRENCY= ./infra/deploy.sh` とし、指定を外します。

### 知人を外す

合言葉を消してから、公開し直します。

```bash
aws ssm delete-parameter --region ap-northeast-1 --name /coffee/guests/me
```

### 公開をやめる

```bash
aws cloudformation delete-stack --region ap-northeast-1 --stack-name coffee-recommender
```

薦めた記録の S3、コンテナの置き場(ECR)、合言葉とキー(SSM)は残ります。要らなければ別に消します。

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
| `frontend/src` | 合言葉、3つの質問、おすすめの画面 |
| `infra` | AWS の設定と、公開するスクリプト |
| `data/taste_scores.json` | 苦味、酸味、コク、ライト、香りの点数と根拠の語。手で直す |
| `data/beans.json` | アプリが読む豆の表 |

## 薦めた記録を集計する

おすすめを出すたびに、答えと薦めた豆を `data/logs/recommendations.jsonl` に1行ずつ残します。git には入りません。次のコマンドで、豆が足りなかった条件、豆のない地図の場所、選ばれた場所、香り、苦手なもの、予算と価格の好み、薦めた回数の多い豆を表にします。

```bash
cd backend && uv run python scripts/analyze_log.py
```

「豆を足すとよい条件」には、薦めた豆が3件未満、「合う」豆が2件未満、寄り道の豆がない、のどれかに当てはまる答えの組み合わせが出ます。6つの瓶で聞いていた頃の記録は件数だけを出し、集計には混ぜません。1行が1つの JSON なので、pandas の `read_json(path, lines=True)` でも読めます。

記録の場所は、環境変数 `COFFEE_LOG_PATH` で変えられます。

AWS で使った分は、S3 から取り寄せてから一緒に集計します。`バケット名` は、公開した時に出る `RecordsBucket` です。

```bash
aws s3 sync s3://バケット名/records data/logs/cloud
```

```bash
cd backend && uv run python scripts/analyze_log.py ../data/logs/recommendations.jsonl ../data/logs/cloud
```

## 豆の表を直す

価格、在庫、甘み、すっきりは `data/beans_48.xlsx`、それ以外の味と香りは `data/taste_scores.json` を直し、次を実行します。点数や根拠の語に不備があるか、2つのファイルの豆が食い違えば止まります。

```bash
cd backend && uv run python scripts/import_beans.py
```
