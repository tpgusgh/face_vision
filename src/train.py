"""
train.py
1) (실데이터가 없을 경우) 더미 데이터 생성
2) data/raw/{normal, abnormal}/ 폴더에서 실 이미지 학습 지원
3) XGBoost 분류기 학습
4) 평가 지표 출력 + Confusion Matrix / Feature Importance 그래프 저장
5) 모델/스케일러 저장

직접 실행:
    python src/train.py                   # 더미 데이터로 학습
    python src/train.py --from-images     # data/raw/ 의 실제 이미지로 학습
"""

import os
import sys
import glob
import argparse
import joblib
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")  # GUI 없는 환경에서도 그래프 저장 가능
import matplotlib.pyplot as plt
import cv2

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
)
from xgboost import XGBClassifier

sys.path.append(os.path.dirname(__file__))

from feature_engineering import FEATURE_COLUMNS, compute_features
from extract_landmarks import LandmarkExtractor
from utils import (
    ensure_dirs, setup_logger, timestamp,
    MODEL_PATH, SCALER_PATH, FEATURE_CSV,
    CM_DIR, FI_DIR, RAW_DIR,
)


# 지원하는 이미지 확장자
IMG_EXTS = ("*.jpg", "*.jpeg", "*.png", "*.bmp", "*.webp")


# ---------------------------------------------------------------
# 더미 데이터 생성
# ---------------------------------------------------------------
def generate_dummy_dataset(n_per_class: int = 300, seed: int = 42) -> pd.DataFrame:
    """
    학습용 더미 데이터를 생성한다.
    label = 0 (정상)  / label = 1 (이상 의심)
    이상 클래스는 비대칭 관련 feature 들이 정상 대비 더 크게 나오도록 분포 조작.
    """
    rng = np.random.default_rng(seed)

    def normal_class():
        return {
            "mouth_h_diff":     np.abs(rng.normal(0.005, 0.003, n_per_class)),
            "eye_size_diff":    np.abs(rng.normal(0.004, 0.002, n_per_class)),
            "eye_size_asym":    np.abs(rng.normal(0.05,  0.02,  n_per_class)),
            "face_tilt":        np.abs(rng.normal(0.02,  0.01,  n_per_class)),
            "mouth_lr_ratio":   rng.normal(1.00, 0.02, n_per_class),
            "mouth_lr_asym":    np.abs(rng.normal(0.02,  0.01,  n_per_class)),
            "cheek_lr_ratio":   rng.normal(1.00, 0.02, n_per_class),
            "cheek_lr_asym":    np.abs(rng.normal(0.02,  0.01,  n_per_class)),
            "face_width":       rng.normal(220, 10, n_per_class),
            "face_height":      rng.normal(260, 12, n_per_class),
        }

    def abnormal_class():
        return {
            "mouth_h_diff":     np.abs(rng.normal(0.030, 0.010, n_per_class)),
            "eye_size_diff":    np.abs(rng.normal(0.020, 0.008, n_per_class)),
            "eye_size_asym":    np.abs(rng.normal(0.20,  0.06,  n_per_class)),
            "face_tilt":        np.abs(rng.normal(0.08,  0.03,  n_per_class)),
            "mouth_lr_ratio":   rng.normal(1.00, 0.10, n_per_class),
            "mouth_lr_asym":    np.abs(rng.normal(0.10,  0.04,  n_per_class)),
            "cheek_lr_ratio":   rng.normal(1.00, 0.08, n_per_class),
            "cheek_lr_asym":    np.abs(rng.normal(0.08,  0.03,  n_per_class)),
            "face_width":       rng.normal(220, 10, n_per_class),
            "face_height":      rng.normal(260, 12, n_per_class),
        }

    df_normal   = pd.DataFrame(normal_class());   df_normal["label"]   = 0
    df_abnormal = pd.DataFrame(abnormal_class()); df_abnormal["label"] = 1
    df = pd.concat([df_normal, df_abnormal], ignore_index=True)

    df["overall_asymmetry"] = df[
        ["mouth_h_diff", "eye_size_asym",
         "mouth_lr_asym", "cheek_lr_asym", "face_tilt"]
    ].mean(axis=1)

    df = df[FEATURE_COLUMNS + ["label"]]
    df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    return df


