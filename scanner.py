import os
import json
import time
import uuid
import threading
from cryptography.fernet import Fernet

BASE_DIR = "."
TO_POST = os.path.join(BASE_DIR, "to_post")
ENCRYPTED = os.path.join(BASE_DIR, "encrypted")
POSTS = os.path.join(BASE_DIR, "posts")
KEY_PATH = os.path.join(BASE_DIR, "keys", "master.key")

DEFAULT_DELAY = 48 * 3600  # used only if no delay is specified


def _ensure_dirs():
    for d in (TO_POST, ENCRYPTED, POSTS, os.path.dirname(KEY_PATH)):
        os.makedirs(d, exist_ok=True)


def _get_key():
    if not os.path.exists(KEY_PATH):
        key = Fernet.generate_key()
        with open(KEY_PATH, "wb") as f:
            f.write(key)
    with open(KEY_PATH, "rb") as f:
        return f.read()


def _next_tick():
    now = time.time()
    return (int(now // 30) + 1) * 30



def _encrypt_new_posts(fernet):
    for fname in os.listdir(TO_POST):
        if fname.endswith(".delay"):
            continue   # never process sidecar files as their own post

        src_path = os.path.join(TO_POST, fname)
        if not os.path.isfile(src_path):
            continue

        delay_path = src_path + ".delay"
        if os.path.exists(delay_path):
            with open(delay_path, "r") as f:
                try:
                    delay = float(f.read().strip())
                except ValueError:
                    delay = DEFAULT_DELAY
            os.remove(delay_path)
        else:
            delay = DEFAULT_DELAY

        title = os.path.splitext(fname)[0].replace("-", " ")

        with open(src_path, "rb") as f:
            data = f.read()

        token = fernet.encrypt(data)

        post_id = uuid.uuid4().hex
        enc_path = os.path.join(ENCRYPTED, f"{post_id}.enc")
        meta_path = os.path.join(ENCRYPTED, f"{post_id}.meta")

        with open(enc_path, "wb") as f:
            f.write(token)

        unlock_at = time.time() + delay
        with open(meta_path, "w") as f:
            json.dump({"unlock_at": unlock_at, "title": title}, f)

        os.remove(src_path)
        print(f"[scanner] queued {fname} -> {post_id} (title={title!r}, delay={delay}s)")


def _publish_ready_posts(fernet):
    now = time.time()
    for fname in os.listdir(ENCRYPTED):
        if not fname.endswith(".meta"):
            continue

        post_id = fname.replace(".meta", "")
        meta_path = os.path.join(ENCRYPTED, fname)
        enc_path = os.path.join(ENCRYPTED, f"{post_id}.enc")

        with open(meta_path, "r") as f:
            meta = json.load(f)

        if now < meta["unlock_at"]:
            continue

        with open(enc_path, "rb") as f:
            token = f.read()

        try:
            data = fernet.decrypt(token)
        except Exception as e:
            print(f"[scanner] failed to decrypt {post_id}: {e}")
            continue

        safe_title = meta["title"].replace(" ", "-")
        out_path = os.path.join(POSTS, f"{safe_title}.html")
        with open(out_path, "wb") as f:
            f.write(data)

        os.remove(meta_path)
        os.remove(enc_path)
        print(f"[scanner] published {post_id} as {safe_title}.html")


def _loop():
    _ensure_dirs()
    key = _get_key()
    fernet = Fernet(key)

    while True:
        next_tick = _next_tick()
        time.sleep(max(0, next_tick - time.time()))
        try:
            _encrypt_new_posts(fernet)
            _publish_ready_posts(fernet)
        except Exception as e:
            print(f"[scanner] error: {e}")


def start_scanner():
    t = threading.Thread(target=_loop, daemon=True)
    t.start()
