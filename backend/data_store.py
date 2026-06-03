"""数据持久化：JSON 文件 与 PostgreSQL 两种实现。

通过 ``create_store()`` 工厂函数选择：
  - 设置环境变量 ``DATABASE_URL``（如 ``postgresql://user:pwd@host:5432/db``）→ PostgreSQL
  - 未设置或连接失败 → 退化到 JSON 文件，保证演示场景下不会因数据库不可用而中断

两种实现对外暴露相同接口：
    append(record: dict) -> None
    read_latest(n: int) -> list[dict]
    close() -> None
"""

import json
import logging
import os
from urllib.parse import urlsplit, urlunsplit

log = logging.getLogger(__name__)


class DataStore:
    """JSON 文件型数据持久化。

    存储格式：JSON 数组，每条记录是一个字典（含 temperature / light / timestamp / ai_advice 等字段）。
    所有读写都重新加载整个文件，量级（演示场景）足够。
    """

    def __init__(self, path: str = "data.json", max_records: int | None = None):
        self.path = path
        self.max_records = max_records  # 上限在 append 时强制生效；构造时不主动收缩已有文件
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as f:
                json.dump([], f)

    def append(self, record: dict) -> None:
        records = self._load()
        records.append(record)
        if self.max_records is not None and len(records) > self.max_records:
            records = records[-self.max_records:]
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False)

    def read_latest(self, n: int) -> list:
        if n <= 0:
            return []
        return self._load()[-n:]

    def close(self) -> None:
        pass

    def _load(self) -> list:
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)


class PostgresDataStore:
    """PostgreSQL 持久化。

    表结构（启动时若不存在会自动创建）：
        sensor_records(id BIGSERIAL PRIMARY KEY, record JSONB NOT NULL)
    一列 JSONB 存整条记录，与 JSON 文件版本字段完全一致，未来加字段无需改 schema。
    """

    _DDL = (
        "CREATE TABLE IF NOT EXISTS sensor_records ("
        " id BIGSERIAL PRIMARY KEY,"
        " record JSONB NOT NULL"
        ")"
    )
    # 主键 B-tree 已支持反向扫描，read_latest 的 ORDER BY id DESC 直接走 PK，无需独立 DESC 索引。

    # 表满了再裁剪：每 N 次 append 才执行一次 DELETE，避免每条都跑 OFFSET 扫描。
    _PRUNE_EVERY = 100

    def __init__(self, dsn: str, max_records: int | None = None):
        # 延迟导入：JSON 模式下不要求装 psycopg
        from psycopg_pool import ConnectionPool
        from psycopg.types.json import Jsonb

        self._Jsonb = Jsonb
        self.max_records = max_records
        self._append_count = 0
        # open=False + 短 timeout：PG 不可达时 2 秒内抛错，create_store 立即降级到 JSON
        self.pool = ConnectionPool(dsn, min_size=1, max_size=4, open=False)
        self.pool.open(wait=True, timeout=2.0)
        with self.pool.connection() as conn:
            conn.execute(self._DDL)

    def append(self, record: dict) -> None:
        with self.pool.connection() as conn:
            conn.execute(
                "INSERT INTO sensor_records (record) VALUES (%s)",
                [self._Jsonb(record)],
            )
            self._append_count += 1
            if (
                self.max_records is not None
                and self._append_count % self._PRUNE_EVERY == 0
            ):
                conn.execute(
                    "DELETE FROM sensor_records WHERE id <= ("
                    " SELECT id FROM sensor_records ORDER BY id DESC"
                    " OFFSET %s LIMIT 1"
                    ")",
                    [self.max_records],
                )

    def read_latest(self, n: int) -> list:
        if n <= 0:
            return []
        with self.pool.connection() as conn:
            cur = conn.execute(
                "SELECT record FROM sensor_records ORDER BY id DESC LIMIT %s",
                [n],
            )
            rows = cur.fetchall()
        # DESC 取出，反转回时间升序，与 JSON 实现保持一致
        return [r[0] for r in reversed(rows)]

    def close(self) -> None:
        self.pool.close()


def create_store(json_path: str, max_records: int | None = None):
    """根据 ``DATABASE_URL`` 选择 PG 或 JSON 后端。PG 不可用时自动降级。"""
    dsn = os.environ.get("DATABASE_URL", "").strip()
    if dsn:
        try:
            store = PostgresDataStore(dsn, max_records=max_records)
            log.info("数据存储：PostgreSQL (%s)", _redact(dsn))
            return store
        except Exception as e:
            log.warning("PostgreSQL 连接失败，降级到 JSON 文件：%s", e)
    log.info("数据存储：JSON 文件 (%s)", json_path)
    return DataStore(json_path, max_records=max_records)


def _redact(dsn: str) -> str:
    """将 DSN 中的密码替换为 ***，用于日志输出。"""
    parts = urlsplit(dsn)
    if not parts.password:
        return dsn
    user = parts.username or ""
    host = parts.hostname or ""
    port = f":{parts.port}" if parts.port else ""
    netloc = f"{user}:***@{host}{port}" if user else f"***@{host}{port}"
    return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))

