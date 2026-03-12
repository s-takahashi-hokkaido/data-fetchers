"""ドキュメント管理用のデータモデル（SQLite）"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime

DB_PATH = "documents.db"


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    """テーブルを作成する（存在しない場合のみ）"""
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                platform TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                content TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.commit()


def get_all_documents():
    """全ドキュメントを取得する"""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM documents ORDER BY updated_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def get_document(doc_id):
    """IDでドキュメントを取得する"""
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM documents WHERE id = ?", (doc_id,)
        ).fetchone()
        return dict(row) if row else None


def create_document(title, platform, description, content):
    """ドキュメントを新規作成する"""
    now = datetime.now().isoformat()
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO documents (title, platform, description, content, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (title, platform, description, content, now, now),
        )
        conn.commit()
        return cursor.lastrowid


def update_document(doc_id, title, platform, description, content):
    """ドキュメントを更新する"""
    now = datetime.now().isoformat()
    with get_db() as conn:
        conn.execute(
            "UPDATE documents SET title = ?, platform = ?, description = ?, content = ?, updated_at = ? "
            "WHERE id = ?",
            (title, platform, description, content, now, doc_id),
        )
        conn.commit()


def delete_document(doc_id):
    """ドキュメントを削除する"""
    with get_db() as conn:
        conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        conn.commit()
