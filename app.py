"""ドキュメント管理 Web UI"""

from flask import Flask, redirect, render_template, request, url_for

from models import (
    create_document,
    delete_document,
    get_all_documents,
    get_document,
    init_db,
    update_document,
)

app = Flask(__name__)


@app.route("/")
def index():
    """ドキュメント一覧画面"""
    documents = get_all_documents()
    return render_template("list.html", documents=documents)


@app.route("/documents/new")
def new_document():
    """ドキュメント新規登録画面"""
    return render_template("form.html", document=None, is_copy=False)


@app.route("/documents/<int:doc_id>/copy")
def copy_document(doc_id):
    """ドキュメントコピー → 登録画面に遷移（コピー元のデータを引き継ぎ）"""
    source = get_document(doc_id)
    if not source:
        return redirect(url_for("index"))
    # タイトルに「コピー」を付与して区別
    source["title"] = f"{source['title']}（コピー）"
    # IDを除去して新規作成扱いにする
    source.pop("id", None)
    source.pop("created_at", None)
    source.pop("updated_at", None)
    return render_template("form.html", document=source, is_copy=True)


@app.route("/documents", methods=["POST"])
def create():
    """ドキュメント新規作成（POST）"""
    title = request.form.get("title", "").strip()
    platform = request.form.get("platform", "").strip()
    description = request.form.get("description", "").strip()
    content = request.form.get("content", "").strip()

    if not title:
        return render_template(
            "form.html",
            document={"title": title, "platform": platform, "description": description, "content": content},
            is_copy=False,
            error="タイトルは必須です。",
        )

    create_document(title, platform, description, content)
    return redirect(url_for("index"))


@app.route("/documents/<int:doc_id>/edit")
def edit_document(doc_id):
    """ドキュメント編集画面"""
    document = get_document(doc_id)
    if not document:
        return redirect(url_for("index"))
    return render_template("form.html", document=document, is_copy=False)


@app.route("/documents/<int:doc_id>", methods=["POST"])
def update(doc_id):
    """ドキュメント更新（POST）"""
    title = request.form.get("title", "").strip()
    platform = request.form.get("platform", "").strip()
    description = request.form.get("description", "").strip()
    content = request.form.get("content", "").strip()

    if not title:
        document = {"id": doc_id, "title": title, "platform": platform, "description": description, "content": content}
        return render_template("form.html", document=document, is_copy=False, error="タイトルは必須です。")

    update_document(doc_id, title, platform, description, content)
    return redirect(url_for("index"))


@app.route("/documents/<int:doc_id>/delete", methods=["POST"])
def delete(doc_id):
    """ドキュメント削除（POST）"""
    delete_document(doc_id)
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
