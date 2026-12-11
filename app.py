import os
from flask import Flask, request
from flask_autoindex import AutoIndex
from config import SECRET_KEY

app = Flask(__name__)
app.secret_key = SECRET_KEY

BASE_DIR = "."

idx = AutoIndex(app, browse_root=BASE_DIR, add_url_rules=False)

@app.route("/")
def home():
    return "hello world"

@app.route("/files/")
@app.route("/files/<path:path>")
def browse(path="."):
    request = os.path.abspath(os.path.join(BASE_DIR, path))

    return idx.render_autoindex(path, endpoint="browse")

if __name__ == "__main__":
    app.run(debug=True)
