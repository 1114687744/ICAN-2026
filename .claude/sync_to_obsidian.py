"""
PostToolUse hook: 当备赛文档被修改时，同步到 Obsidian vault 的 ICAN 文件夹。
"""
import sys
import json
import subprocess

WATCHED = {
    "docs\\superpowers\\plans\\2026-05-06-ican-备赛实施计划.md": "ICAN/ICAN 2026 备赛实施计划.md",
    "docs\\superpowers\\specs\\2026-05-06-ican-赛道6-备赛规划-design.md": "ICAN/ICAN 2026 赛道6 备赛规划.md",
    # 正斜杠版本也匹配
    "docs/superpowers/plans/2026-05-06-ican-备赛实施计划.md": "ICAN/ICAN 2026 备赛实施计划.md",
    "docs/superpowers/specs/2026-05-06-ican-赛道6-备赛规划-design.md": "ICAN/ICAN 2026 赛道6 备赛规划.md",
}

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    file_path = (
        data.get("tool_input", {}).get("file_path", "")
        or data.get("tool_response", {}).get("filePath", "")
    )

    # 只匹配路径末尾部分
    obsidian_path = None
    for suffix, obs_path in WATCHED.items():
        if file_path.replace("\\", "/").endswith(suffix.replace("\\", "/")):
            obsidian_path = obs_path
            break

    if not obsidian_path:
        sys.exit(0)

    # 读取源文件内容
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        print(json.dumps({"systemMessage": f"Obsidian 同步失败：无法读取 {file_path}: {e}"}))
        sys.exit(0)

    # 转义 obsidian CLI 的 content 参数（\n -> \\n，\t -> \\t）
    escaped = content.replace("\\", "\\\\").replace("\n", "\\n").replace("\t", "\\t").replace('"', '\\"')

    cmd = f'obsidian create path="{obsidian_path}" content="{escaped}" silent overwrite'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)

    if result.returncode == 0:
        print(json.dumps({"systemMessage": f"已同步到 Obsidian: {obsidian_path}"}))
    else:
        print(json.dumps({"systemMessage": f"Obsidian 同步失败: {result.stderr}"}))

if __name__ == "__main__":
    main()
