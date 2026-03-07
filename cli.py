#!/usr/bin/env python3
"""data-fetchers: 各種SNSからデータを取得する統一CLIツール"""

import argparse


def cmd_x(args):
    from fetchers.x.client import fetch
    fetch(args.username, count=args.count, output_file=args.output)


def cmd_youtube(args):
    from fetchers.youtube.transcript.client import fetch
    fetch(args.channel, count=args.count, output_file=args.output, languages=args.lang)


def cmd_youtube_analyze(args):
    from fetchers.youtube.analyze.client import fetch
    fetch(args.channel, count=args.count, output_file=args.output)


def main():
    parser = argparse.ArgumentParser(description="各種SNSからデータを取得する")
    subparsers = parser.add_subparsers(dest="platform", required=True)

    # X (Twitter)
    x_parser = subparsers.add_parser("x", help="X (Twitter) のポストを取得")
    x_parser.add_argument("username", help="取得対象のXユーザー名（@なし）")
    x_parser.add_argument("count", nargs="?", type=int, default=None, help="取得件数（省略時は全件取得）")
    x_parser.add_argument("-o", "--output", help="出力ファイル名（デフォルト: <username>_posts.json）")
    x_parser.set_defaults(func=cmd_x)

    # YouTube
    yt_parser = subparsers.add_parser("youtube", help="YouTube チャンネルの動画字幕を取得")
    yt_parser.add_argument("channel", help="チャンネルURL、ハンドル名、またはチャンネルID")
    yt_parser.add_argument("count", nargs="?", type=int, default=None, help="取得件数（省略時は全件取得）")
    yt_parser.add_argument("-o", "--output", help="出力ファイル名")
    yt_parser.add_argument("--lang", nargs="+", default=["ja", "en"], help="字幕の言語優先順（デフォルト: ja en）")
    yt_parser.set_defaults(func=cmd_youtube)

    # YouTube Analyze
    ya_parser = subparsers.add_parser("youtube-analyze", help="YouTube動画をDLしてGemini APIで分析")
    ya_parser.add_argument("channel", help="チャンネルURL、ハンドル名、またはチャンネルID")
    ya_parser.add_argument("count", nargs="?", type=int, default=None, help="取得件数（省略時は全件取得）")
    ya_parser.add_argument("-o", "--output", help="出力ファイル名")
    ya_parser.set_defaults(func=cmd_youtube_analyze)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
