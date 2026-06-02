import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
from unittest.mock import patch, MagicMock
from serial_reader import parse_line

def test_parse_valid_line():
    result = parse_line("T:25.3,L:512")
    assert result == {"temperature": 25.3, "light": 512}

def test_parse_invalid_line():
    result = parse_line("garbage data")
    assert result is None

def test_parse_line_with_crlf():
    """硬件实际输出带 \r\n，strip 后应能正常解析"""
    result = parse_line("T:25.3,L:140\r\n")
    assert result == {"temperature": 25.3, "light": 140}

def test_parse_empty_string():
    result = parse_line("")
    assert result is None

def test_parse_light_boundary_zero():
    result = parse_line("T:20.0,L:0")
    assert result == {"temperature": 20.0, "light": 0}

def test_parse_light_boundary_max():
    result = parse_line("T:20.0,L:255")
    assert result == {"temperature": 20.0, "light": 255}
