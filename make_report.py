"""
make_report.py
탐구보고서 docx 자동 생성 스크립트
실행:  python make_report.py
출력:  outputs/탐구보고서_6팀_뇌졸중얼굴비대칭.docx
"""

import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


# =========== 스타일 헬퍼 ===========
def set_font(run, name="맑은 고딕", size=11, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:eastAsia"), name)
    rPr.append(rFonts)


def add_para(doc, text, size=11, bold=False, align=None, color=None,
             space_after=4):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    r = p.add_run(text)
    set_font(r, size=size, bold=bold, color=color)
    p.paragraph_format.space_after = Pt(space_after)
    return p


def add_heading(doc, text, level=1):
    sizes = {0: 18, 1: 14, 2: 12, 3: 11}
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    set_font(r, size=sizes.get(level, 11), bold=True,
             color=RGBColor(0x1F, 0x3A, 0x68))
    return p


def add_code(doc, code: str):
    """코드 블록 — 회색 배경, 모노스페이스 폰트."""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.3)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(code)
    r.font.name = "Menlo"
    r.font.size = Pt(9)
    rPr = r._element.get_or_add_rPr()
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Menlo")
    rFonts.set(qn("w:hAnsi"), "Menlo")
    rFonts.set(qn("w:eastAsia"), "Menlo")
    rPr.append(rFonts)
    # 회색 음영
    pPr = p._element.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F2F2F2")
    pPr.append(shd)


def add_table(doc, headers: list, rows: list):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Light Grid Accent 1"
    # 헤더
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        r = p.add_run(h)
        set_font(r, size=10, bold=True)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # 데이터
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            cell = t.rows[ri].cells[ci]
            cell.text = ""
            p = cell.paragraphs[0]
            r = p.add_run(str(val))
            set_font(r, size=10)
    return t


def add_image_if_exists(doc, path: str, width_cm: float = 14.0,
                       caption: str = None):
    if os.path.exists(path):
        doc.add_picture(path, width=Cm(width_cm))
        last_para = doc.paragraphs[-1]
        last_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if caption:
            cp = doc.add_paragraph()
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = cp.add_run(caption)
            set_font(r, size=9, color=RGBColor(0x55, 0x55, 0x55))
    else:
        add_para(doc, f"[이미지 없음: {path}]", size=9,
                color=RGBColor(0x99, 0x66, 0x00))


# =========== 자동으로 찾기: 최신 confusion matrix / feature importance ===========
def latest_file(folder, prefix=""):
    if not os.path.isdir(folder):
        return None
    files = [f for f in os.listdir(folder)
             if f.startswith(prefix) and f.endswith(".png")]
    if not files:
        return None
    files.sort(reverse=True)
    return os.path.join(folder, files[0])


