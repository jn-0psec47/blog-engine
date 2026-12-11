import os
from flask import Flask, render_template
from flask_autoindex import AutoIndex
from config import SECRET_KEY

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
        locked.append({
            "locked": True,
            "title": fname.replace(".html", "").replace("-", " "),
        })

    return published + locked


@app.route("/")
def home():
    return render_template("index.html", posts=get_posts(), countdown="47:12:03")


@app.route("/files/")
@app.route("/files/<path:path>")
def browse(path="."):
    return idx.render_autoindex(path, endpoint="browse")


if __name__ == "__main__":
    app.run(debug=True)
