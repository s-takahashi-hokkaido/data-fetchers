# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

各種SNS・動画プラットフォームからデータを取得するCLIツール集。Python製。

## Commands

```bash
pip install -r requirements.txt   # 依存パッケージインストール
python cli.py x <username> [count] [-o file]  # X投稿を取得
```

## Architecture

- `cli.py` — 統一CLIエントリポイント。argparseのサブコマンドで各プラットフォームを振り分け
- `fetchers/<platform>/client.py` — プラットフォームごとの取得ロジック。各clientに`fetch()`関数を公開
- `output/<platform>/` — 取得データの出力先（gitignore対象）
- `.env` — APIキー管理（`X_BEARER_TOKEN`等）

## Adding a New Platform

1. `fetchers/<platform>/client.py` を作成し、`fetch()` 関数を実装
2. `cli.py` にサブコマンドを追加（`cmd_<platform>` → サブパーサー登録）
3. 出力先は `output/<platform>/` に統一
