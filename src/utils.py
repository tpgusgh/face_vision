"""
utils.py
공통 유틸리티 함수 모음
- 경로 관리
- 로그 출력
- 안전한 파일 입출력
"""

import os
import json
import logging
from datetime import datetime

# 프로젝트 루트 디렉토리 (이 파일 기준 상위)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# 주요 디렉토리 경로
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")
MODELS_DIR = os.path.join(PROJECT_ROOT, "models")
OUTPUTS_DIR = os.path.join(PROJECT_ROOT, "outputs")
CM_DIR = os.path.join(OUTPUTS_DIR, "confusion_matrix")
FI_DIR = os.path.join(OUTPUTS_DIR, "feature_importance")
LANDMARKS_DIR = os.path.join(OUTPUTS_DIR, "landmarks")
LOG_DIR = os.path.join(OUTPUTS_DIR, "logs")

# 모델 파일 경로
MODEL_PATH = os.path.join(MODELS_DIR, "xgb_model.joblib")
SCALER_PATH = os.path.join(MODELS_DIR, "scaler.joblib")
FEATURE_CSV = os.path.join(PROCESSED_DIR, "features.csv")


def ensure_dirs():
    """필요한 모든 디렉토리를 한꺼번에 생성한다."""
    for d in [
        DATA_DIR, RAW_DIR, PROCESSED_DIR,
        MODELS_DIR, OUTPUTS_DIR,
        CM_DIR, FI_DIR, LANDMARKS_DIR, LOG_DIR,
    ]:
        os.makedirs(d, exist_ok=True)


def setup_logger(name: str = "stroke_ai") -> logging.Logger:
    """파일 + 콘솔 로거를 셋업한다."""
    ensure_dirs()
    logger = logging.getLogger(name)
    if logger.handlers:  # 중복 등록 방지
        return logger

    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s",
                            datefmt="%Y-%m-%d %H:%M:%S")

    # 파일 핸들러
    log_file = os.path.join(LOG_DIR, "predict.log")
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    # 콘솔 핸들러
    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    logger.addHandler(ch)
    return logger


def timestamp() -> str:
    """파일명 안전한 타임스탬프 문자열을 반환한다."""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def save_json(path: str, data: dict) -> None:
    """JSON 파일을 저장한다."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def append_log(line: str, log_path: str = None) -> None:
    """예측 로그를 한 줄 추가한다."""
    if log_path is None:
        log_path = os.path.join(LOG_DIR, "result.log")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {line}\n")


# 의료 경고문 (모든 출력에 표시)
MEDICAL_DISCLAIMER = (
    "⚠ 이 시스템은 의료 보조용 예제이며 실제 진단을 대체하지 않습니다."
)
