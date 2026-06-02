import os
import sys
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import cloud_pusher


def _set_env(monkeypatch, base="https://api.example.com", token="secret"):
    monkeypatch.setenv("CLOUD_API_BASE", base)
    monkeypatch.setenv("PUSH_TOKEN", token)


def test_push_sends_correct_request(monkeypatch):
    _set_env(monkeypatch)
    with patch("cloud_pusher.requests.post") as mock_post:
        mock_post.return_value = MagicMock(status_code=200)
        cloud_pusher.push({"temperature": 25.3, "light": 100}, {"name": "A"})
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        assert args[0] == "https://api.example.com/api/push"
        assert kwargs["headers"]["X-Push-Token"] == "secret"
        assert kwargs["timeout"] == 5
        assert kwargs["json"]["record"]["temperature"] == 25.3
        assert kwargs["json"]["profile"]["name"] == "A"


def test_push_swallows_exceptions(monkeypatch):
    _set_env(monkeypatch)
    with patch("cloud_pusher.requests.post", side_effect=Exception("network down")):
        cloud_pusher.push({"temperature": 25}, None)


def test_push_no_op_when_unconfigured(monkeypatch):
    monkeypatch.delenv("CLOUD_API_BASE", raising=False)
    with patch("cloud_pusher.requests.post") as mock_post:
        cloud_pusher.push({"temperature": 25}, None)
        mock_post.assert_not_called()
