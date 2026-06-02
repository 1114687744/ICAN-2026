[根目录](../CLAUDE.md) > **frontend**

# frontend 模块

## 模块职责

网页看板，纯静态 HTML/JS，直接用浏览器打开 `index.html` 即可运行。每 3 秒向后端 `/api/current` 和 `/api/latest` 拉取数据，展示实时温度/光照数值卡片、AI 管理建议文字、历史趋势折线图。

## 入口与启动

直接用浏览器打开 `frontend/index.html`。需要后端服务已在 `http://localhost:5000` 运行。

## 对外接口

消费后端接口：

- `GET http://localhost:5000/api/current` — 当前数值与 AI 建议
- `GET http://localhost:5000/api/latest` — 历史数据（最近 20 条，用于折线图）

## 关键依赖与配置

- Chart.js（CDN 引入）：`https://cdn.jsdelivr.net/npm/chart.js`
- 无构建工具，无 npm，无打包步骤

## 数据模型

无本地状态持久化，数据全部来自后端 API。

## 页面结构

| 元素 | 说明 |
| --- | --- |
| 温度卡片 `#temp` | 显示当前温度，单位 °C |
| 光照卡片 `#light` | 显示当前光照 ADC 值（0-255） |
| AI 建议 `#advice` | 显示最新 AI 管理建议文字 |
| 折线图 `#chart` | 温度和光照历史趋势，每 3 秒更新 |

## 测试与质量

无自动化测试。验收方式：后端运行时，浏览器打开看板，确认数值实时跳动、AI 建议更新、折线图有历史趋势。

## 相关文件清单

- `frontend/index.html`（待创建，Task 6）
- `frontend/style.css`（待创建，Task 6）
- `frontend/app.js`（待创建，Task 6）

## 变更记录 (Changelog)

| 时间                  | 操作  | 说明                       |
| ------------------- | --- | ------------------------ |
| 2026-05-07 20:21:41 | 新建  | 增量扫描时创建，模块尚未开发，记录页面结构与接口消费说明 |
