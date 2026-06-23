"""
feature_engineering.py
좌우 비대칭에 기반한 feature를 계산한다.

수학적 핵심:
- 두 점 사이 유클리드 거리:
    d(p, q) = sqrt((p.x - q.x)^2 + (p.y - q.y)^2)
- 비대칭 점수:
    asym(a, b) = |a - b| / (|a| + |b| + eps)
"""

import numpy as np
import pandas as pd

from extract_landmarks import KEY_LANDMARKS


# 0으로 나누는 것 방지
EPS = 1e-6


def euclidean(p: np.ndarray, q: np.ndarray) -> float:
    """두 2D 점 사이의 유클리드 거리."""
    return float(np.sqrt(np.sum((p - q) ** 2)))


def asymmetry_score(a: float, b: float) -> float:
    """0(완전 대칭) ~ 1(완전 비대칭) 사이로 정규화된 비대칭 점수."""
    return abs(a - b) / (abs(a) + abs(b) + EPS)


def compute_features(coords: np.ndarray) -> dict:
    """
    랜드마크 좌표(np.ndarray[N,2])에서
    얼굴 비대칭 관련 feature를 계산하여 dict로 반환.
    """
    if coords is None or len(coords) < 468:
        raise ValueError("랜드마크 좌표가 부족합니다.")

    K = KEY_LANDMARKS
    p = lambda name: coords[K[name]]

    # ---- 정규화용 기준 길이 (얼굴 크기) ----
    # 광대뼈 좌-우 가로 길이
    face_width = euclidean(p("cheek_left"), p("cheek_right")) + EPS
    # 미간 ~ 턱 끝 세로 길이
    face_height = euclidean(p("nose_top"), p("chin")) + EPS

    # ---- 1) 입꼬리 높이 차이 ----
    # y 좌표 차이를 face_height 로 정규화
    mouth_h_diff = abs(p("mouth_left")[1] - p("mouth_right")[1]) / face_height

    # ---- 2) 눈 크기(세로) 차이 ----
    eye_left_h  = euclidean(p("eye_left_top"),  p("eye_left_bottom"))
    eye_right_h = euclidean(p("eye_right_top"), p("eye_right_bottom"))
    eye_size_diff   = abs(eye_left_h - eye_right_h) / face_height
    eye_size_asym   = asymmetry_score(eye_left_h, eye_right_h)

    # ---- 3) 얼굴 기울기 ----
    # 양쪽 눈 외곽을 잇는 선이 수평선과 이루는 각도(라디안)
    eye_l = p("eye_left_outer")
    eye_r = p("eye_right_outer")
    dy = eye_r[1] - eye_l[1]
    dx = eye_r[0] - eye_l[0]
    face_tilt = float(np.arctan2(dy, dx + EPS))  # rad
    face_tilt_abs = abs(face_tilt)

    # ---- 4) 좌우 거리 비율 (코를 기준으로) ----
    nose = p("nose_tip")
    dist_nose_to_left  = euclidean(nose, p("mouth_left"))
    dist_nose_to_right = euclidean(nose, p("mouth_right"))
    mouth_lr_ratio = dist_nose_to_left / (dist_nose_to_right + EPS)
    mouth_lr_asym  = asymmetry_score(dist_nose_to_left, dist_nose_to_right)

    cheek_dist_l = euclidean(nose, p("cheek_left"))
    cheek_dist_r = euclidean(nose, p("cheek_right"))
    cheek_lr_ratio = cheek_dist_l / (cheek_dist_r + EPS)
    cheek_lr_asym  = asymmetry_score(cheek_dist_l, cheek_dist_r)

    # ---- 5) 종합 얼굴 비대칭 점수 ----
    # 위 비대칭 지표들을 평균
    overall_asymmetry = float(np.mean([
        mouth_h_diff,
        eye_size_asym,
        mouth_lr_asym,
        cheek_lr_asym,
        face_tilt_abs,
    ]))

    return {
        "mouth_h_diff":     mouth_h_diff,
        "eye_size_diff":    eye_size_diff,
        "eye_size_asym":    eye_size_asym,
        "face_tilt":        face_tilt_abs,
        "mouth_lr_ratio":   mouth_lr_ratio,
        "mouth_lr_asym":    mouth_lr_asym,
        "cheek_lr_ratio":   cheek_lr_ratio,
        "cheek_lr_asym":    cheek_lr_asym,
        "face_width":       face_width,
        "face_height":      face_height,
        "overall_asymmetry": overall_asymmetry,
    }


# 학습/예측에서 모두 동일한 컬럼 순서를 사용
FEATURE_COLUMNS = [
    "mouth_h_diff",
    "eye_size_diff",
    "eye_size_asym",
    "face_tilt",
    "mouth_lr_ratio",
    "mouth_lr_asym",
    "cheek_lr_ratio",
    "cheek_lr_asym",
    "face_width",
    "face_height",
    "overall_asymmetry",
]


def features_to_dataframe(feature_list: list) -> pd.DataFrame:
    """[{feature dict}, ...] 를 DataFrame으로 변환."""
    return pd.DataFrame(feature_list, columns=FEATURE_COLUMNS + ["label"]
                        if feature_list and "label" in feature_list[0]
                        else FEATURE_COLUMNS)


def feature_vector(features: dict) -> np.ndarray:
    """예측에 쓰이는 1차원 feature vector(shape=[1, n])."""
    return np.array([[features[c] for c in FEATURE_COLUMNS]],
                    dtype=np.float32)
