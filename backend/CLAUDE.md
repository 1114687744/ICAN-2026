[根目录](../CLAUDE.md) > **backend**

# backend 模块

## 模块职责

Python 后端，负责四件事：读取单片机串口数据、调用 Claude API 分析数据生成管理建议、将数据持久化到 JSON 文件、通过 Flask HTTP 服务暴露数据给前端看板。

## 入口与启动

```bash
cd backend
SERIAL_PORT=COM3 python server.py
```

服务启动后监听 `http://0.0.0.0:5000`。需要先连接单片机并确认端口号。

## 对外接口

| 路由 | 方法 | 说明 | 返回示例 |
| --- | --- | --- | --- |
| `/api/latest` | GET | 最近 20 条历史记录 | `[{"temperature":25.3,"light":180,"timestamp":"...","ai_advice":"..."}]` |
| `/api/current` | GET | 最新一条记录 | `{"temperature":25.3,"light":180,"timestamp":"...","ai_advice":"..."}` |

## 关键依赖与配置

`requirements.txt`（待创建）：

```
pyserial==3.5
anthropic==0.25.0
flask==3.0.3
flask-cors==4.0.0
python-dotenv==1.0.1
```

环境变量（`backend/.env`，不提交 git）：

```
ANTHROPIC_API_KEY=sk-ant-xxxxxxxx
```

## 数据模型

`data.json`（运行时自动创建）：

```json
[
  {
    "temperature": 25.3,
    "light": 180,
    "timestamp": "2026-05-07T10:00:00",
    "ai_advice": "当前环境正常，无需干预。"
  }
]
```

## 模块说明

| 文件 | 职责 |
| --- | --- |
| `serial_reader.py` | `parse_line(line)` 解析串口行；`read_serial(port)` 持续 yield 数据字典 |
| `ai_analyzer.py` | `analyze(data)` 接收传感器字典，返回 AI 建议字符串 |
| `data_store.py` | `DataStore` 类，`append(record)` / `read_latest(n)` |
| `server.py` | Flask 应用，后台线程采集数据，暴露 `/api/latest` 和 `/api/current` |

## 测试与质量

- 测试文件在 `tests/` 目录（见 tests 模块文档）
- `serial_reader` 和 `ai_analyzer` 用 `unittest.mock` 隔离外部依赖
- `data_store` 用 `tempfile` 隔离文件系统

## 常见问题 (FAQ)

**Q：没有单片机时如何测试后端？**
A：用串口助手手动发送 `T:25.3,L:180\r\n`，或直接修改 `server.py` 注释掉串口线程，手动调用 `store.append()` 插入测试数据。

**Q：API Key 怎么配置？**
A：在 `backend/` 目录创建 `.env` 文件，写入 `ANTHROPIC_API_KEY=你的key`，此文件已在 `.gitignore` 中排除。

## 相关文件清单

- `backend/requirements.txt`（待创建，Task 1）
- `backend/serial_reader.py`（待创建，Task 1）
- `backend/data_store.py`（待创建，Task 3）
- `backend/ai_analyzer.py`（待创建，Task 4）
- `backend/server.py`（待创建，Task 5）
- `backend/.env`（运行时创建，不提交 git）

## 变更记录 (Changelog)

| 时间                  | 操作  | 说明                       |
| ------------------- | --- | ------------------------ |
| 2026-05-07 20:21:41 | 新建  | 增量扫描时创建，模块尚未开发，记录接口规范与数据模型 |
