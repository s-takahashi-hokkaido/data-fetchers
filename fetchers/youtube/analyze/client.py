"""YouTube動画をダウンロードしてGemini APIで分析するモジュール"""

import json
import os
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from fetchers.youtube.transcript.client import (
    fetch_video_list,
    get_api_key,
    get_channel_info,
    resolve_channel_id,
)

SUMMARY_PROMPT = """\
この動画は地域で活動する人物のYouTubeチャンネルの動画です。
この人物について質問に答えるチャットボットのナレッジベースとして使うため、
以下の情報をできるだけ詳細に抽出してください。情報がない項目は省略してください。

## 基本情報
- 動画の日時・場所

## 活動内容
- 何をしているか（地域紹介、清掃活動、イベント企画、ニュース解説等）を具体的に記述

## 発言内容
- 本人の発言や解説をできるだけ正確に記録
- 地域の課題や魅力に関する言及があれば特に詳しく

## 映像から読み取れる情報
- テロップ、字幕、地名、施設名など映像に映っているテキスト情報
- 場所の様子、参加者の規模感
"""


def get_gcp_config():
    """GCPプロジェクト設定を取得する"""
    load_dotenv()
    project = os.environ.get("GCP_PROJECT_ID")
    if not project:
        print("エラー: .env ファイルに GCP_PROJECT_ID が設定されていません。", file=sys.stderr)
        print("  .env ファイルに以下を追加してください:", file=sys.stderr)
        print("  GCP_PROJECT_ID=your_project_id", file=sys.stderr)
        print("\n  また、以下のコマンドでADC認証を済ませてください:", file=sys.stderr)
        print("  gcloud auth application-default login", file=sys.stderr)
        sys.exit(1)
    location = os.environ.get("GCP_LOCATION", "us-central1")
    return project, location


def download_video(video_id, output_dir):
    """yt-dlpで動画を低画質でダウンロードする"""
    import yt_dlp

    output_path = os.path.join(output_dir, f"{video_id}.mp4")
    ydl_opts = {
        "format": "worst[ext=mp4]/worst",
        "outtmpl": output_path,
        "quiet": True,
        "no_warnings": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([f"https://www.youtube.com/watch?v={video_id}"])
    return output_path


def analyze_video_with_gemini(client, video_path):
    """動画ファイルをインラインで渡してGeminiで分析する"""
    print(f"    分析中...", file=sys.stderr)
    with open(video_path, "rb") as f:
        video_bytes = f.read()

    video_part = types.Part.from_bytes(data=video_bytes, mime_type="video/mp4")
    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[video_part, SUMMARY_PROMPT],
    )

    return response.text


def fetch(channel, count=None, output_file=None):
    """エントリポイント: チャンネルの動画をDLしてGeminiで分析し、JSONに保存する"""
    youtube_api_key = get_api_key()
    project, location = get_gcp_config()

    gemini_client = genai.Client(vertexai=True, project=project, location=location)

    print(f"チャンネルIDを解決中...", file=sys.stderr)
    channel_id = resolve_channel_id(channel, youtube_api_key)
    print(f"  チャンネルID: {channel_id}", file=sys.stderr)

    channel_info = get_channel_info(channel_id, youtube_api_key)
    print(f"  チャンネル名: {channel_info['channel_title']}", file=sys.stderr)

    print(f"動画一覧を取得中...", file=sys.stderr)
    videos = fetch_video_list(channel_info["uploads_playlist_id"], youtube_api_key, limit=count)

    # 確認プロンプト
    print(f"\n対象動画数: {len(videos)}件", file=sys.stderr)
    print(f"各動画をダウンロード → Gemini APIで分析します。", file=sys.stderr)
    print(f"APIコストが発生します。続行しますか？ [y/N]: ", end="", file=sys.stderr)
    confirm = input().strip().lower()
    if confirm != "y":
        print("中止しました。", file=sys.stderr)
        return

    results = []
    with tempfile.TemporaryDirectory() as tmp_dir:
        for i, video in enumerate(videos, 1):
            video_id = video["video_id"]
            title = video["title"]
            print(f"\n[{i}/{len(videos)}] {title[:50]}", file=sys.stderr)

            try:
                print(f"    ダウンロード中...", file=sys.stderr)
                video_path = download_video(video_id, tmp_dir)

                analysis = analyze_video_with_gemini(gemini_client, video_path)

                results.append({
                    "video_id": video_id,
                    "title": title,
                    "description": video["description"],
                    "published_at": video["published_at"],
                    "analysis": analysis,
                })
                print(f"    完了", file=sys.stderr)

                # DL済み動画を即削除してディスク節約
                os.remove(video_path)

            except Exception as e:
                print(f"    エラー: {e}", file=sys.stderr)
                results.append({
                    "video_id": video_id,
                    "title": title,
                    "description": video["description"],
                    "published_at": video["published_at"],
                    "analysis": None,
                    "error": str(e),
                })

    output_dir = Path("output/youtube/analyze")
    output_dir.mkdir(parents=True, exist_ok=True)

    channel_name = channel_info["channel_title"].replace(" ", "_").replace("/", "_")
    output_file = output_file or str(output_dir / f"{channel_name}_analysis.json")

    success_count = sum(1 for r in results if r.get("analysis"))
    result_data = {
        "channel_id": channel_id,
        "channel_title": channel_info["channel_title"],
        "total_count": len(results),
        "analyzed_count": success_count,
        "videos": results,
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(result_data, f, ensure_ascii=False, indent=2)

    print(f"\n完了: {len(results)}件の動画（うち分析成功 {success_count}件）を {output_file} に保存しました。", file=sys.stderr)
