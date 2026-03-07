"""YouTube チャンネルの動画一覧と字幕テキストを取得するモジュール"""

import os
import sys
import time

import requests
from dotenv import load_dotenv
from youtube_transcript_api import YouTubeTranscriptApi

BASE_URL = "https://www.googleapis.com/youtube/v3"


def get_api_key():
    load_dotenv()
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key:
        print("エラー: .env ファイルに YOUTUBE_API_KEY が設定されていません。", file=sys.stderr)
        print("  .env ファイルに以下を追加してください:", file=sys.stderr)
        print("  YOUTUBE_API_KEY=your_api_key_here", file=sys.stderr)
        sys.exit(1)
    return key


def resolve_channel_id(channel_input, api_key):
    """チャンネルURL、ハンドル名、またはチャンネルIDからチャンネルIDを解決する"""
    # すでにチャンネルIDの場合（UCで始まる）
    if channel_input.startswith("UC"):
        return channel_input

    # URLからハンドルやチャンネルIDを抽出
    if "youtube.com" in channel_input:
        if "/channel/" in channel_input:
            return channel_input.split("/channel/")[1].split("/")[0].split("?")[0]
        if "/@" in channel_input:
            channel_input = channel_input.split("/@")[1].split("/")[0].split("?")[0]
        elif "/c/" in channel_input:
            channel_input = channel_input.split("/c/")[1].split("/")[0].split("?")[0]

    # @を除去
    channel_input = channel_input.lstrip("@")

    # ハンドル名からチャンネルIDを検索
    params = {"part": "id", "forHandle": channel_input, "key": api_key}
    resp = requests.get(f"{BASE_URL}/channels", params=params)
    resp.raise_for_status()
    data = resp.json()

    if data.get("items"):
        return data["items"][0]["id"]

    # forHandleで見つからない場合、検索APIで試行
    params = {"part": "snippet", "q": channel_input, "type": "channel", "maxResults": 1, "key": api_key}
    resp = requests.get(f"{BASE_URL}/search", params=params)
    resp.raise_for_status()
    data = resp.json()

    if data.get("items"):
        return data["items"][0]["snippet"]["channelId"]

    print(f"エラー: チャンネル '{channel_input}' が見つかりません。", file=sys.stderr)
    sys.exit(1)


def get_channel_info(channel_id, api_key):
    """チャンネル名とアップロード再生リストIDを取得"""
    params = {"part": "snippet,contentDetails", "id": channel_id, "key": api_key}
    resp = requests.get(f"{BASE_URL}/channels", params=params)
    resp.raise_for_status()
    data = resp.json()

    if not data.get("items"):
        print(f"エラー: チャンネルID '{channel_id}' が見つかりません。", file=sys.stderr)
        sys.exit(1)

    item = data["items"][0]
    return {
        "channel_title": item["snippet"]["title"],
        "uploads_playlist_id": item["contentDetails"]["relatedPlaylists"]["uploads"],
    }


def fetch_video_list(uploads_playlist_id, api_key, limit=None):
    """アップロード再生リストから動画一覧を取得"""
    videos = []
    params = {"part": "snippet", "playlistId": uploads_playlist_id, "maxResults": 50, "key": api_key}

    page = 1
    while True:
        resp = requests.get(f"{BASE_URL}/playlistItems", params=params)
        resp.raise_for_status()
        data = resp.json()

        for item in data.get("items", []):
            snippet = item["snippet"]
            videos.append({
                "video_id": snippet["resourceId"]["videoId"],
                "title": snippet["title"],
                "description": snippet["description"],
                "published_at": snippet["publishedAt"],
            })

        label = f"（最大 {limit}件）" if limit else "（全件）"
        print(f"  ページ {page}: {len(data.get('items', []))}件取得 (累計 {len(videos)}件) {label}", file=sys.stderr)

        if limit and len(videos) >= limit:
            videos = videos[:limit]
            break

        next_token = data.get("nextPageToken")
        if not next_token:
            break

        params["pageToken"] = next_token
        page += 1

    return videos


_transcript_api = YouTubeTranscriptApi()


def fetch_transcript(video_id, languages=None):
    """動画の字幕テキストを取得する。取得できない場合はNoneを返す"""
    if languages is None:
        languages = ["ja", "en"]
    try:
        result = _transcript_api.fetch(video_id, languages=languages)
        return " ".join(snippet.text for snippet in result.snippets)
    except Exception:
        return None


def fetch(channel, count=None, output_file=None, languages=None):
    """エントリポイント: チャンネルを指定して動画の字幕テキストを取得し、JSONファイルに保存する"""
    import json
    from pathlib import Path

    api_key = get_api_key()

    print(f"チャンネルIDを解決中...", file=sys.stderr)
    channel_id = resolve_channel_id(channel, api_key)
    print(f"  チャンネルID: {channel_id}", file=sys.stderr)

    channel_info = get_channel_info(channel_id, api_key)
    print(f"  チャンネル名: {channel_info['channel_title']}", file=sys.stderr)

    print(f"動画一覧を取得中...", file=sys.stderr)
    videos = fetch_video_list(channel_info["uploads_playlist_id"], api_key, limit=count)

    print(f"字幕テキストを取得中... ({len(videos)}件)", file=sys.stderr)
    success_count = 0
    for i, video in enumerate(videos, 1):
        if i > 1:
            time.sleep(1.5)
        transcript = fetch_transcript(video["video_id"], languages=languages)
        video["transcript"] = transcript
        status = "OK" if transcript else "字幕なし"
        if transcript:
            success_count += 1
        print(f"  [{i}/{len(videos)}] {video['title'][:40]}... → {status}", file=sys.stderr)

    output_dir = Path("output/youtube/transcript")
    output_dir.mkdir(parents=True, exist_ok=True)

    channel_name = channel_info["channel_title"].replace(" ", "_").replace("/", "_")
    output_file = output_file or str(output_dir / f"{channel_name}_videos.json")

    result = {
        "channel_id": channel_id,
        "channel_title": channel_info["channel_title"],
        "total_count": len(videos),
        "transcript_count": success_count,
        "videos": videos,
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\n完了: {len(videos)}件の動画（うち字幕取得 {success_count}件）を {output_file} に保存しました。", file=sys.stderr)
