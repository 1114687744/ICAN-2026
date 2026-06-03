"""Flask HTTP 服务：后台线程采集串口数据 → AI 分析 → 持久化，前端通过 HTTP 拉取。

启动方式：
    # 真实硬件（替换为实际端口号）
    SERIAL_PORT=COM3 python server.py

    # 无硬件时用模拟数据（演示 / 前端联调用）
    SERIAL_PORT=MOCK python server.py
"""

import os
import time
import random
import threading
import datetime
import logging
import atexit

from flask import Flask, jsonify, request
from flask_cors import CORS

from data_store import create_store
from ai_analyzer import analyze
from serial_reader import read_serial
import cloud_pusher


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("server")

app = Flask(__name__)
app.json.ensure_ascii = False
CORS(app)

DATA_PATH = os.path.join(os.path.dirname(__file__), "data.json")
# 设置 DATABASE_URL 走 PG，否则用 JSON 文件；max_records 防止演示期间无限增长
store = create_store(DATA_PATH, max_records=2000)

# 优雅关闭：PG 连接池有后台线程，进程退出时显式关一下避免 Python 3.14 的噪音报错
atexit.register(store.close)

# 仓库画像：由前端 POST /api/profile 设置，AI 分析时注入 prompt
profile_lock = threading.Lock()
warehouse_profile: dict | None = None


def _mock_serial_stream():
    """无硬件时的模拟数据生成器，约每 2 秒一条。"""
    log.info("数据源：模拟模式（SERIAL_PORT=MOCK）")
    while True:
        yield {
            "temperature": round(random.uniform(20, 35), 1),
            "light": random.randint(20, 240),
        }
        time.sleep(2)


def collect_data():
    """后台线程：采集 → AI 分析 → 持久化 → 推送云端。

    AI 调用失败、推送失败均不让线程挂掉，保证服务长期可用。
    """
    port = os.environ.get("SERIAL_PORT", "MOCK")
    if port.upper() == "MOCK":
        stream = _mock_serial_stream()
    else:
        log.info("数据源：串口 %s", port)
        stream = read_serial(port)

    for data in stream:
        try:
            data["timestamp"] = datetime.datetime.now().isoformat(timespec="seconds")
            with profile_lock:
                profile_snapshot = dict(warehouse_profile) if warehouse_profile else None
            try:
                data["ai_advice"] = analyze(data, profile_snapshot)
            except Exception as e:
                log.warning("AI 分析失败：%s", e)
                data["ai_advice"] = f"AI 分析暂不可用：{e}"
            store.append(data)
            cloud_pusher.push(data, profile_snapshot)
            log.info("采集 T=%.1f L=%d", data["temperature"], data["light"])
        except Exception as e:
            log.error("采集循环错误：%s", e)


@app.route("/api/latest")
def latest():
    """最近 20 条历史记录。"""
    return jsonify(store.read_latest(20))


@app.route("/api/current")
def current():
    """最新一条记录，仓库为空时返回 {}。"""
    records = store.read_latest(1)
    return jsonify(records[0] if records else {})


@app.route("/api/health")
def health():
    """健康检查端点，方便 curl 验证服务是否启动。"""
    return jsonify({"status": "ok"})


@app.route("/api/profile", methods=["GET", "POST"])
def profile():
    """仓库画像配置：POST 保存（前端弹窗提交），GET 读取当前画像。

    字段：name, tempMin, tempMax, lightPref(avoid|prefer|indifferent), notes
    """
    global warehouse_profile
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        cleaned = {
            "name": str(payload.get("name", "")).strip()[:40],
            "tempMin": _to_float(payload.get("tempMin")),
            "tempMax": _to_float(payload.get("tempMax")),
            "lightPref": payload.get("lightPref") if payload.get("lightPref") in ("avoid", "prefer", "indifferent") else None,
            "notes": str(payload.get("notes", "")).strip()[:300],
        }
        with profile_lock:
            warehouse_profile = cleaned
        log.info("更新仓库画像：%s", cleaned.get("name") or "(未命名)")
        return jsonify({"ok": True, "profile": cleaned})

    with profile_lock:
        return jsonify(warehouse_profile or {})


def _to_float(v):
    try:
        return float(v) if v is not None and v != "" else None
    except (TypeError, ValueError):
        return None


if __name__ == "__main__":
    t = threading.Thread(target=collect_data, daemon=True)
    t.start()
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
