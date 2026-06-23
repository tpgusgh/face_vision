"""
predict.py
학습된 XGBoost 모델로 한 장의 얼굴 이미지를 예측한다.
- 모델이 없으면 자동으로 train.py 를 호출해서 학습한 뒤 사용한다.
"""

import os
import sys
import joblib
import numpy as np
import cv2

sys.path.append(os.path.dirname(__file__))

from extract_landmarks import LandmarkExtractor, save_landmark_image
from feature_engineering import compute_features, feature_vector, FEATURE_COLUMNS
from utils import (
    ensure_dirs, setup_logger, timestamp, append_log,
    MODEL_PATH, SCALER_PATH, LANDMARKS_DIR,
)


class StrokePredictor:
    """모델/스케일러 로드 + 한 프레임 예측을 담당하는 클래스."""

    def __init__(self, auto_train: bool = True):
        ensure_dirs()
        self.logger = setup_logger("predict")
        self.extractor = LandmarkExtractor(static_image_mode=True)

        if not (os.path.exists(MODEL_PATH) and os.path.exists(SCALER_PATH)):
            if not auto_train:
                raise FileNotFoundError(
                    f"모델 파일을 찾을 수 없습니다: {MODEL_PATH}"
                )
            self.logger.info("저장된 모델이 없어 자동 학습을 시작합니다…")
            from train import train_model
            train_model()

        self.model  = joblib.load(MODEL_PATH)
        self.scaler = joblib.load(SCALER_PATH)
        self.logger.info("모델과 스케일러를 로드했습니다.")

    # ---------------------------------------------------------------
    def predict_image_array(self, image_bgr: np.ndarray,
                            save_landmark: bool = True) -> dict:
        """
        BGR 이미지(np.ndarray) 한 장을 받아서 결과 dict를 반환한다.

        반환 dict:
            success      : True/False
            label        : 0(정상) / 1(이상 의심)
            label_text   : 한국어 결과 문자열
            prob_normal  : 정상 확률 (0~1)
            prob_abnormal: 이상 확률 (0~1)
            features     : 계산된 feature dict
            annotated    : 시각화 이미지 (np.ndarray)
            landmark_path: 저장된 시각화 이미지 경로 (or None)
            messages     : 로그 메시지 리스트
        """
        msgs = []
        if image_bgr is None:
            return {
                "success": False, "messages": ["[ERROR] 이미지가 비어 있습니다."]
            }

        ok, coords, result = self.extractor.extract(image_bgr)
        if not ok:
            return {
                "success": False,
                "messages": ["[ERROR] 얼굴을 검출하지 못했습니다."],
            }
        msgs.append("[INFO] 얼굴 검출 성공")

        # 랜드마크 시각화
        annotated = self.extractor.draw(image_bgr, result)
        annotated = self.extractor.draw_keypoints(annotated, coords)
        msgs.append("[INFO] 랜드마크 추출 완료")

        # feature 추출
        try:
            features = compute_features(coords)
        except Exception as e:
            return {
                "success": False,
                "messages": msgs + [f"[ERROR] feature 계산 실패: {e}"],
            }

        # 예측
        x = feature_vector(features)
        x_s = self.scaler.transform(x)
        prob = self.model.predict_proba(x_s)[0]
        prob_normal   = float(prob[0])
        prob_abnormal = float(prob[1])
        label = int(prob_abnormal >= 0.5)
        label_text = "이상 징후 의심" if label == 1 else "정상"

        msgs.append(f"[RESULT] 이상 징후 의심 확률: {prob_abnormal*100:.1f}%")

        landmark_path = None
        if save_landmark:
            ts = timestamp()
            landmark_path = os.path.join(LANDMARKS_DIR, f"landmark_{ts}.png")
            save_landmark_image(annotated, landmark_path)
            append_log(
                f"label={label_text}, p_abnormal={prob_abnormal:.3f}, "
                f"img={landmark_path}"
            )

        return {
            "success": True,
            "label": label,
            "label_text": label_text,
            "prob_normal":   prob_normal,
            "prob_abnormal": prob_abnormal,
            "features": features,
            "annotated": annotated,
            "landmark_path": landmark_path,
            "messages": msgs,
        }

    # ---------------------------------------------------------------
    def predict_image_file(self, image_path: str) -> dict:
        """파일 경로로부터 예측."""
        if not os.path.exists(image_path):
            return {"success": False,
                    "messages": [f"[ERROR] 이미지 파일이 없습니다: {image_path}"]}
        img = cv2.imread(image_path)
        if img is None:
            return {"success": False,
                    "messages": [f"[ERROR] 이미지를 열 수 없습니다: {image_path}"]}
        return self.predict_image_array(img)

    def close(self):
        self.extractor.close()


# 단독 실행: python src/predict.py <image_path>
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python src/predict.py <image_path>")
        sys.exit(0)

    predictor = StrokePredictor()
    res = predictor.predict_image_file(sys.argv[1])
    for m in res.get("messages", []):
        print(m)
    if res.get("success"):
        print(f"\n결과: {res['label_text']}")
        print(f"정상 확률   : {res['prob_normal']*100:.2f}%")
        print(f"이상 의심확률: {res['prob_abnormal']*100:.2f}%")
        print(f"시각화 이미지: {res['landmark_path']}")
    predictor.close()
