#!/bin/bash
# LocalTranscribe 启动脚本 — 供 Automator 调用

# 获取脚本所在目录（即项目根目录）
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 使用项目目录的 Python 环境运行
exec python3 main.py
