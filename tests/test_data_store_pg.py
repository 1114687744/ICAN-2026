"""PostgresDataStore 集成测试。

需要本地有 PG 实例可用，DSN 通过环境变量 ``TEST_DATABASE_URL`` 传入；
不可达时整个文件 skip，CI/无 PG 环境不会因此失败。

每个测试用独立 schema 隔离，避免相互污染。
"""

import os
import uuid

import pytest

psycopg = pytest.importorskip("psycopg")

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from data_store import PostgresDataStore, create_store, DataStore


DSN = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/mydb",
)


def _pg_reachable() -> bool:
    try:
        with psycopg.connect(DSN, connect_timeout=2) as _:
            return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _pg_reachable(),
    reason=f"PostgreSQL 不可达: {DSN}",
)


@pytest.fixture
def isolated_dsn():
    """每个测试一个独立 schema，结束后整体 DROP，互不干扰。"""
    schema = f"test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(DSN) as conn:
        conn.execute(f'CREATE SCHEMA "{schema}"')
        conn.commit()
    sep = "&" if "?" in DSN else "?"
    yield f"{DSN}{sep}options=-csearch_path%3D{schema}"
    with psycopg.connect(DSN) as conn:
        conn.execute(f'DROP SCHEMA "{schema}" CASCADE')
        conn.commit()


def test_pg_append_and_read(isolated_dsn):
    store = PostgresDataStore(isolated_dsn)
    try:
        store.append({"temperature": 25.3, "light": 180, "timestamp": "t1"})
        records = store.read_latest(1)
        assert len(records) == 1
        assert records[0]["temperature"] == 25.3
        assert records[0]["light"] == 180
    finally:
        store.close()


def test_pg_read_latest_returns_ascending_order(isolated_dsn):
    """read_latest 返回值应按时间升序，与 JSON 实现一致。"""
    store = PostgresDataStore(isolated_dsn)
    try:
        for i in range(5):
            store.append({"i": i})
        records = store.read_latest(3)
        assert [r["i"] for r in records] == [2, 3, 4]
    finally:
        store.close()


def test_pg_read_latest_more_than_exists(isolated_dsn):
    store = PostgresDataStore(isolated_dsn)
    try:
        store.append({"i": 1})
        assert len(store.read_latest(10)) == 1
    finally:
        store.close()


def test_pg_empty_returns_empty_list(isolated_dsn):
    store = PostgresDataStore(isolated_dsn)
    try:
        assert store.read_latest(5) == []
        assert store.read_latest(0) == []
    finally:
        store.close()


def test_pg_table_auto_created(isolated_dsn):
    """构造时若表不存在应自动建表。"""
    store = PostgresDataStore(isolated_dsn)
    try:
        with psycopg.connect(isolated_dsn) as conn:
            cur = conn.execute(
                "SELECT to_regclass('sensor_records')"
            )
            assert cur.fetchone()[0] == "sensor_records"
    finally:
        store.close()


def test_pg_max_records_prunes_after_threshold(isolated_dsn):
    """max_records 限制：每 _PRUNE_EVERY 次 append 触发一次裁剪。"""
    store = PostgresDataStore(isolated_dsn, max_records=5)
    try:
        for i in range(store._PRUNE_EVERY):
            store.append({"i": i})
        records = store.read_latest(100)
        assert len(records) == 5
        assert records[-1]["i"] == store._PRUNE_EVERY - 1
    finally:
        store.close()


def test_create_store_uses_pg_when_dsn_set(isolated_dsn, monkeypatch, tmp_path):
    """DATABASE_URL 设了走 PG 分支。"""
    monkeypatch.setenv("DATABASE_URL", isolated_dsn)
    store = create_store(str(tmp_path / "data.json"))
    try:
        assert isinstance(store, PostgresDataStore)
    finally:
        store.close()


def test_create_store_falls_back_to_json_on_bad_dsn(monkeypatch, tmp_path):
    """DSN 指向不可达地址时降级到 JSON 文件，不抛异常。"""
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://postgres:wrong@127.0.0.1:1/nope",
    )
    store = create_store(str(tmp_path / "data.json"))
    try:
        assert isinstance(store, DataStore)
    finally:
        store.close()
