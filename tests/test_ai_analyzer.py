import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
from unittest.mock import patch, MagicMock
import ai_analyzer
from ai_analyzer import analyze


def _mock_response(text: str):
    """构造与 OpenAI SDK 返回结构一致的 mock 对象。"""
    msg = MagicMock()
    msg.content = text
    choice = MagicMock()
    choice.message = msg
    resp = MagicMock()
    resp.choices = [choice]
    return resp


def test_analyze_returns_string():
    with patch.object(
        ai_analyzer.client.chat.completions, "create",
        return_value=_mock_response("当前光照充足，温度正常，无需干预。"),
    ):
        result = analyze({"temperature": 25.0, "light": 180})
    assert isinstance(result, str)
    assert len(result) > 0


def test_analyze_high_temp_includes_value_in_prompt():
    """高温场景下，发送给模型的 prompt 必须含温度数值，否则模型无法判断。"""
    captured = {}

    def fake_create(**kwargs):
        captured["messages"] = kwargs["messages"]
        captured["model"] = kwargs["model"]
        return _mock_response("温度过高，立即通风。")

    with patch.object(ai_analyzer.client.chat.completions, "create", side_effect=fake_create):
        analyze({"temperature": 40.0, "light": 50})

    full_prompt = " ".join(m["content"] for m in captured["messages"])
    assert "40.0" in full_prompt
    assert "50" in full_prompt


def test_analyze_uses_deepseek_chat_model():
    """确认使用 DeepSeek 的 deepseek-chat 模型，而不是其他厂商。"""
    captured = {}

    def fake_create(**kwargs):
        captured["model"] = kwargs["model"]
        return _mock_response("ok")

    with patch.object(ai_analyzer.client.chat.completions, "create", side_effect=fake_create):
        analyze({"temperature": 25.0, "light": 180})

    assert captured["model"] == "deepseek-chat"


def test_analyze_low_light_prompt():
    """光照偏暗时 prompt 应反映出来。"""
    captured = {}

    def fake_create(**kwargs):
        captured["messages"] = kwargs["messages"]
        return _mock_response("光照偏暗，建议补光。")

    with patch.object(ai_analyzer.client.chat.completions, "create", side_effect=fake_create):
        analyze({"temperature": 22.0, "light": 80})

    full_prompt = " ".join(m["content"] for m in captured["messages"])
    assert "偏暗" in full_prompt
