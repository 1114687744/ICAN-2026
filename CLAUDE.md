# ICAN 竞赛项目

## 项目愿景

2026年 iCAN 大学生创新创业大赛 AI-OPC 超级个体挑战赛，**赛道6 AI+企业管理**。
产品：**AI 仓库/工厂环境智能管理系统**（软硬结合）。
目标：2026-08-31 前完成全部参赛材料提交。

***

## 架构总览

```
蓝桥杯单片机 IAP15F2K61S2（C语言）
    DS18B20 温度传感器 + PCF8591+光敏电阻（光照ADC）
         ↓ 串口 USB转TTL
    Python 后端
    - serial_reader.py   串口数据读取与解析
    - ai_analyzer.py     调用 Claude API 生成管理建议
    - data_store.py      JSON 文件持久化
    - server.py          Flask HTTP 服务（/api/latest, /api/current）
         ↓ HTTP
    网页看板（HTML + JS + Chart.js）
    - 实时温度/光照数值卡片
    - AI 管理建议文字
    - 历史趋势折线图（每3秒刷新）
```

```mermaid
graph TD
    A["(根) ICAN 竞赛项目"] --> B["hardware/"]
    A --> C["backend/"]
    A --> D["frontend/"]
    A --> E["business/"]
    A --> F["tests/"]
    A --> G["docs/"]
    A --> H["比赛简介/"]

    click B "./hardware/CLAUDE.md" "查看 hardware 模块文档"
    click C "./backend/CLAUDE.md" "查看 backend 模块文档"
    click D "./frontend/CLAUDE.md" "查看 frontend 模块文档"
    click E "./business/CLAUDE.md" "查看 business 模块文档"
    click F "./tests/CLAUDE.md" "查看 tests 模块文档"
    click H "./比赛简介/CLAUDE.md" "查看 比赛简介 模块文档"
```

***

## 文件结构

```
D:\31639\Competition\ICAN\
├── hardware/                       # [待开发] 单片机程序
│   └── main.c
├── backend/                        # [待开发] Python 后端
│   ├── requirements.txt
│   ├── serial_reader.py
│   ├── ai_analyzer.py
│   ├── data_store.py
│   └── server.py
├── frontend/                       # [待开发] 网页看板
│   ├── index.html
│   ├── style.css
│   └── app.js
├── business/                       # [待开发] 商业材料
│   ├── plan_outline.md
│   └── script.md
├── tests/                          # [待开发] 单元测试
│   ├── test_serial_reader.py
│   ├── test_ai_analyzer.py
│   └── test_data_store.py
├── docs/                           # [已有] 规划与设计文档
│   └── superpowers/
│       ├── specs/2026-05-06-ican-赛道6-备赛规划-design.md
│       └── plans/2026-05-06-ican-备赛实施计划.md
└── 比赛简介/                        # [已有] 竞赛背景资料
    └── 组委会发08-...通知.pdf
```

***

## 模块索引

| 模块路径         | 语言/类型      | 职责描述                    | 状态  |
| ------------ | ---------- | ----------------------- | --- |
| `hardware/`  | C          | 单片机串口输出温度+光照数据          | 待开发 |
| `backend/`   | Python     | 串口读取、AI分析、数据持久化、HTTP服务   | 待开发 |
| `frontend/`  | HTML/JS    | 实时看板，展示数据与AI建议           | 待开发 |
| `business/`  | Markdown   | 商业计划书大纲、演示视频脚本          | 待开发 |
| `tests/`     | Python     | pytest 单元测试             | 待开发 |
| `docs/`      | Markdown   | 备赛规划设计文档、实施计划           | 已有  |
| `比赛简介/`      | 资料/PDF     | 竞赛背景介绍、规则说明             | 已有  |

***

## 运行与开发

```bash
# 安装 Python 依赖
pip install pyserial anthropic flask flask-cors python-dotenv

# 启动后端（需先连接单片机，设置 SERIAL_PORT 环境变量）
cd backend
SERIAL_PORT=COM3 python server.py

# 前端：直接用浏览器打开
frontend/index.html

# 运行测试
python -m pytest tests/ -v
```

串口数据格式：`T:25.3,L:180\r\n`（温度°C + 光照ADC值0-255）

***

## 测试策略

- 框架：pytest
- 串口读取和 AI 分析模块用 `unittest.mock` 隔离外部依赖
- 数据持久化用 `tempfile` 隔离文件系统
- 不 mock 数据库（无数据库，用 JSON 文件）

***

## 编码规范

- Python：无特定 linter，遵循 PEP8，函数加单行 docstring 说明格式约定
- C：蓝桥杯竞赛板风格，直接复用历年例程驱动
- 提交信息：Conventional Commits（`feat:` / `fix:` / `docs:` / `chore:`）

***

## 关键时间节点

| 时间         | 里程碑                          |
| ---------- | ---------------------------- |
| 2026-05-31 | 确认指导老师；Task 1-2 完成（串口数据能被 Python 读取） |
| 2026-06-30 | Task 3-5 完成（端到端数据流跑通，AI 建议能生成）；商业计划书初稿 |
| 2026-07-31 | Task 6-7 完成（看板可演示，全部测试通过）；视频录制完成；商业计划书完稿 |
| 2026-08-31 | 报名截止，所有材料上传 g-ican.com       |
| 2026-09月   | 初赛（线上评审）                     |
| 2026-10月   | 复赛                           |
| 2026-11月   | 全国总决赛                        |

***

## AI 使用指引

- 本仓库使用 `.claude/index.json` 追踪扫描状态与模块覆盖率。
- 实施计划见 `docs/superpowers/plans/2026-05-06-ican-备赛实施计划.md`，按 Task 顺序推进。
- AI 可协助生成/修改代码；`business/` 和 `docs/` 下的文档也可由 AI 辅助撰写。

***

## 变更记录 (Changelog)

| 时间                  | 操作  | 说明                                          |
| ------------------- | --- | ------------------------------------------- |
| 2026-05-06 22:05:24 | 初始化 | 首次运行 AI 上下文初始化，项目处于空仓状态，仅含比赛简介资料目录          |
| 2026-05-07          | 更新  | 方案确定：AI仓库环境管理系统；补充架构、文件结构、时间节点、运行命令等完整项目信息 |
| 2026-05-07 20:21:41 | 增量扫描 | 验证实际文件结构：docs/ 和 比赛简介/ 已存在，源代码模块均待开发；新增 Mermaid 结构图；新增 docs/ 模块到索引 |

<br />

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:

- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:

- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:

- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:

- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:

```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

***

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.
