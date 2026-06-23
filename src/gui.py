"""
gui.py
간단한 웹캠 전용 GUI:
  - 큰 웹캠 화면 1개
  - 큰 글씨로 "정상" / "⚠ 이상 의심" 표시
  - 이상 의심 확률 바
  - 시작 / 중지 버튼
  - (옵션) 데이터 폴더로 학습 버튼
  - 짧은 진행 로그

실행:
    python src/gui.py
"""

import os
import sys
import traceback

import cv2
import numpy as np

from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap, QFont
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QTextEdit, QMessageBox, QProgressBar,
    QComboBox,
)

sys.path.append(os.path.dirname(__file__))

from predict import StrokePredictor
from utils import ensure_dirs, MEDICAL_DISCLAIMER


# ---------------------------------------------------------------
# OpenCV BGR ndarray → QPixmap
# ---------------------------------------------------------------
def list_available_cameras(max_test: int = 6) -> list:
    """
    0 ~ max_test-1 까지 카메라 인덱스를 빠르게 검사해서
    실제로 열리는 인덱스 리스트를 반환한다.
    """
    available = []
    for i in range(max_test):
        cap = cv2.VideoCapture(i)
        ok = cap.isOpened()
        if ok:
            ok2, _ = cap.read()  # 실제 프레임 한 장 시도
            if ok2:
                available.append(i)
        cap.release()
    return available


def cv_to_qpixmap(img_bgr: np.ndarray, max_w: int = 720) -> QPixmap:
    if img_bgr is None:
        return QPixmap()
    h, w = img_bgr.shape[:2]
    if w > max_w:
        scale = max_w / w
        img_bgr = cv2.resize(img_bgr, (int(w * scale), int(h * scale)))
        h, w = img_bgr.shape[:2]
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    qimg = QImage(rgb.data, w, h, 3 * w, QImage.Format.Format_RGB888)
    return QPixmap.fromImage(qimg.copy())


# ---------------------------------------------------------------
# 학습을 별도 스레드에서 실행 (UI 멈춤 방지)
# ---------------------------------------------------------------
class TrainThread(QThread):
    log_signal = pyqtSignal(str)
    done_signal = pyqtSignal(dict)
    fail_signal = pyqtSignal(str)

    def __init__(self, mode: str = "dummy"):
        """mode: 'dummy' or 'images'"""
        super().__init__()
        self.mode = mode

    def run(self):
        try:
            from train import train_model, train_from_images
            cb = lambda m: self.log_signal.emit(m)
            if self.mode == "images":
                result = train_from_images(progress_cb=cb)
            else:
                result = train_model(progress_cb=cb)
            self.done_signal.emit(result)
        except Exception as e:
            self.fail_signal.emit(f"{e}\n{traceback.format_exc()}")


