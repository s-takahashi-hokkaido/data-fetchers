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

### YouTube（字幕テキスト取得）

[Google Cloud Console](https://console.cloud.google.com/) でYouTube Data API v3を有効化し、APIキーを取得して `.env` に設定してください。

```
YOUTUBE_API_KEY=your_api_key_here
```

```bash
# チャンネルの全動画の字幕を取得
python cli.py youtube @チャンネルハンドル名

# 最新10件だけ取得
python cli.py youtube @チャンネルハンドル名 10

# 出力ファイル名を指定
python cli.py youtube @チャンネルハンドル名 -o output.json

# 字幕の言語優先順を指定（デフォルト: ja en）
python cli.py youtube @チャンネルハンドル名 --lang ja en ko
```

チャンネルの指定方法:
- ハンドル名: `@べけちゃんねる`
- チャンネルURL: `https://www.youtube.com/@べけちゃんねる`
- チャンネルID: `UCpCb_zpPAIgw6RBZ4JO_Faw`

#### 出力形式

```json
{
  "channel_id": "UCpCb_zpPAIgw6RBZ4JO_Faw",
  "channel_title": "べけちゃんねる",
  "total_count": 225,
  "transcript_count": 31,
  "videos": [
    {
      "video_id": "zyQ51dqOp_0",
      "title": "動画タイトル",
      "description": "動画説明",
      "published_at": "2026-03-05T11:13:19Z",
      "transcript": "字幕テキスト全文..."
    }
  ]
}
```

### YouTube Analyze（動画分析）

Gemini APIで動画の映像+音声を直接分析します。字幕が取れない動画や、映像に依存する情報を取得したい場合に使用します。

GCPプロジェクトで [Vertex AI API](https://console.cloud.google.com/apis/library/aiplatform.googleapis.com) を有効化し、`.env` にプロジェクトIDを設定してください。また、ADC認証と [yt-dlp](https://github.com/yt-dlp/yt-dlp) が必要です。

```bash
gcloud auth application-default login
```

```
GCP_PROJECT_ID=your_project_id
GCP_LOCATION=us-central1  # 省略時のデフォルト
```

```bash
# チャンネルの全動画を分析
python cli.py youtube-analyze @チャンネルハンドル名

# 最新5件だけ分析
python cli.py youtube-analyze @チャンネルハンドル名 5

# 出力ファイル名を指定
python cli.py youtube-analyze @チャンネルハンドル名 -o output.json
```

#### 出力形式

```json
{
  "channel_id": "UCpCb_zpPAIgw6RBZ4JO_Faw",
  "channel_title": "べけちゃんねる",
  "total_count": 5,
  "analyzed_count": 5,
  "videos": [
    {
      "video_id": "zyQ51dqOp_0",
      "title": "動画タイトル",
      "description": "動画説明",
      "published_at": "2026-03-05T11:13:19Z",
      "analysis": "## タイトル\n..."
    }
  ]
}
```

## 注意事項

### X
- X API の制約により、取得できるのは**直近約3,200件**までです
- 従量課金制のため、APIコストが発生します（読み取り: 約$0.005/件）
- レート制限に達した場合は自動で待機・リトライします

### YouTube（字幕）
- 字幕はYouTubeの自動生成字幕を取得（投稿者が手動で付けた字幕がある場合はそちらを優先）
- 短い動画や音声のない動画は字幕が取得できない場合があります
- 短時間に大量取得するとYouTubeにIPブロックされる場合があります（リクエスト間に1.5秒のスリープを挿入済み）
- 自動生成字幕は誤変換を含むことがあります

### YouTube Analyze（動画分析）
- yt-dlpによるYouTube動画のダウンロードはYouTubeの利用規約的にグレーゾーンです
- 動画の長さに応じてGemini APIのトークン消費が大きくなります。実行前に確認プロンプトが表示されます
- Gemini File APIの上限は1ファイル2GBです。低画質（360p〜480p）でダウンロードするため通常は問題ありません
- ダウンロードした動画ファイルは分析後に自動削除されます
