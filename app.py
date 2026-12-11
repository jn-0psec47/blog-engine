import os
import json
import time
from flask import Flask, render_template
from flask_autoindex import AutoIndex
from config import SECRET_KEY
from scanner import start_scanner

app = Flask(__name__)
app.secret_key = SECRET_KEY

BASE_DIR = "."
POSTS_DIR = os.path.join(BASE_DIR, "posts")
ENCRYPTED_DIR = os.path.join(BASE_DIR, "encrypted")

idx = AutoIndex(app, browse_root=BASE_DIR, add_url_rules=False)



def get_posts():
    published = []
    for fname in sorted(os.listdir(POSTS_DIR), reverse=True):
        if fname.endswith(".html"):
            published.append({
                "id": fname.replace(".html", ""),
                "locked": False,
                "title": fname.replace(".html", "").replace("-", " "),
            })

    locked = []
    for fname in sorted(os.listdir(ENCRYPTED_DIR)):
        if fname.endswith(".meta"):
            meta_path = os.path.join(ENCRYPTED_DIR, fname)
            with open(meta_path, "r") as f:
                meta = json.load(f)
            locked.append({
                "locked": True,
                "title": meta["title"],
                "unlock_at": meta["unlock_at"],
            })

    return published + locked


def get_next_unlock():
    """soonest unlock_at across all locked posts, for the homepage countdown"""
    soonest = None
    for fname in os.listdir(ENCRYPTED_DIR):
        if fname.endswith(".meta"):
            with open(os.path.join(ENCRYPTED_DIR, fname), "r") as f:
                meta = json.load(f)
            if soonest is None or meta["unlock_at"] < soonest:
                soonest = meta["unlock_at"]
    return soonest


def format_countdown(unlock_at):
    if unlock_at is None:
        return "—"
    remaining = max(0, unlock_at - time.time())
    h = int(remaining // 3600)
    m = int((remaining % 3600) // 60)
    s = int(remaining % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


@app.route("/")
def home():
    posts = get_posts()
    countdown = format_countdown(get_next_unlock())
    return render_template("index.html", posts=posts, countdown=countdown)


@app.route("/files/")
@app.route("/files/<path:path>")
def browse(path="."):
    return idx.render_autoindex(path, endpoint="browse")

start_scanner()

if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
