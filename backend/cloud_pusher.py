"""把本机采集的一条记录推送到云端 cloud_server。

设计原则：
- 失败静默，绝不让本机采集线程因为云端不可达而中断
- 不重试、不缓存离线数据（YAGNI，比赛演示场景用不上）
- 没设置 CLOUD_API_BASE 时直接 no-op（本地开发模式）
"""

import logging
import os
import requests

log = logging.getLogger("cloud_pusher")


def push(record: dict, profile: dict | None) -> None:
    base = os.environ.get("CLOUD_API_BASE")
    if not base:
        return
    token = os.environ.get("PUSH_TOKEN", "")
    url = base.rstrip("/") + "/api/push"
    try:
        requests.post(
            url,
            json={"record": record, "profile": profile},
            headers={"X-Push-Token": token},
            timeout=5,
        )
    except Exception as e:
        log.warning("推送云端失败: %s", e)
