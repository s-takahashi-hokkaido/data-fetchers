# data-fetchers

各種SNS・動画プラットフォームからデータを取得するCLIツール集。

## セットアップ

### 1. 依存パッケージのインストール

```bash
pip install -r requirements.txt
```

### 2. APIキーの設定

```bash
cp .env.example .env
```

`.env` ファイルに各プラットフォームのAPIキーを設定してください。

## 使い方

```bash
python cli.py <platform> [オプション]
```

### X (Twitter)

[X Developer Portal](https://developer.x.com/) でBearer Tokenを取得し、`.env` に設定してください。

```
X_BEARER_TOKEN=your_token_here
```

```bash
# 全件取得（最大約3,200件）
python cli.py x <ユーザー名>

# 件数を指定して取得
python cli.py x <ユーザー名> <件数>

# 出力ファイル名を指定
python cli.py x <ユーザー名> -o output.json
```

#### 例

```bash
python cli.py x elonmusk          # 全件取得 → output/x/elonmusk_posts.json
python cli.py x elonmusk 50       # 最新50件を取得
python cli.py x @elonmusk 100 -o elon.json  # 出力先を指定
```

#### 出力形式

```json
{
  "username": "elonmusk",
  "user_id": "44196397",
  "total_count": 100,
  "tweets": [
    {
      "id": "123456789",
      "text": "ツイート本文",
      "created_at": "2026-03-06T12:00:00.000Z",
      "public_metrics": {
        "retweet_count": 10,
        "reply_count": 5,
        "like_count": 100
      },
      "referenced_tweets": [
        {
          "type": "retweeted",
          "id": "987654321",
          "tweet": {
            "id": "987654321",
            "text": "元ツイートの本文",
            "author_id": "111111111"
          }
        }
      ]
    }
  ]
}
```

#### ツイート種別の判定

| 種別 | `referenced_tweets.type` |
|------|--------------------------|
| 通常ツイート | `referenced_tweets` なし |
| リツイート | `retweeted` |
| 引用リツイート | `quoted` |
| リプライ | `replied_to` |

## 注意事項

- X API の制約により、取得できるのは**直近約3,200件**までです
- 従量課金制のため、APIコストが発生します（読み取り: 約$0.005/件）
- レート制限に達した場合は自動で待機・リトライします
