import sys, os, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
from data_store import DataStore


def _tmp_path():
    """返回一个不存在的 JSON 路径，让 DataStore 自行初始化为空数组。"""
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        path = f.name
    os.unlink(path)
    return path


def test_append_and_read():
    path = _tmp_path()
    store = DataStore(path)
    store.append({
        "temperature": 25.3,
        "light": 180,
        "timestamp": "2026-05-31T20:00:00",
    })
    records = store.read_latest(1)
    assert len(records) == 1
    assert records[0]["temperature"] == 25.3
    assert records[0]["light"] == 180


def test_read_latest_limit():
    path = _tmp_path()
    store = DataStore(path)
    for i in range(5):
        store.append({
            "temperature": float(i),
            "light": 100,
            "timestamp": "2026-05-31T20:00:00",
        })
    records = store.read_latest(3)
    assert len(records) == 3
    assert records[-1]["temperature"] == 4.0
    assert records[0]["temperature"] == 2.0


def test_read_latest_more_than_exists():
    """请求条数超过已有记录时，返回全部。"""
    path = _tmp_path()
    store = DataStore(path)
    store.append({"temperature": 20.0, "light": 50, "timestamp": "t1"})
    records = store.read_latest(10)
    assert len(records) == 1


def test_empty_store_returns_empty_list():
    path = _tmp_path()
    store = DataStore(path)
    assert store.read_latest(5) == []


def test_persistence_across_instances():
    """同一文件路径上新建 DataStore，应能读出此前写入的数据。"""
    path = _tmp_path()
    s1 = DataStore(path)
    s1.append({"temperature": 30.0, "light": 200, "timestamp": "t1"})
    s2 = DataStore(path)
    records = s2.read_latest(1)
    assert len(records) == 1
    assert records[0]["temperature"] == 30.0


def test_append_and_read_latest_basic():
    with tempfile.TemporaryDirectory() as d:
        store = DataStore(os.path.join(d, "data.json"))
        for i in range(3):
            store.append({"i": i})
        assert store.read_latest(2) == [{"i": 1}, {"i": 2}]


def test_max_records_caps_storage():
    with tempfile.TemporaryDirectory() as d:
        store = DataStore(os.path.join(d, "data.json"), max_records=5)
        for i in range(12):
            store.append({"i": i})
        records = store.read_latest(100)
        assert len(records) == 5
        assert records[0] == {"i": 7}
        assert records[-1] == {"i": 11}


def test_max_records_none_keeps_all():
    with tempfile.TemporaryDirectory() as d:
        store = DataStore(os.path.join(d, "data.json"))
        for i in range(50):
            store.append({"i": i})
        assert len(store.read_latest(1000)) == 50
