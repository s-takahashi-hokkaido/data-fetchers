#!/usr/bin/env python3
"""特定のXユーザーの過去ポストを全取得するCLIツール"""

import argparse
import json
import os
import sys
import time

import requests
from dotenv import load_dotenv

BASE_URL = "https://api.x.com/2"


def get_bearer_token():
    load_dotenv()
    token = os.environ.get("X_BEARER_TOKEN")
    if not token:
        print("エラー: .env ファイルに X_BEARER_TOKEN が設定されていません。", file=sys.stderr)
        print("  .env ファイルに以下を追加してください:", file=sys.stderr)
        print("  X_BEARER_TOKEN=your_token_here", file=sys.stderr)
        sys.exit(1)
    return token


def get_user_id(username, headers):
    resp = requests.get(f"{BASE_URL}/users/by/username/{username}", headers=headers)
    if resp.status_code == 401:
        print("エラー: Bearer Token が無効です。", file=sys.stderr)
        sys.exit(1)
    if resp.status_code == 404 or "data" not in resp.json():
        print(f"エラー: ユーザー '@{username}' が見つかりません。", file=sys.stderr)
        sys.exit(1)
    if resp.status_code == 429:
        print("エラー: レート制限に達しました。しばらく待ってから再実行してください。", file=sys.stderr)
        sys.exit(1)
    resp.raise_for_status()
    return resp.json()["data"]["id"]


def fetch_all_tweets(user_id, headers, limit=None):
    # API最小値は10なので、10未満は10として扱う
    if limit and limit < 10:
        limit = 10

    all_tweets = []
    params = {
        "max_results": 100,
        "tweet.fields": "created_at,public_metrics,author_id,conversation_id,in_reply_to_user_id,lang,referenced_tweets",
        "expansions": "referenced_tweets.id,referenced_tweets.id.author_id",
    }

    if limit and limit < 100:
        params["max_results"] = limit

    label = f"（最大 {limit}件）" if limit else "（全件）"
    page = 1
    while True:
        resp = requests.get(f"{BASE_URL}/users/{user_id}/tweets", headers=headers, params=params)

        if resp.status_code == 429:
            reset_time = int(resp.headers.get("x-rate-limit-reset", 0))
            wait = max(reset_time - int(time.time()), 1)
            print(f"  レート制限到達。{wait}秒待機中...", file=sys.stderr)
            time.sleep(wait)
            continue

        resp.raise_for_status()
        data = resp.json()

        if "data" in data:
            # includes内の元ツイートをIDで引けるようにする
            included_tweets = {}
            for t in data.get("includes", {}).get("tweets", []):
                included_tweets[t["id"]] = t

            # 各ツイートのreferenced_tweetsに元ツイート本文を埋め込む
            for tweet in data["data"]:
                if "referenced_tweets" in tweet:
                    for ref in tweet["referenced_tweets"]:
                        if ref["id"] in included_tweets:
                            ref["tweet"] = included_tweets[ref["id"]]

            all_tweets.extend(data["data"])
            print(f"  ページ {page}: {len(data['data'])}件取得 (累計 {len(all_tweets)}件) {label}", file=sys.stderr)

        # 件数制限に達したら終了
        if limit and len(all_tweets) >= limit:
            all_tweets = all_tweets[:limit]
            break

        next_token = data.get("meta", {}).get("next_token")
        if not next_token:
            break

        params["pagination_token"] = next_token
        page += 1

    return all_tweets


def main():
    parser = argparse.ArgumentParser(description="Xユーザーの過去ポストを全取得する")
    parser.add_argument("username", help="取得対象のXユーザー名（@なし）")
    parser.add_argument("count", nargs="?", type=int, default=None, help="取得件数（省略時は全件取得）")
    parser.add_argument("-o", "--output", help="出力ファイル名（デフォルト: <username>_posts.json）")
    args = parser.parse_args()

    username = args.username.lstrip("@")
    output_file = args.output or f"{username}_posts.json"

    token = get_bearer_token()
    headers = {"Authorization": f"Bearer {token}"}

    print(f"@{username} のユーザーIDを取得中...", file=sys.stderr)
    user_id = get_user_id(username, headers)
    print(f"  ユーザーID: {user_id}", file=sys.stderr)

    print(f"ツイートを取得中...", file=sys.stderr)
    tweets = fetch_all_tweets(user_id, headers, limit=args.count)

    result = {
        "username": username,
        "user_id": user_id,
        "total_count": len(tweets),
        "tweets": tweets,
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\n完了: {len(tweets)}件のポストを {output_file} に保存しました。", file=sys.stderr)


if __name__ == "__main__":
    main()
