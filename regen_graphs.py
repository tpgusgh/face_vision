"""
regen_graphs.py
저장된 모델·feature CSV 로부터 그래프를 한국어 라벨로 재생성한다.
실행:  python regen_graphs.py

(mediapipe 로드를 피하기 위해 의존성을 최소화함)
"""

import os
import sys
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix

# 한글 폰트 (macOS)
plt.rcParams["font.family"] = "AppleGothic"
plt.rcParams["axes.unicode_minus"] = False

# ─── 경로 (mediapipe import 없이 인라인) ───────────────────────
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH   = os.path.join(PROJECT_ROOT, "models", "xgb_model.joblib")
SCALER_PATH  = os.path.join(PROJECT_ROOT, "models", "scaler.joblib")
FEATURE_CSV  = os.path.join(PROJECT_ROOT, "data", "processed", "features.csv")
CM_DIR       = os.path.join(PROJECT_ROOT, "outputs", "confusion_matrix")
FI_DIR       = os.path.join(PROJECT_ROOT, "outputs", "feature_importance")
os.makedirs(CM_DIR, exist_ok=True)
os.makedirs(FI_DIR, exist_ok=True)

FEATURE_COLUMNS = [
    "mouth_h_diff", "eye_size_diff", "eye_size_asym", "face_tilt",
    "mouth_lr_ratio", "mouth_lr_asym", "cheek_lr_ratio", "cheek_lr_asym",
    "face_width", "face_height", "overall_asymmetry",
]

KOR_NAMES = {
    "mouth_h_diff":      "입꼬리\n높이차",
    "eye_size_diff":     "눈 크기\n차이",
    "eye_size_asym":     "눈 크기\n비대칭",
    "face_tilt":         "얼굴\n기울기",
    "mouth_lr_ratio":    "입꼬리\n좌우 비율",
    "mouth_lr_asym":     "입꼬리\n좌우 비대칭",
    "cheek_lr_ratio":    "광대\n좌우 비율",
    "cheek_lr_asym":     "광대\n좌우 비대칭",
    "face_width":        "얼굴 너비",
    "face_height":       "얼굴 높이",
    "overall_asymmetry": "종합\n비대칭 점수",
}


def timestamp():
    from datetime import datetime
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def save_confusion_kor(cm: np.ndarray, save_path: str):
    fig, ax = plt.subplots(figsize=(8.5, 7.2))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_title("혼동행렬 — AI 가 무엇을 맞히고 무엇을 틀렸나",
                 fontsize=15, fontweight="bold", pad=14)
    ax.set_xlabel("AI 가 예측한 결과", fontsize=13, labelpad=10)
    ax.set_ylabel("실제 정답 (라벨)", fontsize=13, labelpad=10)
    ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
    ax.set_xticklabels(["정상", "이상 의심"], fontsize=12)
    ax.set_yticklabels(["정상", "이상 의심"], fontsize=12)

    labels = [
        ["정상을 정상으로\n잘 맞춤 (TN)",
         "정상을 이상이라\n잘못 판단 (FP)"],
        ["환자를 놓침 (FN)\n※ 의료에서 가장 위험",
         "환자를 정확히\n잡아냄 (TP)"],
    ]
    for i in range(2):
        for j in range(2):
            count = cm[i, j]
            txt_color = "white" if count > cm.max() / 2 else "black"
            ax.text(j, i - 0.18, f"{count}",
                    ha="center", va="center",
                    fontsize=26, fontweight="bold", color=txt_color)
            ax.text(j, i + 0.25, labels[i][j],
                    ha="center", va="center",
                    fontsize=10, color=txt_color)

    cbar = fig.colorbar(im, ax=ax, shrink=0.8)
    cbar.set_label("샘플 수", fontsize=11)

    fig.text(0.5, 0.02,
             "대각선(왼쪽 위·오른쪽 아래) 숫자가 클수록 좋음 — 맞춘 것\n"
             "반대 대각선 숫자가 작을수록 좋음 — 틀린 것",
             ha="center", fontsize=10, color="#555555", style="italic")
    fig.tight_layout(rect=[0, 0.05, 1, 1])
    fig.savefig(save_path, dpi=140)
    plt.close(fig)