# ---------------------------------------------------------------
# 실제 이미지 폴더에서 feature 추출
# ---------------------------------------------------------------
def _list_images(folder: str) -> list:
    """폴더 내 모든 이미지 파일 경로 리스트."""
    if not os.path.isdir(folder):
        return []
    files = []
    for ext in IMG_EXTS:
        files.extend(glob.glob(os.path.join(folder, ext)))
        files.extend(glob.glob(os.path.join(folder, ext.upper())))
    return sorted(files)


def build_dataset_from_images(normal_dir: str = None,
                              abnormal_dir: str = None,
                              progress_cb=None) -> pd.DataFrame:
    """
    data/raw/normal/  → label=0
    data/raw/abnormal/→ label=1
    각 이미지에서 FaceMesh feature를 뽑아 DataFrame 반환.

    progress_cb(message: str) 가 주어지면 진행 상황을 콜백으로 보고한다.
    """
    if normal_dir   is None: normal_dir   = os.path.join(RAW_DIR, "normal")
    if abnormal_dir is None: abnormal_dir = os.path.join(RAW_DIR, "abnormal")

    def report(msg):
        if progress_cb is not None:
            progress_cb(msg)
        print(msg)

    extractor = LandmarkExtractor(static_image_mode=True)
    rows = []
    total_ok, total_fail = 0, 0

    for label, folder in [(0, normal_dir), (1, abnormal_dir)]:
        files = _list_images(folder)
        report(f"[INFO] {folder}: 이미지 {len(files)}장 발견")
        for i, fp in enumerate(files, 1):
            img = cv2.imread(fp)
            if img is None:
                total_fail += 1
                report(f"[WARN] 열기 실패: {fp}")
                continue
            ok, coords, _ = extractor.extract(img)
            if not ok:
                total_fail += 1
                report(f"[WARN] 얼굴 미검출: {os.path.basename(fp)}")
                continue
            try:
                feats = compute_features(coords)
            except Exception as e:
                total_fail += 1
                report(f"[WARN] feature 실패 ({os.path.basename(fp)}): {e}")
                continue
            feats["label"] = label
            rows.append(feats)
            total_ok += 1
            if i % 10 == 0:
                report(f"[INFO]   {i}/{len(files)} 처리 중…")

    extractor.close()
    report(f"[INFO] 처리 완료 — 성공 {total_ok}장, 실패 {total_fail}장")

    if not rows:
        raise RuntimeError(
            "사용 가능한 이미지가 없습니다. "
            f"{normal_dir} / {abnormal_dir} 폴더를 확인하세요."
        )

    df = pd.DataFrame(rows)[FEATURE_COLUMNS + ["label"]]
    os.makedirs(os.path.dirname(FEATURE_CSV), exist_ok=True)
    df.to_csv(FEATURE_CSV, index=False)
    report(f"[INFO] feature CSV 저장: {FEATURE_CSV}")
    return df


# ---------------------------------------------------------------
# 시각화 저장
# ---------------------------------------------------------------
def save_confusion_matrix(cm: np.ndarray, save_path: str) -> None:
    fig, ax = plt.subplots(figsize=(4.5, 4.0))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_title("Confusion Matrix")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
    ax.set_xticklabels(["Normal", "Abnormal"])
    ax.set_yticklabels(["Normal", "Abnormal"])
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, str(cm[i, j]),
                    ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black")
    fig.colorbar(im, ax=ax)
    fig.tight_layout()
    fig.savefig(save_path, dpi=120)
    plt.close(fig)


def save_feature_importance(model: XGBClassifier,
                            feature_names: list,
                            save_path: str) -> None:
    importances = model.feature_importances_
    order = np.argsort(importances)[::-1]
    names = [feature_names[i] for i in order]
    vals  = importances[order]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar(range(len(vals)), vals, color="#4C72B0")
    ax.set_xticks(range(len(vals)))
    ax.set_xticklabels(names, rotation=45, ha="right")
    ax.set_title("XGBoost Feature Importance")
    ax.set_ylabel("Importance")
    fig.tight_layout()
    fig.savefig(save_path, dpi=120)
    plt.close(fig)