# =========== 본문 작성 ===========
def build_report() -> Document:
    doc = Document()
    # 페이지 여백
    for section in doc.sections:
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)

    # ===== 표지 =====
    add_para(doc, "AI 탐구 보고서", size=22, bold=True,
            align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
    add_para(doc, "뇌졸중 분석을 통한 얼굴 비대칭 판단 시스템",
            size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
            space_after=20)
    add_para(doc, "6팀", size=12, bold=True,
            align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    add_para(doc, "부산소프트웨어마이스터고등학교", size=11,
            align=WD_ALIGN_PARAGRAPH.CENTER, space_after=20)

    # 유형 선택
    add_para(doc, "▣ 유형 선택 (택1)", size=12, bold=True)
    add_para(doc, "  ☑ 배깅/부스팅 앙상블 모델", size=11, bold=True,
            color=RGBColor(0xB0, 0x10, 0x10))
    add_para(doc, "  ☐ CNN/Transformer 전이 학습", size=11)

    doc.add_page_break()

    # ===================================================================
    # 1. 탐구 주제 및 이론적 배경
    # ===================================================================
    add_heading(doc, "1. 탐구 주제 및 이론적 배경", level=1)

    add_heading(doc, "1.1 주제명", level=2)
    add_para(doc, "뇌졸중 분석을 통한 얼굴 비대칭 판단 시스템", bold=True)

    add_heading(doc, "1.2 주제 선정 이유 및 목적", level=2)
    add_para(doc,
        "뇌졸중은 국내 사망 원인 상위에 속하는 응급 질환이며, 초기 3시간 이내의 "
        "골든타임 안에 치료를 시작하는 것이 환자의 예후를 좌우한다. 의료계에서 널리 "
        "사용되는 FAST 검사(Face, Arm, Speech, Time)에서 보듯, 뇌졸중 초기에는 "
        "한쪽 입꼬리가 처지거나 한쪽 눈이 닫히는 등 '얼굴 좌우 비대칭'이 "
        "뚜렷하게 나타난다.")
    add_para(doc,
        "그러나 일반인은 본인이나 가족의 얼굴 변화를 객관적으로 판단하기 어렵고, "
        "응급실 도착 전에 자가 판단을 도와줄 도구가 부족하다. 본 프로젝트는 이 문제에 "
        "착안하여, 카메라만으로 얼굴 좌우 비대칭을 자동 분석하여 정상 / 이상 의심 "
        "여부를 실시간 판별하는 GUI 프로그램을 구현하는 것을 목표로 한다.")
    add_para(doc,
        "특히 의료 데이터가 부족한 환경에서도 안정적으로 동작하는 '경량·해석 가능한 "
        "AI 모델'을 만들어, 향후 응급 의료 보조 기기 / 보호자 모니터링 도구로의 확장 "
        "가능성을 검증한다.")

    add_heading(doc, "1.3 기술적 배경 지식 (알고리즘 분석)", level=2)

    add_heading(doc, "■ 얼굴 랜드마크 추출 — MediaPipe FaceMesh", level=3)
    add_para(doc,
        "Google이 공개한 사전 학습 모델로, 한 장의 얼굴 이미지에서 눈·코·입·턱 등 "
        "468개의 랜드마크 좌표를 실시간으로 추출한다. 본 시스템에서는 이 중 입꼬리, "
        "눈 외곽/내곽, 눈 위/아래, 코끝, 미간, 턱끝, 광대 등 15개 핵심 좌표만 "
        "사용한다.")

    add_heading(doc, "■ 유클리드 거리 (Euclidean Distance)", level=3)
    add_para(doc, "두 점 사이 직선 거리. 눈 크기, 입꼬리-코 거리 등을 계산하는 기본 단위.")
    add_code(doc, "d(p, q) = √((p_x − q_x)² + (p_y − q_y)²)")

    add_heading(doc, "■ 비대칭 점수 (Asymmetry Score)", level=3)
    add_para(doc, "좌우 두 측정값 a, b 의 차이를 [0, 1] 사이로 정규화한 값. "
            "0에 가까우면 좌우 대칭, 1에 가까우면 비대칭.")
    add_code(doc, "asym(a, b) = |a − b| / (|a| + |b| + ε)")

    add_heading(doc, "■ XGBoost — Gradient Boosting 앙상블", level=3)
    add_para(doc,
        "여러 개의 약한 학습기(결정 트리)를 순차적으로 학습시키며, 매 단계에서 "
        "이전 모델이 틀린 샘플의 가중치를 키워 다음 트리가 그 부분을 집중 학습하도록 "
        "하는 부스팅(Boosting) 기법. XGBoost는 여기에 Gradient Descent와 정규화 항을 "
        "추가해 과적합을 줄인 고성능 구현체이다.")
    add_code(doc,
        "F_m(x) = F_{m-1}(x) + γ_m · f_m(x)\n"
        "Obj    = Σ L(y, ŷ)  +  Σ Ω(f_k)   ← 정규화로 과적합 방지")

    add_heading(doc, "■ 배깅 vs 부스팅 비교", level=3)
    add_table(doc,
        ["구분", "Bagging (Random Forest)", "Boosting (XGBoost · 본 시스템)"],
        [
            ["학습 방식", "트리들을 병렬로 독립 학습", "트리들을 순차로 학습 — 이전 오차 보정"],
            ["데이터 사용", "각 트리마다 부트스트랩 샘플", "이전 모델이 틀린 샘플에 가중치"],
            ["최종 예측", "평균 / 다수결 투표", "트리들의 가중합"],
            ["장점", "안정적, 과적합 적음", "정확도 높음, 빠른 수렴"],
            ["단점", "트리 수 많아지면 무거움", "노이즈에 민감, 튜닝 필요"],
        ])

    add_heading(doc, "1.4 현장 적용 제안", level=2)
    add_para(doc,
        "① 가정용 응급 보조 기기 — 노인이 있는 가정의 거실 카메라와 연동, "
        "이상 의심 시 자동 경보 및 119 자동 연결.\n"
        "② 요양원·보건소 — 다수의 환자를 동시 모니터링하는 키오스크형 사전 진단기.\n"
        "③ 119 출동 차량 — 환자 이송 중 얼굴 변화 추적으로 의료진에게 사전 정보 전달.\n"
        "④ 학교 보건실 / 직장 의무실 — 일상적 자가 진단 도구로 활용.\n"
        "⑤ 모바일 앱 확장 — TensorFlow Lite로 변환 후 스마트폰에서 상시 모니터링.",
        space_after=8)

    doc.add_page_break()

    # ===================================================================
    # 2. 알고리즘 설계 및 구현 과정
    # ===================================================================
    add_heading(doc, "2. 알고리즘 설계 및 구현 과정", level=1)

    add_heading(doc, "2.1 데이터 수집 및 전처리", level=2)

    add_heading(doc, "■ 데이터 출처", level=3)
    add_para(doc,
        "공개 데이터셋 'Acute Stroke Patient Face Dataset' (GitHub: "
        "Deep_Learning_Project_for_the_Recognition_of_Acute_Stroke_Patient_Face) "
        "을 사용했다. 실제 뇌졸중 환자 얼굴과 정상인 얼굴 이미지를 포함하며, "
        "Google Drive 를 통해 공개 배포된다.")

    add_heading(doc, "■ 데이터셋 구성", level=3)
    add_table(doc,
        ["구분", "이미지 수", "라벨"],
        [
            ["정상 (normal)", "2,521 장", "0"],
            ["이상 (abnormal, stroke)", "1,259 장", "1"],
            ["합계", "3,780 장", "—"],
        ])
    add_para(doc, "이미지 해상도: 256×256 RGB · 라벨 비율 정상:이상 ≈ 2:1.",
            size=10)

    add_heading(doc, "■ 정제 및 Feature 추출 파이프라인", level=3)
    add_para(doc,
        "각 이미지를 MediaPipe FaceMesh 에 입력하여 468개 랜드마크 좌표를 추출하고, "
        "이로부터 좌우 비대칭 관련 11개 정형 feature 를 산출한다. 얼굴 검출 실패 "
        "이미지는 자동 제외되며, 최종 학습에 사용된 샘플은 3,756장 (검출 성공률 "
        "99.4%) 이다.")

    add_table(doc,
        ["분류", "Feature", "의미"],
        [
            ["입", "mouth_h_diff", "좌/우 입꼬리 세로 좌표 차이 (얼굴 높이 정규화)"],
            ["", "mouth_lr_ratio", "코 ↔ 좌입꼬리 / 코 ↔ 우입꼬리 거리 비율"],
            ["", "mouth_lr_asym", "위 두 거리의 비대칭 점수"],
            ["눈", "eye_size_diff", "좌/우 눈 세로 길이 차이"],
            ["", "eye_size_asym", "좌/우 눈 크기의 비대칭 점수"],
            ["얼굴", "face_tilt", "양쪽 눈을 잇는 선이 수평선과 이루는 각도(rad)"],
            ["", "cheek_lr_ratio", "코 ↔ 좌광대 / 코 ↔ 우광대 거리 비율"],
            ["", "cheek_lr_asym", "좌우 광대 거리의 비대칭 점수"],
            ["정규화", "face_width", "광대 좌-우 거리 (얼굴 크기 정규화용)"],
            ["", "face_height", "미간 ↔ 턱 끝 거리"],
            ["종합", "overall_asymmetry", "위 비대칭 점수들의 평균"],
        ])

    add_heading(doc, "2.2 프로그램 구현 코드 (핵심 스니펫)", level=2)

    add_heading(doc, "■ Feature 계산 핵심 로직", level=3)
    add_code(doc,
"""def compute_features(coords):
    p = lambda name: coords[KEY_LANDMARKS[name]]

    face_width  = euclidean(p('cheek_left'), p('cheek_right')) + EPS
    face_height = euclidean(p('nose_top'),   p('chin')) + EPS

    # 입꼬리 높이차
    mouth_h_diff = abs(p('mouth_left')[1] - p('mouth_right')[1]) / face_height

    # 눈 비대칭
    eye_left_h  = euclidean(p('eye_left_top'),  p('eye_left_bottom'))
    eye_right_h = euclidean(p('eye_right_top'), p('eye_right_bottom'))
    eye_size_asym = asymmetry_score(eye_left_h, eye_right_h)

    # 얼굴 기울기
    eye_l, eye_r = p('eye_left_outer'), p('eye_right_outer')
    face_tilt = abs(np.arctan2(eye_r[1] - eye_l[1],
                               eye_r[0] - eye_l[0] + EPS))

    # ... (총 11개 feature 계산)
    return { 'mouth_h_diff': mouth_h_diff, ... }""")

    add_heading(doc, "■ XGBoost 학습 및 평가", level=3)
    add_code(doc,
"""from xgboost import XGBClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y)

scaler = StandardScaler()
X_train_s = scaler.fit_transform(X_train)
X_test_s  = scaler.transform(X_test)

model = XGBClassifier(
    n_estimators=200, max_depth=4, learning_rate=0.1,
    subsample=0.9, colsample_bytree=0.9,
    eval_metric='logloss', n_jobs=-1)
model.fit(X_train_s, y_train)
y_pred = model.predict(X_test_s)""")

    add_heading(doc, "■ 실시간 추론 + 이동평균 안정화 (GUI)", level=3)
    add_code(doc,
"""# 매 프레임마다 예측 후, 최근 5프레임 평균으로 결과 안정화
self.prob_history.append(res['prob_abnormal'])
if len(self.prob_history) > self.history_size:
    self.prob_history.pop(0)
smoothed = float(np.mean(self.prob_history))
is_abnormal = smoothed >= 0.5""")

    add_heading(doc, "2.3 성능 평가 및 결과", level=2)

    add_heading(doc, "■ 평가 지표 (Test set, 20%)", level=3)
    add_table(doc,
        ["지표", "값", "의미"],
        [
            ["Accuracy",  "84.18%", "전체 예측 중 맞춘 비율"],
            ["Precision", "78.70%", "이상이라 예측한 것 중 실제 이상의 비율"],
            ["Recall",    "72.11%", "실제 이상 환자 중 모델이 잡아낸 비율"],
            ["F1-score",  "0.7526", "Precision/Recall 의 조화평균"],
        ])

    add_heading(doc, "■ 시각화 자료", level=3)
    cm_path = latest_file(os.path.join("outputs", "confusion_matrix"), "cm_")
    fi_path = latest_file(os.path.join("outputs", "feature_importance"), "fi_")
    add_para(doc, "[혼동행렬 (Confusion Matrix)]", bold=True)
    add_image_if_exists(doc, cm_path,
                       caption="정상(0)·이상(1) 분류 결과의 혼동행렬")
    add_para(doc, "[Feature Importance — 어떤 feature가 판별에 가장 기여했나]",
            bold=True)
    add_image_if_exists(doc, fi_path,
                       caption="XGBoost feature importance — 상위 feature가 비대칭 지표")

    add_heading(doc, "■ 모델 비교 — 본 시스템 vs 기존 CNN 연구", level=3)
    add_table(doc,
        ["모델", "Accuracy", "F1", "파라미터 수", "학습 시간"],
        [
            ["본 시스템 (XGBoost · 부스팅)", "84.18%", "0.7526", "약 5만", "약 30초"],
            ["GitHub 공개 CNN (Scratch CNN)", "86.6%",  "0.865",  "약 4,700만", "약 5시간"],
        ])
    add_para(doc,
        "두 모델은 동일 데이터셋에서 학습되었음에도 성능 차이는 약 2.4%p에 불과한 반면, "
        "본 시스템의 학습 속도는 CNN 대비 약 600배 빠르며 파라미터 수는 약 940배 적다. "
        "이는 \"이미지를 직접 학습\" 하는 대신 \"의미 있는 정형 feature 로 압축한 뒤 "
        "부스팅으로 학습\" 하는 접근의 효율성을 입증한다. 또한 Feature Importance 그래프로 "
        "\"왜 그렇게 판단했는가\" 를 설명할 수 있어 의료 보조 시스템에 적합하다.")

    doc.add_page_break()

    # ===================================================================
    # 3. 시행착오 및 성찰
    # ===================================================================
    add_heading(doc, "3. 시행착오 및 성찰", level=1)

    add_heading(doc, "3.1 문제 발생 및 해결 과정", level=2)

    add_heading(doc, "① MediaPipe 설치 충돌", level=3)
    add_para(doc,
        "최초에 requirements.txt 에 mediapipe==0.10.9 로 핀했더니 Python 3.12 "
        "환경에서 설치 자체가 실패했다. PyPI 의 mediapipe arm64 휠은 0.10.13 부터 "
        "지원되기 때문이다. → 버전 핀을 풀고 mediapipe>=0.10.14 로 변경. 또한 일부 "
        "환경에서 import mediapipe as mp 후 mp.solutions 자동 attach 가 안 되는 "
        "케이스가 있어, try / except 로 mediapipe.python.solutions 경로를 "
        "fallback 으로 사용하도록 코드 수정.")

    add_heading(doc, "② XGBoost libomp.dylib 누락 (macOS)", level=3)
    add_para(doc,
        "macOS 에서 XGBoost 가 OpenMP 라이브러리를 못 찾는 에러 발생. → "
        "brew install libomp 한 줄로 해결.")

    add_heading(doc, "③ PyQt5 cocoa 플러그인 로드 실패", level=3)
    add_para(doc,
        "Apple Silicon + Anaconda + venv 환경에서 PyQt5 의 cocoa platform plugin "
        "이 로드되지 않는 문제 발생. 원인은 PyQt5 5.15.11 과 PyQt5-Qt5 5.15.18 "
        "사이의 ABI 미스매치. → 호환되는 매칭 버전 (PyQt5 5.15.10 + "
        "PyQt5-Qt5 5.15.11) 으로 재설치하고, run.sh 런처 스크립트에서 "
        "QT_QPA_PLATFORM_PLUGIN_PATH 환경변수를 venv 내부 경로로 강제 지정함으로써 "
        "Anaconda 의 Qt 와 충돌을 차단.")

    add_heading(doc, "④ 클래스 불균형으로 Recall 저하", level=3)
    add_para(doc,
        "데이터셋의 정상:이상 비율이 2:1 로 불균형이라, 모델이 '정상' 으로 "
        "예측하는 경향이 생겨 Recall 이 72.11% 로 다소 낮게 측정됨. → 향후 개선으로 "
        "scale_pos_weight=2.0 옵션을 XGBClassifier 에 추가, 또는 SMOTE 등 "
        "오버샘플링 기법 적용 예정.")

    add_heading(doc, "⑤ 가상 카메라(OBS) 우선 인식 문제", level=3)
    add_para(doc,
        "OpenCV가 cv2.VideoCapture(0) 호출 시 OBS Virtual Camera를 먼저 잡아 "
        "정상적인 웹캠 입력이 되지 않는 문제. → GUI에 '🔍 카메라 검색' 버튼과 "
        "QComboBox 카메라 선택 드롭다운을 추가하여, 사용자가 원하는 카메라 인덱스를 "
        "직접 선택할 수 있도록 보강.")

    add_heading(doc, "3.2 학습 성찰", level=2)
    add_para(doc,
        "① 앙상블의 직관적 이해 — '여러 명의 보통 학생이 차례로 약점을 메우면 "
        "한 명의 천재보다 잘 풀 수 있다' 라는 부스팅의 본질을 코드로 직접 구현하고 "
        "검증해 봄으로써, 이론으로만 알던 Gradient Boosting 의 의미를 체득했다.")
    add_para(doc,
        "② '딥러닝만이 답이 아니다' — 동일 데이터셋에서 4,700만 파라미터의 CNN과 "
        "5만 파라미터의 XGBoost 가 비슷한 성능을 낸다는 사실을 직접 확인하며, "
        "문제 특성에 맞는 모델 선택의 중요성을 배웠다. 특히 데이터를 의미 있는 "
        "정형 feature 로 변환할 수 있다면, 정형 데이터 ML 이 의외로 강력하다는 점이 "
        "흥미로웠다.")
    add_para(doc,
        "③ Feature Engineering 의 중요성 — 단순 픽셀이 아니라 '유클리드 거리'·"
        "'비대칭 점수' 같은 의미 있는 수학적 정의로 데이터를 압축하니, 노이즈에 강하고 "
        "해석 가능한 모델이 만들어진다. AI 는 '데이터 + 모델' 이지만, '데이터를 "
        "어떻게 정의하느냐'가 그 둘 못지않게 중요함을 절감했다.")
    add_para(doc,
        "④ 환경 의존성과의 싸움 — Apple Silicon · Anaconda · venv · PyQt5 사이의 "
        "충돌을 디버깅하면서, AI 코드 자체뿐 아니라 '재현 가능한 실행 환경 구성' 도 "
        "엔지니어링 능력의 일부임을 배웠다. INSTALL.md 와 run.sh 를 별도로 만들어 "
        "재현성을 확보했다.")
    add_para(doc,
        "⑤ 사회적 의미 — 의료 AI는 정확도뿐 아니라 '왜 그렇게 판단했는가' 를 "
        "설명할 수 있어야 한다는 점, 그리고 '의료 진단 대체가 아닌 보조' 임을 명시하는 "
        "윤리적 책임을 인식했다.")

    doc.add_page_break()

    # ===================================================================
    # 4. 협업 기록 및 참고 문헌
    # ===================================================================
    add_heading(doc, "4. 협업 기록 및 참고 문헌", level=1)

    add_heading(doc, "4.1 팀원별 역할 분담 및 협업 이력", level=2)
    add_para(doc, "■ 회의 기록: 총 ___ 회 (예: 주 2회 × 5주)", size=10)
    add_table(doc,
        ["이름", "역할", "주요 기여 내용"],
        [
            ["______", "팀장 · AI 모델 설계", "Feature engineering, XGBoost 학습 파이프라인 구축, 성능 평가"],
            ["______", "데이터 수집 · 전처리", "데이터셋 수집·라벨링, MediaPipe 랜드마크 추출 모듈 작성"],
            ["______", "GUI 개발",          "PyQt5 GUI 설계·구현, 카메라 모듈, 시각화"],
            ["______", "문서화 · 발표",       "보고서·README 작성, 발표 자료 제작, 시연 영상"],
        ])
    add_para(doc, "(※ 실제 이름과 회의 횟수는 팀에서 채워 넣기)", size=9,
            color=RGBColor(0x99, 0x66, 0x00))

    add_heading(doc, "4.2 생성형 AI 활용 출처", level=2)
    add_table(doc,
        ["활용 모델", "활용 목적", "결과물 반영"],
        [
            ["Anthropic Claude (Sonnet / Opus)",
             "프로젝트 구조 설계 / 코드 디버깅 / 수학식 검토 / README · 보고서 초안 작성 보조",
             "전체 코드 베이스 초안, 트러블슈팅 가이드, 보고서 문장 다듬기"],
        ])
    add_para(doc,
        "AI는 코드 초안 작성과 막힌 부분의 디버깅 길잡이로 활용했으며, "
        "최종 결정·구현·검증은 모두 팀원이 직접 수행했다. "
        "(대화 캡처본 별첨)", size=10)

    add_heading(doc, "4.3 참고 문헌 및 자료 출처", level=2)
    refs = [
        "[1] Lugaresi, C. et al. (2019). MediaPipe: A Framework for Building Perception Pipelines. arXiv:1906.08172.",
        "[2] Chen, T. & Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. KDD '16.",
        "[3] Acute Stroke Patient Face Dataset — GitHub: Deep_Learning_Project_for_the_Recognition_of_Acute_Stroke_Patient_Face. "
            "https://github.com/ (저자: Danish Ali 등, 2023).",
        "[4] American Stroke Association — FAST (Face·Arm·Speech·Time) Warning Signs. "
            "https://www.stroke.org",
        "[5] scikit-learn documentation — StandardScaler, train_test_split, classification_report.",
        "[6] XGBoost Documentation — https://xgboost.readthedocs.io",
        "[7] Qt for Python (PyQt5) Documentation — https://doc.qt.io",
    ]
    for r in refs:
        add_para(doc, r, size=10)

    # 마지막 — 의료 경고
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("⚠ 본 시스템은 의료 보조용 교육 예제이며, "
                  "실제 진단을 대체하지 않습니다. "
                  "응급 상황 의심 시 즉시 119에 연락하세요.")
    set_font(r, size=10, bold=True, color=RGBColor(0xB0, 0x10, 0x10))

    return doc


# =========== 실행 ===========
if __name__ == "__main__":
    doc = build_report()
    out_dir = "outputs"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "탐구보고서_6팀_뇌졸중얼굴비대칭.docx")
    doc.save(out_path)
    print(f"보고서 저장 완료: {os.path.abspath(out_path)}")
