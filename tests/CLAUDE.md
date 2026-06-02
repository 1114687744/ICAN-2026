[根目录](../CLAUDE.md) > **tests**

# tests 模块

## 模块职责

pytest 单元测试，覆盖 backend 的三个核心模块。用 mock 隔离外部依赖（串口、Claude API），用 tempfile 隔离文件系统。

## 入口与启动

```bash
# 在项目根目录运行
python -m pytest tests/ -v
```

## 测试文件说明

| 文件 | 测试目标 | 隔离方式 |
| --- | --- | --- |
| `test_serial_reader.py` | `parse_line()` 正常/异常输入 | 无需 mock（纯函数） |
| `test_ai_analyzer.py` | `analyze()` 返回字符串；高温时 prompt 含温度值 | `unittest.mock.patch` 替换 Claude API 调用 |
| `test_data_store.py` | `append()` + `read_latest()` 正确性；`read_latest(n)` 限制条数 | `tempfile.NamedTemporaryFile` 隔离文件 |

## 测试策略

- 框架：pytest
- 不测试 `server.py`（Flask 集成测试复杂度高，当前阶段跳过）
- 不测试 `hardware/main.c`（嵌入式，无自动化测试）
- 每个 Task 先写失败测试，再实现代码，再确认通过（TDD 流程）

## 相关文件清单

- `tests/test_serial_reader.py`（待创建，Task 1）
- `tests/test_ai_analyzer.py`（待创建，Task 4）
- `tests/test_data_store.py`（待创建，Task 3）

## 变更记录 (Changelog)

| 时间                  | 操作  | 说明                       |
| ------------------- | --- | ------------------------ |
| 2026-05-07 20:21:41 | 新建  | 增量扫描时创建，模块尚未开发，记录测试策略与文件说明 |
