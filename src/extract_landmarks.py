"""
extract_landmarks.py
MediaPipe FaceMesh를 사용해서 얼굴 랜드마크를 추출하고
시각화 이미지를 생성하는 모듈.
"""

import os
import cv2
import numpy as np

# mediapipe 0.10.35+ 일부 환경에서 mp.solutions 가 자동 attach 되지
# 않는 케이스가 있어, 두 가지 import 경로를 모두 시도한다.
try:
    import mediapipe as mp
    mp_face_mesh = mp.solutions.face_mesh
    mp_drawing = mp.solutions.drawing_utils
    mp_drawing_styles = mp.solutions.drawing_styles
except (AttributeError, ImportError):
    from mediapipe.python.solutions import face_mesh as mp_face_mesh
    from mediapipe.python.solutions import drawing_utils as mp_drawing
    from mediapipe.python.solutions import drawing_styles as mp_drawing_styles


# FaceMesh 468개 랜드마크 중 분석에 사용할 주요 인덱스
# 좌/우 표기는 거울 기준이 아닌 사람 본인 기준
KEY_LANDMARKS = {
    # 입꼬리
    "mouth_left":  61,
    "mouth_right": 291,
    # 눈 외곽 코너
    "eye_left_outer":   33,
    "eye_left_inner":   133,
    "eye_right_inner":  362,
    "eye_right_outer":  263,
    # 눈 위/아래 (눈 크기 측정용)
    "eye_left_top":     159,
    "eye_left_bottom":  145,
    "eye_right_top":    386,
    "eye_right_bottom": 374,
    # 코 끝, 미간, 턱 끝
    "nose_tip":   1,
    "nose_top":   168,
    "chin":       152,
    # 좌/우 광대
    "cheek_left":  234,
    "cheek_right": 454,
}


class LandmarkExtractor:
    """MediaPipe FaceMesh 래퍼 클래스."""

    def __init__(self, static_image_mode: bool = True,
                 max_num_faces: int = 1,
                 min_detection_confidence: float = 0.5):
        self.face_mesh = mp_face_mesh.FaceMesh(
            static_image_mode=static_image_mode,
            max_num_faces=max_num_faces,
            refine_landmarks=True,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=0.5,
        )

    def extract(self, image_bgr: np.ndarray):
        """
        BGR 이미지를 받아서
        (success: bool, landmarks_xy: np.ndarray[468,2], result)
        형태로 반환한다.

        landmarks_xy 는 픽셀 좌표 (x, y).
        실패시 (False, None, None).
        """
        if image_bgr is None or image_bgr.size == 0:
            return False, None, None

        h, w = image_bgr.shape[:2]
        rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        result = self.face_mesh.process(rgb)

        if not result.multi_face_landmarks:
            return False, None, None

        face = result.multi_face_landmarks[0]
        coords = np.array(
            [(lm.x * w, lm.y * h) for lm in face.landmark],
            dtype=np.float32,
        )
        return True, coords, result

    def draw(self, image_bgr: np.ndarray, result) -> np.ndarray:
        """FaceMesh 시각화 이미지를 그려서 반환한다."""
        annotated = image_bgr.copy()
        if result is None or not result.multi_face_landmarks:
            return annotated

        for face_landmarks in result.multi_face_landmarks:
            mp_drawing.draw_landmarks(
                image=annotated,
                landmark_list=face_landmarks,
                connections=mp_face_mesh.FACEMESH_TESSELATION,
                landmark_drawing_spec=None,
                connection_drawing_spec=mp_drawing_styles
                    .get_default_face_mesh_tesselation_style(),
            )
            mp_drawing.draw_landmarks(
                image=annotated,
                landmark_list=face_landmarks,
                connections=mp_face_mesh.FACEMESH_CONTOURS,
                landmark_drawing_spec=None,
                connection_drawing_spec=mp_drawing_styles
                    .get_default_face_mesh_contours_style(),
            )
        return annotated

    def draw_keypoints(self, image_bgr: np.ndarray,
                       coords: np.ndarray) -> np.ndarray:
        """KEY_LANDMARKS 만 강조 표시."""
        out = image_bgr.copy()
        if coords is None:
            return out
        for name, idx in KEY_LANDMARKS.items():
            if idx >= len(coords):
                continue
            x, y = int(coords[idx][0]), int(coords[idx][1])
            cv2.circle(out, (x, y), 3, (0, 255, 0), -1)
            cv2.putText(out, name, (x + 4, y - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.35,
                        (0, 255, 255), 1, cv2.LINE_AA)
        return out

    def close(self):
        """리소스 정리."""
        try:
            self.face_mesh.close()
        except Exception:
            pass


def save_landmark_image(image_bgr: np.ndarray, save_path: str) -> bool:
    """랜드마크 시각화 이미지를 저장."""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    return bool(cv2.imwrite(save_path, image_bgr))