# ---------------------------------------------------------------
# 메인 윈도우
# ---------------------------------------------------------------
class StrokeApp(QMainWindow):

    def __init__(self):
        super().__init__()
        ensure_dirs()
        self.setWindowTitle("뇌졸중 의심 탐지 (웹캠)")
        self.resize(900, 800)

        self.predictor = None
        self.cap = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._on_tick)
        self.train_thread = None

        # 결과 안정화를 위한 짧은 이동평균
        self.prob_history = []
        self.history_size = 5

        self._build_ui()
        self._log("[INFO] 프로그램을 시작합니다.")
        self._log(f"[NOTICE] {MEDICAL_DISCLAIMER}")

    # -------------------------- UI --------------------------------
    def _build_ui(self):
        central = QWidget(self)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(10)

        # 상단 타이틀
        title = QLabel("얼굴 비대칭 기반 뇌졸중 의심 탐지")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        root.addWidget(title)

        # 웹캠 화면
        self.lbl_view = QLabel("▶ '웹캠 시작' 버튼을 누르세요.")
        self.lbl_view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_view.setMinimumSize(720, 480)
        self.lbl_view.setStyleSheet(
            "background-color: #111; color: #aaa; "
            "border: 2px solid #444; font-size: 14px;"
        )
        root.addWidget(self.lbl_view, stretch=1)

        # 큰 결과 라벨
        self.lbl_result = QLabel("결과: 대기 중")
        self.lbl_result.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_result.setFont(QFont("Arial", 26, QFont.Weight.Bold))
        self.lbl_result.setStyleSheet("color: #888; padding: 6px;")
        root.addWidget(self.lbl_result)

        # 이상 의심 확률 바
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.setFormat("이상 의심 확률: %p%")
        self.bar.setFixedHeight(28)
        self.bar.setStyleSheet(
            "QProgressBar { border: 1px solid #888; border-radius: 4px; "
            "text-align: center; font-weight: bold; }"
            "QProgressBar::chunk { background-color: #4caf50; }"
        )
        root.addWidget(self.bar)

        # 카메라 선택 줄
        cam_row = QHBoxLayout()
        cam_label = QLabel("카메라:")
        cam_label.setStyleSheet("font-size: 13px;")
        self.combo_cam = QComboBox()
        self.combo_cam.setFixedHeight(34)
        self.combo_cam.setStyleSheet("font-size: 13px;")
        # 기본은 0~3 인덱스 (검색 누르면 실제 사용 가능한 것만 표시됨)
        for i in range(4):
            self.combo_cam.addItem(f"카메라 #{i}", userData=i)

        self.btn_scan_cam = QPushButton("🔍 카메라 검색")
        self.btn_scan_cam.setFixedHeight(34)
        self.btn_scan_cam.setStyleSheet("font-size: 12px;")
        self.btn_scan_cam.setToolTip(
            "연결된 카메라를 자동으로 찾아 목록에 표시"
        )
        self.btn_scan_cam.clicked.connect(self.on_scan_cameras)

        cam_row.addWidget(cam_label)
        cam_row.addWidget(self.combo_cam, stretch=1)
        cam_row.addWidget(self.btn_scan_cam)
        root.addLayout(cam_row)

        # 컨트롤 버튼들
        btn_row = QHBoxLayout()
        self.btn_start = QPushButton("🎥 웹캠 시작")
        self.btn_start.setFixedHeight(46)
        self.btn_start.setStyleSheet("font-size: 14px; font-weight: bold;")
        self.btn_start.clicked.connect(self.on_start)

        self.btn_stop = QPushButton("⏹ 중지")
        self.btn_stop.setFixedHeight(46)
        self.btn_stop.setStyleSheet("font-size: 14px;")
        self.btn_stop.clicked.connect(self.on_stop)
        self.btn_stop.setEnabled(False)

        self.btn_train_img = QPushButton("📂 데이터로 학습")
        self.btn_train_img.setFixedHeight(46)
        self.btn_train_img.setStyleSheet("font-size: 13px;")
        self.btn_train_img.setToolTip(
            "data/raw/normal/ 와 data/raw/abnormal/ 폴더의 이미지로 모델 학습"
        )
        self.btn_train_img.clicked.connect(self.on_train_from_images)

        btn_row.addWidget(self.btn_start)
        btn_row.addWidget(self.btn_stop)
        btn_row.addWidget(self.btn_train_img)
        root.addLayout(btn_row)

        # 짧은 로그
        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setFixedHeight(110)
        self.txt_log.setStyleSheet(
            "background-color: #1e1e1e; color: #ddd; "
            "font-family: monospace; font-size: 11px;"
        )
        root.addWidget(self.txt_log)

        # 의료 경고
        warn = QLabel(f"⚠ {MEDICAL_DISCLAIMER}")
        warn.setAlignment(Qt.AlignmentFlag.AlignCenter)
        warn.setStyleSheet("color: #b00; font-weight: bold; font-size: 11px;")
        warn.setWordWrap(True)
        root.addWidget(warn)

    # -------------------------- 도우미 ------------------------------
    def _log(self, msg: str):
        self.txt_log.append(msg)
        self.txt_log.verticalScrollBar().setValue(
            self.txt_log.verticalScrollBar().maximum()
        )

    def _show_error(self, msg: str):
        self._log(f"[ERROR] {msg}")
        QMessageBox.critical(self, "오류", msg)

    def _ensure_predictor(self) -> bool:
        if self.predictor is not None:
            return True
        try:
            self._log("[INFO] 모델을 로드합니다… (없으면 자동 학습)")
            QApplication.processEvents()
            self.predictor = StrokePredictor(auto_train=True)
            self._log("[INFO] 모델 로드 완료.")
            return True
        except Exception as e:
            self._show_error(f"모델 로드 실패: {e}")
            return False

    def _set_result(self, label_text: str, p_abnormal: float, abnormal: bool):
        """큰 결과 라벨 + 진행 바 색을 업데이트."""
        if abnormal:
            self.lbl_result.setText(f"⚠  {label_text}")
            self.lbl_result.setStyleSheet(
                "color: white; background-color: #b00020; "
                "padding: 8px; border-radius: 6px;"
            )
            chunk_color = "#b00020"
        else:
            self.lbl_result.setText(f"✓  {label_text}")
            self.lbl_result.setStyleSheet(
                "color: white; background-color: #1b873b; "
                "padding: 8px; border-radius: 6px;"
            )
            chunk_color = "#1b873b"

        self.bar.setValue(int(p_abnormal * 100))
        self.bar.setStyleSheet(
            "QProgressBar { border: 1px solid #888; border-radius: 4px; "
            "text-align: center; font-weight: bold; }"
            f"QProgressBar::chunk {{ background-color: {chunk_color}; }}"
        )

    # -------------------------- 슬롯 --------------------------------
    def on_start(self):
        if not self._ensure_predictor():
            return
        if self.cap is not None:
            self._log("[WARN] 웹캠이 이미 실행 중입니다.")
            return

        cam_index = self.combo_cam.currentData()
        if cam_index is None:
            cam_index = 0

        self.cap = cv2.VideoCapture(int(cam_index))
        if not self.cap.isOpened():
            self.cap = None
            self._show_error(
                f"카메라 #{cam_index} 를 열 수 없습니다.\n"
                f"'🔍 카메라 검색' 버튼으로 사용 가능한 카메라를 찾아보세요."
            )
            return

        self.prob_history.clear()
        self._log(f"[INFO] 카메라 #{cam_index} 시작.")
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.combo_cam.setEnabled(False)
        self.btn_scan_cam.setEnabled(False)
        self.timer.start(120)  # 약 8 FPS

    def on_stop(self):
        self.timer.stop()
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.combo_cam.setEnabled(True)
        self.btn_scan_cam.setEnabled(True)
        self._log("[INFO] 웹캠을 중지했습니다.")

    def on_scan_cameras(self):
        """연결된 카메라 검색해서 콤보박스 갱신."""
        self._log("[INFO] 카메라 검색 중… (몇 초 걸릴 수 있음)")
        QApplication.processEvents()
        try:
            available = list_available_cameras(max_test=6)
        except Exception as e:
            self._show_error(f"카메라 검색 실패: {e}")
            return

        self.combo_cam.clear()
        if not available:
            self.combo_cam.addItem("(없음)", userData=None)
            self._log("[WARN] 사용 가능한 카메라가 없습니다.")
            QMessageBox.warning(
                self, "카메라 없음",
                "사용 가능한 카메라를 찾지 못했습니다.\n"
                "- 카메라가 연결되어 있는지\n"
                "- macOS 카메라 권한이 허용되어 있는지\n"
                "확인해 주세요."
            )
            return

        for i in available:
            self.combo_cam.addItem(f"카메라 #{i}", userData=i)
        self._log(f"[INFO] 사용 가능한 카메라 인덱스: {available}")

    def _on_tick(self):
        if self.cap is None:
            return
        ok, frame = self.cap.read()
        if not ok:
            self._log("[WARN] 웹캠 프레임 읽기 실패.")
            return

        frame = cv2.flip(frame, 1)  # 거울 모드

        try:
            res = self.predictor.predict_image_array(frame, save_landmark=False)
        except Exception as e:
            self.lbl_view.setPixmap(cv_to_qpixmap(frame))
            self._log(f"[ERROR] 분석 실패: {e}")
            return

        if not res.get("success"):
            # 얼굴 미검출 — 원본 프레임만 보여주고 결과는 '얼굴 검색 중'
            self.lbl_view.setPixmap(cv_to_qpixmap(frame))
            self.lbl_result.setText("얼굴을 찾는 중…")
            self.lbl_result.setStyleSheet(
                "color: #888; background: #eee; padding: 8px; border-radius: 6px;"
            )
            self.bar.setValue(0)
            return

        # 랜드마크 그려진 프레임 표시
        self.lbl_view.setPixmap(cv_to_qpixmap(res["annotated"]))

        # 짧은 이동평균으로 결과 안정화 (튐 방지)
        self.prob_history.append(res["prob_abnormal"])
        if len(self.prob_history) > self.history_size:
            self.prob_history.pop(0)
        smoothed = float(np.mean(self.prob_history))
        is_abnormal = smoothed >= 0.5
        label_text = "이상 징후 의심" if is_abnormal else "정상"
        self._set_result(label_text, smoothed, is_abnormal)

    # ---------------- 데이터 학습 ----------------
    def on_train_from_images(self):
        from utils import RAW_DIR
        normal_dir   = os.path.join(RAW_DIR, "normal")
        abnormal_dir = os.path.join(RAW_DIR, "abnormal")
        if not (os.path.isdir(normal_dir) and os.path.isdir(abnormal_dir)):
            self._show_error(
                f"다음 폴더에 이미지를 먼저 넣어주세요:\n"
                f"  {normal_dir}\n  {abnormal_dir}"
            )
            return

        self._log("[INFO] 실제 이미지로 학습을 시작합니다…")
        self.btn_train_img.setEnabled(False)
        self.btn_start.setEnabled(False)

        self.train_thread = TrainThread(mode="images")
        self.train_thread.log_signal.connect(self._log)
        self.train_thread.done_signal.connect(self._on_train_done)
        self.train_thread.fail_signal.connect(self._on_train_fail)
        self.train_thread.start()

    def _on_train_done(self, result: dict):
        self.btn_train_img.setEnabled(True)
        self.btn_start.setEnabled(True)
        self._log("[INFO] 학습 완료!")
        # 모델 다시 로드
        self.predictor = None
        self._ensure_predictor()
        QMessageBox.information(
            self, "학습 완료",
            f"학습이 완료되었습니다.\n\n"
            f"학습 샘플 수 : {result.get('n_samples', '?')}\n"
            f"Accuracy : {result['accuracy']:.4f}\n"
            f"Precision: {result['precision']:.4f}\n"
            f"Recall   : {result['recall']:.4f}\n"
            f"F1       : {result['f1']:.4f}\n\n"
            f"혼동행렬: {os.path.basename(result['cm_path'])}\n"
            f"중요도  : {os.path.basename(result['fi_path'])}",
        )

    def _on_train_fail(self, err: str):
        self.btn_train_img.setEnabled(True)
        self.btn_start.setEnabled(True)
        self._show_error(f"학습 실패: {err}")

    # -------------------------- 종료 --------------------------------
    def closeEvent(self, event):
        try:
            self.on_stop()
            if self.predictor is not None:
                self.predictor.close()
        finally:
            event.accept()


def main():
    app = QApplication(sys.argv)
    win = StrokeApp()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
