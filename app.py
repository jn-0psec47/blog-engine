from flask import Flask
from config import SECRET_KEY

app = Flask(__name__)
app.secret_key = SECRET_KEY

@app.route("/")
def home():
    return "hello world"

if __name__ == "__main__":
    app.run(debug=True)
