#!/usr/bin/env python3


import sqlite3
import os
import re
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "blog-secret-key"
DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blog.db")

CATEGORIES = ["Python", "Flask", "Tutorial", "Projects", "Tips", "General"]

def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                title     TEXT NOT NULL,
                content   TEXT NOT NULL,
                category  TEXT DEFAULT 'General',
                slug      TEXT UNIQUE,
                views     INTEGER DEFAULT 0,
                created   TEXT DEFAULT (datetime('now','localtime')),
                updated   TEXT
            )
        """)
        conn.commit()

def make_slug(title):
    slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
    return slug

def simple_markdown(text):
    """Very basic markdown-like formatting."""
    text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*(.*?)\*',     r'<em>\1</em>',         text)
    text = re.sub(r'`(.*?)`',       r'<code>\1</code>',      text)
    text = re.sub(r'^# (.+)$',      r'<h2>\1</h2>',  text, flags=re.MULTILINE)
    text = re.sub(r'^## (.+)$',     r'<h3>\1</h3>',  text, flags=re.MULTILINE)
    text = re.sub(r'^### (.+)$',    r'<h4>\1</h4>',  text, flags=re.MULTILINE)
    text = '\n'.join(
        f'<p>{line}</p>' if line.strip() and not line.startswith('<h') else line
        for line in text.split('\n')
    )
    return text

@app.route("/")
def home():
    category = request.args.get("category","")
    search   = request.args.get("search","").strip()
    with get_db() as conn:
        if search:
            posts = conn.execute(
                "SELECT * FROM posts WHERE title LIKE ? OR content LIKE ? ORDER BY created DESC",
                (f"%{search}%", f"%{search}%")
            ).fetchall()
        elif category:
            posts = conn.execute(
                "SELECT * FROM posts WHERE category=? ORDER BY created DESC", (category,)
            ).fetchall()
        else:
            posts = conn.execute(
                "SELECT * FROM posts ORDER BY created DESC"
            ).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
    return render_template("index.html", posts=posts, categories=CATEGORIES,
                           active_cat=category, search=search, total=total)

@app.route("/post/<slug>")
def post(slug):
    with get_db() as conn:
        p = conn.execute("SELECT * FROM posts WHERE slug=?", (slug,)).fetchone()
        if not p:
            flash("Post not found.", "error")
            return redirect(url_for("home"))
        conn.execute("UPDATE posts SET views = views + 1 WHERE slug=?", (slug,))
        conn.commit()
    content = simple_markdown(p["content"])
    return render_template("post.html", post=p, content=content)

@app.route("/new", methods=["GET","POST"])
def new_post():
    if request.method == "POST":
        title    = request.form.get("title","").strip()
        content  = request.form.get("content","").strip()
        category = request.form.get("category","General")
        if not title or not content:
            flash("Title and content are required!", "error")
        else:
            slug = make_slug(title)
            try:
                with get_db() as conn:
                    conn.execute(
                        "INSERT INTO posts (title,content,category,slug) VALUES (?,?,?,?)",
                        (title, content, category, slug)
                    )
                    conn.commit()
                flash("Post published! ✔", "success")
                return redirect(url_for("post", slug=slug))
            except Exception:
                flash("A post with this title already exists!", "error")
    return render_template("edit.html", post=None, categories=CATEGORIES)

@app.route("/edit/<int:pid>", methods=["GET","POST"])
def edit_post(pid):
    with get_db() as conn:
        p = conn.execute("SELECT * FROM posts WHERE id=?", (pid,)).fetchone()
    if not p:
        flash("Post not found.", "error")
        return redirect(url_for("home"))

    if request.method == "POST":
        title    = request.form.get("title","").strip()
        content  = request.form.get("content","").strip()
        category = request.form.get("category","General")
        updated  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with get_db() as conn:
            conn.execute(
                "UPDATE posts SET title=?,content=?,category=?,updated=? WHERE id=?",
                (title, content, category, updated, pid)
            )
            conn.commit()
        flash("Post updated! ✔", "success")
        return redirect(url_for("post", slug=p["slug"]))

    return render_template("edit.html", post=p, categories=CATEGORIES)

@app.route("/delete/<int:pid>")
def delete_post(pid):
    with get_db() as conn:
        conn.execute("DELETE FROM posts WHERE id=?", (pid,))
        conn.commit()
    flash("Post deleted.", "info")
    return redirect(url_for("home"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)