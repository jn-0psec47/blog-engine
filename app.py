import os
import json
import time
from flask import Flask, render_template, send_file
from flask_autoindex import AutoIndex
from werkzeug.datastructures.mixins import F
from config import SECRET_KEY
from scanner import start_scanner
import io
import os
import tarfile
from functools import wraps
from flask import session, request, redirect, url_for, render_template, abort


ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "changeme")


app = Flask(__name__)
app.secret_key = SECRET_KEY

BASE_DIR = "."
POSTS_DIR = os.path.join(BASE_DIR, "posts")
ENCRYPTED_DIR = os.path.join(BASE_DIR, "encrypted")
TO_POST = os.path.join(BASE_DIR, "to_post")

idx = AutoIndex(app, browse_root=BASE_DIR, add_url_rules=False)

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return wrapper


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin_dashboard"))
        return render_template("admin_login.html", error="Wrong password.")
    return render_template("admin_login.html", error=None)


@app.route("/admin")
@admin_required
def admin_dashboard():
    return render_template("admin_dashboard.html")


@app.route("/admin/upload", methods=["GET", "POST"])
@admin_required
def admin_upload():
    if request.method == "POST":
        file = request.files.get("bundle")
        delay = request.form.get("delay", "").strip()

        if not file or not file.filename.endswith((".tar", ".tar.gz", ".tgz")):
            return render_template("admin_upload.html", error="Upload a .tar or .tar.gz file.")

        try:
            data = file.read()
            with tarfile.open(fileobj=io.BytesIO(data)) as tar:
                tar.extractall(path=TO_POST, filter="fully_trusted")
        except tarfile.TarError as e:
            return render_template("admin_upload.html", error=f"Bad archive: {e}")

        if delay:
            try:
                delay_val = float(delay)
                for member in os.listdir(TO_POST):
                    member_path = os.path.join(TO_POST, member)
                    if os.path.isfile(member_path) or os.path.islink(member_path):
                        with open(member_path + ".delay", "w") as f:
                            f.write(str(delay_val))
            except ValueError:
                pass

        return render_template("admin_upload.html", success="Bundle uploaded.")

    return render_template("admin_upload.html", error=None)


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


ALLOWED_EXT = (".html", ".htm", ".css")

@app.route("/files/")
@app.route("/files/<path:path>")
def browse(path="."):
    requested = os.path.abspath(os.path.join(BASE_DIR, path))

    if not requested.startswith(os.path.abspath(BASE_DIR)):
        abort(403)

    if os.path.isfile(requested):
        if not requested.endswith(ALLOWED_EXT):
            return "No no no!", 403
        return send_file(requested)

    if os.path.isdir(requested):
        return idx.render_autoindex(path, endpoint="browse")

    abort(404)
start_scanner()

if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
