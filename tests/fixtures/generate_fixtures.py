"""生成仓库环境模拟数据 fixture，供回放/集成测试使用。

使用：
    cd tests/fixtures
    python generate_fixtures.py

输出：
    sample_24h.json        - 24 小时正常运行（每 30 秒一条，共 2880 条）
    sample_alerts.json     - 含告警事件的 1 小时片段（120 条），用于前端事件流验证
    sample_profiles.json   - 4 种典型仓库画像（药品 / 锂电 / 食品冷藏 / 普通）

固定 random seed = 42，每次运行结果一致，方便回归测试断言。
"""

import json
import os
import random
import datetime
from pathlib import Path

OUT_DIR = Path(__file__).parent
SEED = 42


def _ts(start: datetime.datetime, step_s: int, idx: int) -> str:
    return (start + datetime.timedelta(seconds=step_s * idx)).isoformat(timespec="seconds")


def gen_24h():
    """24 小时正常运行：温度 18~26°C 围绕 22°C 缓慢波动，光照随昼夜变化。"""
    rng = random.Random(SEED)
    start = datetime.datetime(2026, 6, 1, 0, 0, 0)
    records = []
    for i in range(2880):  # 24h * 60min * 2 = 2880 (每 30s 一条)
        hour = (i * 30) / 3600.0
        # 温度：白天高夜间低，叠加小幅噪声
        base_temp = 22 + 2.5 * (1 if 8 <= hour <= 20 else -0.4)
        temp = round(base_temp + rng.uniform(-1.2, 1.2), 1)
        # 光照：日出 6 点起升，正午 240，日落 19 点降回 30
        if 6 <= hour < 19:
            light = int(30 + 210 * (1 - abs(hour - 12.5) / 6.5))
        else:
            light = rng.randint(20, 45)
        light = max(0, min(255, light + rng.randint(-8, 8)))
        records.append({
            "temperature": temp,
            "light": light,
            "timestamp": _ts(start, 30, i),
            "ai_advice": None,  # 占位，回放时按需调 AI 或留空
        })
    return records


def gen_alerts():
    """含告警事件的 1 小时片段：包含一次温度飙升 + 一次光照骤变。"""
    rng = random.Random(SEED + 1)
    start = datetime.datetime(2026, 6, 1, 14, 0, 0)
    records = []
    for i in range(120):
        if 20 <= i < 40:
            # 14:10~14:20 空调故障，温度从 24 升到 34
            temp = round(24 + (i - 20) * 0.5 + rng.uniform(-0.3, 0.3), 1)
        elif 40 <= i < 50:
            temp = round(34 - (i - 40) * 0.4 + rng.uniform(-0.3, 0.3), 1)
        else:
            temp = round(23 + rng.uniform(-1, 1), 1)

        if 70 <= i < 90:
            # 14:35~14:45 卷帘门误开，强光直射
            light = rng.randint(220, 250)
        else:
            light = rng.randint(80, 160)

        records.append({
            "temperature": temp,
            "light": light,
            "timestamp": _ts(start, 30, i),
            "ai_advice": None,
        })
    return records


def gen_profiles():
    """4 种典型仓库画像，覆盖 AI 个性化建议测试。"""
    return [
        {
            "name": "中央药品库",
            "tempMin": 2,
            "tempMax": 25,
            "lightPref": "avoid",
            "notes": "GSP 合规要求，存放疫苗、抗生素及光敏药品，温度严格 2~25°C，避免阳光直射。",
        },
        {
            "name": "A 区锂电池仓",
            "tempMin": 15,
            "tempMax": 25,
            "lightPref": "avoid",
            "notes": "存放 18650 锂电池及消防危化品，禁明火，要求恒温恒湿，光照偏暗以延缓壳体老化。",
        },
        {
            "name": "生鲜冷藏区",
            "tempMin": 0,
            "tempMax": 4,
            "lightPref": "indifferent",
            "notes": "肉禽水产生鲜，必须维持 0~4°C 冷链，超出 4°C 即触发货损风险。",
        },
        {
            "name": "B2 普通仓",
            "tempMin": 10,
            "tempMax": 30,
            "lightPref": "prefer",
            "notes": "人工分拣区，需要充足光照保证作业准确率，存放包装箱与服装。",
        },
    ]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    h24 = gen_24h()
    alerts = gen_alerts()
    profiles = gen_profiles()

    (OUT_DIR / "sample_24h.json").write_text(
        json.dumps(h24, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT_DIR / "sample_alerts.json").write_text(
        json.dumps(alerts, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT_DIR / "sample_profiles.json").write_text(
        json.dumps(profiles, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"sample_24h.json     : {len(h24)} 条")
    print(f"sample_alerts.json  : {len(alerts)} 条")
    print(f"sample_profiles.json: {len(profiles)} 个画像")

    temps = [r["temperature"] for r in h24]
    lights = [r["light"] for r in h24]
    print(
        f"24h 温度范围 {min(temps)}~{max(temps)}°C 均值 {sum(temps)/len(temps):.2f}°C；"
        f"光照范围 {min(lights)}~{max(lights)} ADC"
    )


if __name__ == "__main__":
    main()
