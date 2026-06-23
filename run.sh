#!/bin/bash
# 실행 런처 (PyQt6 버전)
# 사용법:  ./run.sh

set -e
cd "$(dirname "$0")"

# venv 활성화
source .venv/bin/activate

# anaconda 가 주입할 수 있는 Qt 환경변수 제거
unset QT_PLUGIN_PATH
unset QT_QPA_PLATFORM_PLUGIN_PATH
unset QTDIR

# GUI 실행
python src/gui.py
