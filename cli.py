#!/usr/bin/env python3
"""data-fetchers: 各種SNSからデータを取得する統一CLIツール"""

import argparse


def cmd_x(args):
    from fetchers.x.client import fetch
    fetch(args.username, count=args.count, output_file=args.output)


def main():
    parser = argparse.ArgumentParser(description="各種SNSからデータを取得する")
    subparsers = parser.add_subparsers(dest="platform", required=True)

    # X (Twitter)
    x_parser = subparsers.add_parser("x", help="X (Twitter) のポストを取得")
    x_parser.add_argument("username", help="取得対象のXユーザー名（@なし）")
    x_parser.add_argument("count", nargs="?", type=int, default=None, help="取得件数（省略時は全件取得）")
    x_parser.add_argument("-o", "--output", help="出力ファイル名（デフォルト: <username>_posts.json）")
    x_parser.set_defaults(func=cmd_x)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
