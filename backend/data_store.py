"""JSON 文件型数据持久化。

存储格式：JSON 数组，每条记录是一个字典（含 temperature / light / timestamp / ai_advice 等字段）。
所有读写都重新加载整个文件，量级（演示场景）足够。
"""

import json
import os


class DataStore:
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

    def _load(self) -> list:
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)