def save_feature_importance_kor(importances, feature_names, save_path):
    order = np.argsort(importances)[::-1]
    names_kor = [KOR_NAMES.get(feature_names[i], feature_names[i])
                 for i in order]
    vals = importances[order]

    fig, ax = plt.subplots(figsize=(11, 6.5))
    colors = []
    for i, _ in enumerate(vals):
        if i == 0:   colors.append("#B00020")
        elif i == 1: colors.append("#1F3A68")
        elif i == 2: colors.append("#1B873B")
        else:        colors.append("#4C72B0")

    bars = ax.bar(range(len(vals)), vals, color=colors,
                  edgecolor="white", linewidth=1.5)
    for i, b in enumerate(bars):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.005,
                f"{vals[i]:.3f}", ha="center", va="bottom",
                fontsize=10, color="#333333", fontweight="bold")

    ax.set_title("어떤 비대칭 지표가 판별에 가장 중요했나",
                 fontsize=15, fontweight="bold", pad=14)
    ax.set_ylabel("중요도 (0 ~ 1)", fontsize=12, labelpad=8)
    ax.set_xlabel("AI 가 사용한 11개 비대칭 지표 (왼쪽일수록 더 중요)",
                  fontsize=12, labelpad=8)
    ax.set_xticks(range(len(vals)))
    ax.set_xticklabels(names_kor, fontsize=11)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    ax.set_ylim(0, max(vals) * 1.18)

    if len(vals) > 0:
        top_name = names_kor[0].replace("\n", " ")
        ax.annotate(f"가장 결정적이었던 지표: {top_name}",
                    xy=(0, vals[0]),
                    xytext=(len(vals) * 0.45, vals[0] * 0.92),
                    fontsize=11, color="#B00020", fontweight="bold",
                    arrowprops=dict(arrowstyle="->", color="#B00020",
                                    lw=1.5, connectionstyle="arc3,rad=-0.2"))

    fig.text(0.5, 0.02,
             "막대가 길수록 그 지표가 AI 판단에 큰 영향 — "
             "\"왜 그렇게 판단했나\" 의 근거",
             ha="center", fontsize=10, color="#555555", style="italic")
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    fig.savefig(save_path, dpi=140)
    plt.close(fig)


def main():
    print("[1/4] 데이터·모델 로드 시작…", flush=True)
    if not os.path.exists(FEATURE_CSV):
        print(f"[ERROR] feature CSV 없음: {FEATURE_CSV}", flush=True); sys.exit(1)
    if not os.path.exists(MODEL_PATH):
        print(f"[ERROR] 모델 파일 없음: {MODEL_PATH}", flush=True); sys.exit(1)

    df = pd.read_csv(FEATURE_CSV)
    X = df[FEATURE_COLUMNS].values
    y = df["label"].values.astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y)
    model  = joblib.load(MODEL_PATH)
    scaler = joblib.load(SCALER_PATH)
    X_test_s = scaler.transform(X_test)
    print(f"  → 학습 샘플 {len(X_train)}장, 테스트 {len(X_test)}장", flush=True)

    print("[2/4] 혼동행렬 그리기…", flush=True)
    y_pred = model.predict(X_test_s)
    cm = confusion_matrix(y_test, y_pred)
    ts = timestamp()
    cm_path = os.path.join(CM_DIR, f"cm_kor_{ts}.png")
    save_confusion_kor(cm, cm_path)
    print(f"  저장: {cm_path}", flush=True)
    print(f"  TN={cm[0,0]}  FP={cm[0,1]}  FN={cm[1,0]}  TP={cm[1,1]}",
          flush=True)

    print("[3/4] 특성 중요도 그리기…", flush=True)
    fi_path = os.path.join(FI_DIR, f"fi_kor_{ts}.png")
    save_feature_importance_kor(model.feature_importances_,
                                FEATURE_COLUMNS, fi_path)
    print(f"  저장: {fi_path}", flush=True)
    order = np.argsort(model.feature_importances_)[::-1][:3]
    print("  TOP 3 중요 feature:", flush=True)
    for i, idx in enumerate(order, 1):
        nm = KOR_NAMES.get(FEATURE_COLUMNS[idx], FEATURE_COLUMNS[idx])
        print(f"    {i}위. {nm.replace(chr(10), ' ')}  "
              f"({model.feature_importances_[idx]:.4f})", flush=True)

    print("[4/4] 완료. 이제 python make_slides.py 다시 돌리면 슬라이드에 반영됨.",
          flush=True)


if __name__ == "__main__":
    main()
