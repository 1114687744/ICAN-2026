"""调用 DeepSeek API 生成仓库环境管理建议。

DeepSeek 的 API 与 OpenAI 兼容，复用 openai SDK，仅改 base_url 和 model。

API Key 来源：环境变量 DEEPSEEK_API_KEY（也可放在 backend/.env 中由 dotenv 加载）。
"""

import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

client = OpenAI(
    api_key=os.environ.get("DEEPSEEK_API_KEY", ""),
    base_url="https://api.deepseek.com",
)

SYSTEM_PROMPT = (
    "你是一位仓库/工厂环境智能管理顾问，会基于传感器读数给出专业、可执行、并附带量化收益估算的管理建议。"
    "回复必须遵循以下结构，使用中文，总字数控制在 140~200 字：\n"
    "1. 【环境评估】1 句话点明当前温度与光照是否在安全区间，并标注预警等级"
    "（正常 / 注意 / 预警）。\n"
    "2. 【风险研判】1~2 句话分析这种数值组合可能带来的具体风险"
    "（如货损、设备故障、人员作业疲劳、火灾隐患、电子元件受潮/过热等），"
    "结合典型仓储场景说明，不要空泛。\n"
    "3. 【处置建议】2~3 条具体操作建议，要可立即执行"
    "（如开启第几路通风、调高/调低空调几度、补光多少、巡检哪类货物、暂停哪种作业等）。"
    "其中至少 1 条要给出粗略的量化收益估算，例如"
    "'预计可降低货损率约 X%''按 1000㎡ 仓库估算每月节省电费约 ¥XXX''减少返工工时约 X 小时/天'等，"
    "数字可以是行业经验值的合理估算，但要具体到金额、百分比或时长，不能写'显著降低''大幅节省'之类无量化词。\n"
    "禁止使用 Markdown 标题或代码块。三段之间必须用换行符分隔（每段独占段落），"
    "段首保留【环境评估】【风险研判】【处置建议】三个标签，方便前端阅读。"
)

# 温度参考区间（仓库典型场景，单位 °C）
TEMP_RANGES = [
    (float("-inf"), 5, "极低"),
    (5, 18, "偏低"),
    (18, 26, "正常"),
    (26, 32, "偏高"),
    (32, float("inf"), "过高"),
]


def _light_description(light: int) -> str:
    if light < 60:
        return "极暗"
    if light < 100:
        return "偏暗"
    if light < 180:
        return "正常"
    if light < 230:
        return "偏亮"
    return "强光直射"


def _temp_description(temp: float) -> str:
    for lo, hi, label in TEMP_RANGES:
        if lo <= temp < hi:
            return label
    return "未知"


def analyze(data: dict, profile: dict | None = None) -> str:
    """根据一条传感器数据生成管理建议字符串。

    输入：
        data    - {"temperature": float, "light": int}
        profile - 可选仓库画像，包含 name / tempMin / tempMax / lightPref / notes
    输出：模型返回的建议文本（约 140~200 字，含三段式结构）。
    """
    light_desc = _light_description(data["light"])
    temp_desc = _temp_description(data["temperature"])

    profile_block = ""
    if profile:
        name = (profile.get("name") or "").strip() or "未命名仓库"
        t_min = profile.get("tempMin")
        t_max = profile.get("tempMax")
        light_pref_map = {"avoid": "怕光（应保持较暗）", "prefer": "需要充足光照", "indifferent": "对光照不敏感"}
        light_pref = light_pref_map.get(profile.get("lightPref"), "未指定")
        notes = (profile.get("notes") or "").strip()
        range_text = (
            f"{t_min}~{t_max}°C" if t_min is not None and t_max is not None else "未指定"
        )
        profile_block = (
            f"\n\n本次仓库的实际情况：仓库名称：{name}；温度安全区间：{range_text}；"
            f"光照偏好：{light_pref}；补充说明：{notes or '无'}。"
            "请严格围绕该仓库的真实存储物与温区要求来评估、研判和给出建议，"
            "不要套用通用仓储模板。"
        )

    user_prompt = (
        f"当前仓库环境读数：温度 {data['temperature']}°C（{temp_desc}），"
        f"光照 ADC 值 {data['light']}（量程 0~255，状态：{light_desc}）。"
        "请按系统提示的三段式结构给出详细管理建议，"
        "结合温度与光照的组合特征综合分析，避免笼统措辞，"
        "并在【处置建议】中至少给出 1 条带量化收益（金额、百分比或时长）的估算。"
        + profile_block
    )

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=400,
        temperature=0.6,
        stream=False,
    )
    return response.choices[0].message.content