# ---------------------------------------------------------------
# 메인 학습 루틴
# ---------------------------------------------------------------
def train_model(df: pd.DataFrame = None,
                test_size: float = 0.2,
                random_state: int = 42,
                progress_cb=None) -> dict:
    """학습 + 평가 + 저장."""
    ensure_dirs()
    logger = setup_logger("train")

    def report(msg):
        if progress_cb is not None:
            progress_cb(msg)
        logger.info(msg)

    # 데이터 준비
    if df is None:
        if os.path.exists(FEATURE_CSV):
            report(f"기존 feature CSV 사용: {FEATURE_CSV}")
            df = pd.read_csv(FEATURE_CSV)
        else:
            report("실 데이터가 없어 더미 데이터를 생성합니다.")
            df = generate_dummy_dataset()
            os.makedirs(os.path.dirname(FEATURE_CSV), exist_ok=True)
            df.to_csv(FEATURE_CSV, index=False)
            report(f"더미 feature CSV 저장 완료: {FEATURE_CSV}")

    if "label" not in df.columns:
        raise ValueError("학습 데이터에 'label' 컬럼이 없습니다.")
    if df["label"].nunique() < 2:
        raise ValueError("학습 데이터에 두 클래스(0, 1)가 모두 있어야 합니다.")

    X = df[FEATURE_COLUMNS].values
    y = df["label"].values.astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s  = scaler.transform(X_test)

    model = XGBClassifier(
        n_estimators=200,
        max_depth=4,
        learning_rate=0.1,
        subsample=0.9,
        colsample_bytree=0.9,
        eval_metric="logloss",
        random_state=random_state,
        n_jobs=-1,
    )
    model.fit(X_train_s, y_train)

    y_pred = model.predict(X_test_s)
    acc  = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, zero_division=0)
    rec  = recall_score(y_test, y_pred, zero_division=0)
    f1   = f1_score(y_test, y_pred, zero_division=0)
    cm   = confusion_matrix(y_test, y_pred)
    report_txt = classification_report(
        y_test, y_pred, target_names=["Normal", "Abnormal"], zero_division=0
    )

    report(f"Accuracy : {acc:.4f}")
    report(f"Precision: {prec:.4f}")
    report(f"Recall   : {rec:.4f}")
    report(f"F1-score : {f1:.4f}")
    logger.info("\n" + report_txt)

    ts = timestamp()
    cm_path = os.path.join(CM_DIR, f"cm_{ts}.png")
    fi_path = os.path.join(FI_DIR, f"fi_{ts}.png")
    save_confusion_matrix(cm, cm_path)
    save_feature_importance(model, FEATURE_COLUMNS, fi_path)
    report(f"Confusion matrix 저장: {cm_path}")
    report(f"Feature importance 저장: {fi_path}")

    joblib.dump(model,  MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    report(f"모델 저장: {MODEL_PATH}")
    report(f"스케일러 저장: {SCALER_PATH}")

    return {
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "confusion_matrix": cm.tolist(),
        "report": report_txt,
        "cm_path": cm_path,
        "fi_path": fi_path,
        "model_path": MODEL_PATH,
        "scaler_path": SCALER_PATH,
        "n_samples": len(df),
    }


def train_from_images(normal_dir: str = None,
                      abnormal_dir: str = None,
                      progress_cb=None) -> dict:
    """data/raw/{normal,abnormal} 의 이미지로 학습."""
    df = build_dataset_from_images(normal_dir, abnormal_dir, progress_cb=progress_cb)
    return train_model(df, progress_cb=progress_cb)


# ---------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-images", action="store_true",
                        help="data/raw/{normal,abnormal} 폴더의 실제 이미지로 학습")
    parser.add_argument("--normal-dir",   type=str, default=None)
    parser.add_argument("--abnormal-dir", type=str, default=None)
    args = parser.parse_args()

    if args.from_images:
        result = train_from_images(args.normal_dir, args.abnormal_dir)
    else:
        result = train_model()

    print("\n===== 학습 결과 요약 =====")
    print(f"학습 샘플 수 : {result['n_samples']}")
    print(f"Accuracy : {result['accuracy']:.4f}")
    print(f"Precision: {result['precision']:.4f}")
    print(f"Recall   : {result['recall']:.4f}")
    print(f"F1-score : {result['f1']:.4f}")
    print(f"\nConfusion matrix → {result['cm_path']}")
    print(f"Feature importance → {result['fi_path']}")
    print(f"Model → {result['model_path']}")
