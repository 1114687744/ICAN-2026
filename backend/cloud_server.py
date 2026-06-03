"""云端 Flask 入口：接收本机推送，提供只读 API 给前端。

部署：Render Web Service，启动命令 `gunicorn cloud_server:app --bind 0.0.0.0:$PORT`
环境变量：
- PUSH_TOKEN：本机推送鉴权令牌（必需）
- CLOUD_DATA_PATH：data.json 路径（默认 ./data.json，Render 容器临时盘即可）
- CLOUD_MAX_RECORDS：环形容量上限（默认 500）
"""

import logging
import os
import threading

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from data_store import DataStore

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("cloud_server")

app = Flask(__name__)
app.json.ensure_ascii = False
CORS(app)

PUSH_TOKEN = os.environ.get("PUSH_TOKEN", "")
DATA_PATH = os.environ.get("CLOUD_DATA_PATH", os.path.join(os.path.dirname(__file__), "data.json"))
MAX_RECORDS = int(os.environ.get("CLOUD_MAX_RECORDS", "500"))

# 前端静态文件目录（与 backend/ 同级的 frontend/），单域名托管看板页面
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")

store = DataStore(DATA_PATH, max_records=MAX_RECORDS)

_profile_lock = threading.Lock()
_latest_profile: dict = {}


@app.route("/api/push", methods=["POST"])
def push():
    if not PUSH_TOKEN or request.headers.get("X-Push-Token", "") != PUSH_TOKEN:
        return jsonify({"error": "unauthorized"}), 401
    payload = request.get_json(silent=True) or {}
    record = payload.get("record")
    if not isinstance(record, dict):
        return jsonify({"error": "missing record"}), 400
    store.append(record)
    profile = payload.get("profile")
    if isinstance(profile, dict):
        with _profile_lock:
            _latest_profile.clear()
            _latest_profile.update(profile)
    return jsonify({"ok": True})


@app.route("/api/latest")
def latest():
    try:
        n = int(request.args.get("n", "20"))
    except ValueError:
        return jsonify({"error": "invalid n"}), 400
    return jsonify(store.read_latest(n))


@app.route("/api/current")
def current():
    records = store.read_latest(1)
    return jsonify(records[0] if records else {})


@app.route("/api/profile")
def profile():
    with _profile_lock:
        return jsonify(dict(_latest_profile))


@app.route("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/")
def index():
    """看板首页。"""
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:filename>")
def static_files(filename):
    """前端静态资源（app.js / style.css / config.js）。"""
    return send_from_directory(FRONTEND_DIR, filename)
