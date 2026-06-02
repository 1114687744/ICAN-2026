import serial
import re

def parse_line(line: str):
    """解析串口输出行，格式：T:25.3,L:512（温度°C + 光照ADC值0-255）"""
    match = re.match(r"T:([\d.]+),L:(\d+)", line.strip())
    if not match:
        return None
    return {
        "temperature": float(match.group(1)),
        "light": int(match.group(2))
    }

def read_serial(port: str, baudrate: int = 9600):
    """持续读取串口数据，yield 解析后的字典"""
    with serial.Serial(port, baudrate, timeout=1) as ser:
        while True:
            raw = ser.readline().decode("utf-8", errors="ignore")
            data = parse_line(raw)
            if data:
                yield data
