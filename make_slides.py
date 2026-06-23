"""
make_slides.py
발표용 PDF 슬라이드 자동 생성 스크립트
실행:  python make_slides.py
출력:  outputs/발표자료_6팀_뇌졸중얼굴비대칭.pdf

각 슬라이드 구성:
  - 큰 제목
  - 핵심 내용 (글머리표 / 표 / 이미지)
  - 하단: "발표 멘트 가이드" (그대로 읽으면 됨)
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib import patches
from matplotlib.patches import FancyBboxPatch
import matplotlib.image as mpimg

# ─── 폰트 설정 (macOS 한글) ────────────────────────────────
plt.rcParams["font.family"] = "AppleGothic"
plt.rcParams["axes.unicode_minus"] = False

# ─── 슬라이드 크기 (16:9 비율) ──────────────────────────────
SLIDE_W, SLIDE_H = 16, 9

# 색상 팔레트
NAVY   = "#1F3A68"
RED    = "#B00020"
GREEN  = "#1B873B"
GRAY   = "#555555"
LIGHT  = "#F2F4F8"
ACCENT = "#FFB300"


def new_slide(title, subtitle=None, footer_note=""):
    """새 슬라이드 figure 생성 — 공통 레이아웃."""
    fig = plt.figure(figsize=(SLIDE_W, SLIDE_H), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, SLIDE_W)
    ax.set_ylim(0, SLIDE_H)
    ax.axis("off")

    # 상단 네이비 띠
    ax.add_patch(patches.Rectangle((0, SLIDE_H - 1.2), SLIDE_W, 1.2,
                                   facecolor=NAVY, edgecolor="none"))
    ax.text(0.6, SLIDE_H - 0.55, title,
            fontsize=28, fontweight="bold", color="white",
            va="center", ha="left")
    if subtitle:
        ax.text(SLIDE_W - 0.6, SLIDE_H - 0.55, subtitle,
                fontsize=14, color="#cccccc",
                va="center", ha="right", style="italic")

    return fig, ax


def add_bullets(ax, items, x=1.0, y_start=7.0, line_h=0.7,
                fontsize=18, color="black", bullet="• "):
    for i, item in enumerate(items):
        ax.text(x, y_start - i * line_h, bullet + item,
                fontsize=fontsize, color=color,
                va="top", ha="left", wrap=True)


def add_box(ax, x, y, w, h, text, color=NAVY, fc="white",
            fontsize=14, fontcolor="black", bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                               boxstyle="round,pad=0.08",
                               linewidth=2, edgecolor=color, facecolor=fc))
    ax.text(x + w / 2, y + h / 2, text,
            fontsize=fontsize, ha="center", va="center",
            color=fontcolor, fontweight="bold" if bold else "normal")


def page_number(ax, n, total):
    ax.text(SLIDE_W - 0.4, 0.3, f"{n} / {total}",
            fontsize=10, color=GRAY, va="center", ha="right")


# ════════════════════════════════════════════════════════════
# 슬라이드 정의
# ════════════════════════════════════════════════════════════
def slide_01_cover(pdf, n, total):
    """표지"""
    fig = plt.figure(figsize=(SLIDE_W, SLIDE_H), facecolor=NAVY)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, SLIDE_W); ax.set_ylim(0, SLIDE_H); ax.axis("off")
    # 큰 제목
    ax.text(SLIDE_W / 2, 5.7, "뇌졸중 분석을 통한",
            fontsize=40, color="white", ha="center", va="center")
    ax.text(SLIDE_W / 2, 4.5, "얼굴 비대칭 판단 시스템",
            fontsize=46, fontweight="bold", color=ACCENT,
            ha="center", va="center")
    ax.text(SLIDE_W / 2, 3.3, "─  배깅·부스팅 앙상블 (XGBoost)  ─",
            fontsize=18, color="#cccccc", ha="center", va="center",
            style="italic")
    ax.text(SLIDE_W / 2, 1.8, "6팀",
            fontsize=24, fontweight="bold", color="white", ha="center")
    ax.text(SLIDE_W / 2, 1.0, "부산소프트웨어마이스터고등학교 · AI 탐구 프로젝트",
            fontsize=13, color="#dddddd", ha="center", va="center")
    pdf.savefig(fig); plt.close(fig)


def slide_02_problem(pdf, n, total):
    fig, ax = new_slide(
        "1.  왜 이 문제를 골랐는가?",
        "뇌졸중과 골든타임",
        "여러분, 뇌졸중은 3시간 안에 치료를 시작하지 않으면 "
        "평생 후유증이 남을 수 있는 응급 질환입니다. "
        "그런데 일반인은 뇌졸중 초기 증상을 알아보기 어렵죠. "
        "그래서 우리는 카메라만으로 자동 판별이 가능한 시스템을 만들기로 했습니다.")
    add_bullets(ax, [
        "뇌졸중은 국내 사망 원인 4위 · 후유증 1위",
        "골든타임 3시간 — 빠른 발견이 곧 생존",
        "의료계가 쓰는 FAST 검사:",
        "      F(Face) · A(Arm) · S(Speech) · T(Time)",
        "그러나 일반인은 '얼굴 비대칭'을 객관적으로 판단하기 어려움",
        "→ AI 로 자동 판별이 가능하다면?",
    ], x=1.0, y_start=7.3, line_h=0.85, fontsize=20)
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_03_goal(pdf, n, total):
    fig, ax = new_slide(
        "2.  프로젝트 목표",
        "무엇을 만들었나",
        "우리 시스템의 목표는 세 가지입니다. 첫째, 카메라 한 대로 실시간 자동 판별. "
        "둘째, 무거운 딥러닝 없이 일반 노트북에서도 돌아갈 만큼 가벼울 것. "
        "셋째, 왜 그렇게 판단했는지 설명할 수 있을 것 — 즉 해석 가능해야 한다는 거죠.")
    add_box(ax, 1.0, 4.6, 4.5, 2.5,
            "① 실시간 자동 판별\n\n카메라 → AI → 즉시 결과",
            color=NAVY, fontsize=16, bold=True)
    add_box(ax, 5.75, 4.6, 4.5, 2.5,
            "② 경량 · 고속\n\nGPU 없이 노트북에서 동작",
            color=GREEN, fontsize=16, bold=True)
    add_box(ax, 10.5, 4.6, 4.5, 2.5,
            "③ 해석 가능\n\n왜 그렇게 판단했는지 설명",
            color=RED, fontsize=16, bold=True)
    ax.text(SLIDE_W / 2, 3.5,
            "▶  의료 보조 도구로 활용 가능한 \"실용적 AI\" 를 지향",
            fontsize=18, ha="center", color=NAVY, fontweight="bold")
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_04_pipeline(pdf, n, total):
    fig, ax = new_slide(
        "3.  시스템 전체 구조 (파이프라인)",
        "한눈에 보는 처리 흐름",
        "전체 파이프라인은 5단계입니다. 카메라로 얼굴을 받으면 "
        "MediaPipe 가 468개 점을 찍고, 그 점들로 11가지 비대칭 수치를 계산해서 "
        "XGBoost 가 정상인지 이상인지 판별해 GUI 에 출력합니다.")
    steps = [
        ("STEP 1\n\n카메라 / 이미지", NAVY),
        ("STEP 2\n\nMediaPipe\nFaceMesh\n(468 랜드마크)", "#4C72B0"),
        ("STEP 3\n\nFeature Engineering\n(비대칭 11종)", GREEN),
        ("STEP 4\n\nXGBoost Boosting\n(이상 / 정상)", RED),
        ("STEP 5\n\nPyQt5 GUI\n(실시간 결과)", ACCENT),
    ]
    x0, y0, w, h, gap = 0.5, 4.0, 2.7, 2.4, 0.4
    for i, (label, c) in enumerate(steps):
        x = x0 + i * (w + gap)
        add_box(ax, x, y0, w, h, label, color=c,
                fontsize=12, fontcolor=c, bold=True)
        if i < len(steps) - 1:
            ax.annotate("", xy=(x + w + gap - 0.05, y0 + h / 2),
                        xytext=(x + w + 0.05, y0 + h / 2),
                        arrowprops=dict(arrowstyle="->", color=GRAY, lw=2))
    ax.text(SLIDE_W / 2, 2.8,
            "사진 → 좌표 → 수치 → 판별 → 화면",
            fontsize=17, ha="center", color=NAVY, style="italic")
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_05_mediapipe(pdf, n, total):
    fig, ax = new_slide(
        "4.  핵심 기술 ①  MediaPipe FaceMesh",
        "얼굴에 점 찍기",
        "MediaPipe 는 구글이 공개한 사전학습 AI 입니다. "
        "얼굴 사진을 넣으면 눈·코·입·턱 등 468개의 좌표를 1초도 안 돼서 찍어줘요. "
        "우리는 이 중 핵심 15개 점만 사용합니다.")
    add_bullets(ax, [
        "Google 이 공개한 사전 학습 얼굴 분석 AI",
        "한 장의 얼굴 사진 → 468개 (x, y) 좌표 자동 추출",
        "본 시스템에서 사용한 핵심 15점:",
        "    입꼬리(좌/우)·눈 외곽/내곽·눈 위/아래",
        "    코끝·미간·턱끝·광대(좌/우)",
        "장점:  실시간 (수십 FPS) · 가벼움 · 무료",
    ], x=1.0, y_start=7.3, line_h=0.85, fontsize=18)
    # 우측 일러스트 박스
    add_box(ax, 10.8, 2.5, 4.5, 4.7,
            "얼굴 좌표 예시\n\n· 눈 위 / 아래\n· 입꼬리 좌 / 우\n· 코끝 · 미간\n· 광대 좌 / 우\n· 턱 끝",
            color="#4C72B0", fontsize=14, fontcolor=NAVY, bold=False)
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_06_math(pdf, n, total):
    fig, ax = new_slide(
        "5.  핵심 기술 ②  좌우 비대칭 계산",
        "수학으로 정량화하기",
        "좌표만 갖고 있으면 비대칭 정도를 수치로 계산할 수 있습니다. "
        "두 점 사이 거리는 피타고라스로 구하고, 좌우 차이는 0에서 1 사이로 정규화한 비대칭 점수로 표현합니다.")
    ax.text(1.0, 7.2, "■ 유클리드 거리 (피타고라스)",
            fontsize=20, fontweight="bold", color=NAVY)
    add_box(ax, 1.0, 5.6, 7.5, 1.2,
            r"$d(p,\,q)\,=\,\sqrt{(p_x - q_x)^2 + (p_y - q_y)^2}$",
            color=NAVY, fontsize=22, fc=LIGHT)
    ax.text(1.0, 5.0, "두 점 사이 직선 거리 — 눈 크기·입꼬리 거리 등을 측정",
            fontsize=14, color=GRAY)

    ax.text(1.0, 4.0, "■ 비대칭 점수 (Asymmetry Score)",
            fontsize=20, fontweight="bold", color=NAVY)
    add_box(ax, 1.0, 2.4, 7.5, 1.2,
            r"$asym(a,\,b)\,=\,\dfrac{|a - b|}{|a| + |b| + \varepsilon}$",
            color=RED, fontsize=22, fc=LIGHT)
    ax.text(1.0, 1.8, "0 = 완전 대칭  /  1 = 완전 비대칭",
            fontsize=14, color=GRAY)

    # 우측: 11개 feature 리스트
    add_box(ax, 9.5, 1.5, 5.8, 5.8,
            "총 11개 비대칭 Feature\n"
            "─────────────\n"
            "• 입꼬리 높이차 (mouth_h_diff)\n"
            "• 좌우 입꼬리 거리비율\n"
            "• 눈 크기 차이·비대칭\n"
            "• 얼굴 기울기 (face_tilt)\n"
            "• 광대 좌우 비대칭\n"
            "• 종합 비대칭 점수",
            color=GREEN, fontsize=14, fontcolor=NAVY)
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_07_xgboost(pdf, n, total):
    fig, ax = new_slide(
        "6.  핵심 기술 ③  XGBoost — 부스팅 앙상블",
        "약한 모델을 모아 강한 모델로",
        "XGBoost 는 부스팅 방식의 앙상블입니다. "
        "쉽게 말해 시험을 보고 → 틀린 문제만 다시 공부 → 또 시험 → 또 틀린 거 공부, "
        "이걸 200번 반복해서 점점 똑똑해지는 방식이에요.")
    add_bullets(ax, [
        "앙상블(Ensemble) = 여러 모델을 합쳐서 더 정확하게",
        "부스팅(Boosting) = 모델들을 \"순차적으로\" 학습",
        "       이전 모델이 \"틀린 샘플\" 에 다음 모델이 집중",
        "결정트리 200개를 차례로 쌓아 점진적으로 정확도 ↑",
    ], x=1.0, y_start=7.2, line_h=0.8, fontsize=18)

    # 수식 박스
    add_box(ax, 1.0, 2.8, 7.0, 1.3,
            r"$F_m(x)\,=\,F_{m-1}(x)\,+\,\gamma_m \cdot f_m(x)$",
            color=NAVY, fontsize=22, fc=LIGHT)
    ax.text(1.0, 2.3,
            "지금까지의 모델  +  새 트리(이전 오차 보정)",
            fontsize=14, color=GRAY)
    ax.text(1.0, 1.6,
            "▶  Gradient Boosting + 정규화로 과적합까지 막은 \"고성능 부스팅\"",
            fontsize=15, color=RED, fontweight="bold")

    # 우측 비유 박스
    add_box(ax, 9.5, 1.5, 5.8, 5.8,
            "[ 비유 ]\n\n"
            "1차 모의고사 → 30점\n"
            "↓ 틀린 문제 공부\n"
            "2차 → 50점\n"
            "↓ 또 틀린 거 공부\n"
            "3차 → 70점\n"
            "... 200번 반복 → 90점+",
            color=ACCENT, fontsize=15, fontcolor=NAVY)
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_08_bag_boost(pdf, n, total):
    fig, ax = new_slide(
        "7.  배깅 vs 부스팅 — 왜 부스팅을 골랐나",
        "유형A 핵심 비교",
        "앙상블에는 크게 배깅과 부스팅이 있는데, "
        "우리는 정확도가 더 높고 정형 데이터에 강한 부스팅을 선택했습니다. "
        "유형A 의 정의 \"두 방식의 비교 분석\" 도 이 슬라이드로 충족합니다.")
    # 표 그리기
    cols = ["구분", "Bagging (Random Forest)", "Boosting (XGBoost · 본 시스템)"]
    rows = [
        ["학습 방식", "트리들이 병렬로 독립 학습", "트리들이 순차로 학습"],
        ["데이터 사용", "각자 랜덤 샘플로", "이전 모델이 틀린 샘플에 집중"],
        ["최종 예측", "평균 / 다수결 투표", "트리들의 가중합"],
        ["장점", "안정적 · 과적합 적음", "정확도 높음 · 빠른 수렴"],
    ]
    # 헤더
    x_start = 0.5
    col_w = [2.6, 5.6, 6.6]
    y_top = 7.4; row_h = 0.9
    # 헤더 박스
    x = x_start
    for i, h in enumerate(cols):
        col = NAVY if i == 0 else ("#4C72B0" if i == 1 else RED)
        ax.add_patch(patches.Rectangle((x, y_top - row_h), col_w[i], row_h,
                                       facecolor=col))
        ax.text(x + col_w[i] / 2, y_top - row_h / 2, h,
                color="white", fontsize=15, fontweight="bold",
                ha="center", va="center")
        x += col_w[i]
    # 행
    for ri, row in enumerate(rows):
        y = y_top - row_h * (ri + 2)
        fc = LIGHT if ri % 2 == 0 else "white"
        x = x_start
        for ci, val in enumerate(row):
            ax.add_patch(patches.Rectangle((x, y), col_w[ci], row_h,
                                           facecolor=fc, edgecolor="#cccccc"))
            ax.text(x + col_w[ci] / 2, y + row_h / 2, val,
                    fontsize=14, ha="center", va="center", color="black",
                    fontweight=("bold" if ci == 2 else "normal"))
            x += col_w[ci]
    ax.text(SLIDE_W / 2, 1.7,
            "▶  정형 데이터의 11개 feature 에서 정확도가 더 중요 → 부스팅 채택",
            fontsize=16, ha="center", color=RED, fontweight="bold")
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_09_dataset(pdf, n, total):
    fig, ax = new_slide(
        "8.  데이터셋",
        "Acute Stroke Patient Face Dataset",
        "데이터는 GitHub 공개 데이터셋을 사용했습니다. "
        "정상 얼굴 2,521장, 뇌졸중 환자 얼굴 1,259장으로 총 약 3,800장. "
        "여기에 MediaPipe 를 돌려 11개 feature 를 자동으로 추출했고, 검출 성공률은 99.4% 였습니다.")
    add_bullets(ax, [
        "출처:  GitHub - Deep_Learning_Project_for_the_Recognition_of_Acute_Stroke_Patient_Face",
        "총 3,780 장 (256×256 RGB)",
    ], x=1.0, y_start=7.4, line_h=0.7, fontsize=17)
    # 데이터 박스
    add_box(ax, 1.0, 3.5, 6.5, 2.5,
            "정상 (normal)\n\n2,521 장\n(label = 0)",
            color=GREEN, fontsize=20, fontcolor=GREEN, bold=True)
    add_box(ax, 8.0, 3.5, 6.5, 2.5,
            "이상 (abnormal)\n\n1,259 장\n(label = 1)",
            color=RED, fontsize=20, fontcolor=RED, bold=True)
    ax.text(SLIDE_W / 2, 2.7,
            "MediaPipe 얼굴 검출 성공률  99.4%  →  최종 학습 샘플 3,756장",
            fontsize=16, ha="center", color=NAVY, fontweight="bold")
    ax.text(SLIDE_W / 2, 2.0,
            "Train / Test = 80% / 20%  (StandardScaler 정규화, stratify=y)",
            fontsize=14, ha="center", color=GRAY, style="italic")
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def _code_block(ax, x, y, w, h, code, fontsize=12, title=""):
    """다크 테마 코드 박스."""
    ax.add_patch(patches.Rectangle((x, y), w, h,
                                   facecolor="#1e1e2e",
                                   edgecolor="#444466", linewidth=1.5))
    if title:
        ax.add_patch(patches.Rectangle((x, y + h - 0.45), w, 0.45,
                                       facecolor="#2d2d44",
                                       edgecolor="none"))
        ax.text(x + 0.25, y + h - 0.225, title,
                fontsize=11, color="#cccccc", style="italic",
                va="center", ha="left")
        code_y = y + h - 0.55
    else:
        code_y = y + h - 0.2
    ax.text(x + 0.25, code_y, code,
            fontsize=fontsize, family="monospace",
            color="#e6e6f0", va="top", ha="left")


def slide_code_feature(pdf, n, total):
    fig, ax = new_slide(
        "구현 코드  Feature 계산",
        "src/feature_engineering.py",
    )
    ax.text(1.0, 7.1,
            "얼굴 좌표 → 좌우 비대칭 11개 수치로 변환하는 핵심 함수",
            fontsize=14, color=NAVY)

    code = (
"def compute_features(coords):\n"
"    p = lambda name: coords[KEY_LANDMARKS[name]]\n"
"\n"
"    # [1] face size for normalization\n"
"    face_width  = euclidean(p('cheek_left'),  p('cheek_right'))\n"
"    face_height = euclidean(p('nose_top'),    p('chin'))\n"
"\n"
"    # [2] mouth corner height diff  (drooping mouth corner)\n"
"    mouth_h_diff = abs(p('mouth_left')[1] - p('mouth_right')[1]) \\\n"
"                  / face_height\n"
"\n"
"    # [3] eye-size asymmetry  (euclidean distance L vs R)\n"
"    eye_l = euclidean(p('eye_left_top'),  p('eye_left_bottom'))\n"
"    eye_r = euclidean(p('eye_right_top'), p('eye_right_bottom'))\n"
"    eye_size_asym = abs(eye_l - eye_r) / (eye_l + eye_r + EPS)\n"
"\n"
"    # [4] face tilt  (angle between the eyes)\n"
"    face_tilt = abs(np.arctan2(eye_r[1] - eye_l[1],\n"
"                               eye_r[0] - eye_l[0]))\n"
"\n"
"    return { 'mouth_h_diff': mouth_h_diff,\n"
"             'eye_size_asym': eye_size_asym,\n"
"             'face_tilt': face_tilt,  ... }   # 11 features total"
    )
    _code_block(ax, 0.5, 1.1, 15.0, 5.7, code, fontsize=11.5,
                title="feature_engineering.py")
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_code_xgboost(pdf, n, total):
    fig, ax = new_slide(
        "구현 코드  XGBoost 부스팅 학습",
        "src/train.py — 핵심 로직",
    )
    ax.text(1.0, 7.1,
            "데이터 분할 → 정규화 → 부스팅 200개 트리 순차 학습",
            fontsize=14, color=NAVY)

    code = (
"from xgboost import XGBClassifier\n"
"from sklearn.model_selection import train_test_split\n"
"from sklearn.preprocessing  import StandardScaler\n"
"\n"
"# [1] split train / test  (80:20, stratified by label)\n"
"X_train, X_test, y_train, y_test = train_test_split(\n"
"    X, y, test_size=0.2, random_state=42, stratify=y)\n"
"\n"
"# [2] standardize features (mean=0, std=1)\n"
"scaler = StandardScaler()\n"
"X_train_s = scaler.fit_transform(X_train)\n"
"\n"
"# [3] === Define Boosting model ===\n"
"model = XGBClassifier(\n"
"    n_estimators = 200,    # stack 200 trees sequentially\n"
"    max_depth    = 4,      # each tree depth = 4  (weak learner)\n"
"    learning_rate= 0.1,    # each tree contributes 10%\n"
"    subsample    = 0.9,\n"
"    eval_metric  = 'logloss',\n"
")\n"
"\n"
"# [4] Train  -  each tree corrects previous trees' errors\n"
"model.fit(X_train_s, y_train)\n"
"\n"
"# [5] Predict probability\n"
"prob = model.predict_proba(X_test_s)[:, 1]   # P(abnormal)"
    )
    _code_block(ax, 0.5, 1.1, 15.0, 5.7, code, fontsize=11.5,
                title="train.py  (핵심 발췌)")
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_10_results(pdf, n, total):
    fig, ax = new_slide(
        "9.  실험 결과",
        "정확도 84.18%",
        "테스트 결과 정확도 84.18%, F1 점수 0.7526 을 달성했습니다. "
        "특히 의료 데이터인 만큼 \"실제 이상을 얼마나 잡아내느냐\" 인 재현율이 중요한데, "
        "72.11% 가 나왔습니다. 데이터 불균형 때문에 약간 낮게 나왔고, 향후 개선 포인트입니다.")
    # 큰 박스 4개
    metrics = [
        ("Accuracy",  "84.18 %", "전체 정확도", NAVY),
        ("Precision", "78.70 %", "이상이라 한 것 중 진짜 이상",  RED),
        ("Recall",    "72.11 %", "실제 이상 중 잡아낸 비율",     ACCENT),
        ("F1-score",  "0.7526",  "두 지표의 조화평균",          GREEN),
    ]
    x0, y0, w, h, gap = 0.7, 3.6, 3.5, 3.2, 0.25
    for i, (label, val, desc, col) in enumerate(metrics):
        x = x0 + i * (w + gap)
        ax.add_patch(FancyBboxPatch((x, y0), w, h,
                                    boxstyle="round,pad=0.1",
                                    linewidth=3, edgecolor=col, facecolor="white"))
        ax.text(x + w / 2, y0 + h - 0.5, label,
                fontsize=15, color=col, ha="center", fontweight="bold")
        ax.text(x + w / 2, y0 + h / 2, val,
                fontsize=34, color=col, ha="center", fontweight="bold")
        ax.text(x + w / 2, y0 + 0.4, desc,
                fontsize=10, color=GRAY, ha="center")
    ax.text(SLIDE_W / 2, 2.6,
            "3,756 장 학습 · 학습 시간 약 30초 · GPU 불필요",
            fontsize=16, ha="center", color=NAVY, fontweight="bold")
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_11_compare(pdf, n, total):
    fig, ax = new_slide(
        "10.  CNN 과의 비교 — 작은 모델이 이긴다",
        "44배 빠른 학습, 거의 동등한 성능",
        "기존에 공개된 CNN 모델은 86.6% 정확도였지만, 학습에 5시간이 걸리고 파라미터가 4,700만 개입니다. "
        "우리 모델은 84.18% — 단 2.4%p 차이지만, 30초만에 학습되고 파라미터는 5만 개에 불과합니다. "
        "이게 바로 \"정형 데이터 + 부스팅\" 의 힘입니다.")
    # 표
    cols = ["모델", "Accuracy", "F1", "파라미터", "학습 시간"]
    rows = [
        ["본 시스템 (XGBoost)", "84.18 %", "0.7526", "약 5만 개",  "약 30초"],
        ["기존 공개 CNN",       "86.6 %",  "0.865",  "약 4,700만",  "약 5시간"],
    ]
    x_start = 0.7
    col_w = [4.5, 2.4, 2.0, 3.0, 2.6]
    y_top = 6.7; row_h = 0.95
    x = x_start
    for i, h in enumerate(cols):
        ax.add_patch(patches.Rectangle((x, y_top - row_h), col_w[i], row_h,
                                       facecolor=NAVY))
        ax.text(x + col_w[i] / 2, y_top - row_h / 2, h,
                color="white", fontsize=14, fontweight="bold",
                ha="center", va="center")
        x += col_w[i]
    for ri, row in enumerate(rows):
        y = y_top - row_h * (ri + 2)
        fc = "#FFF3CD" if ri == 0 else "white"
        x = x_start
        for ci, val in enumerate(row):
            ax.add_patch(patches.Rectangle((x, y), col_w[ci], row_h,
                                           facecolor=fc, edgecolor="#cccccc"))
            ax.text(x + col_w[ci] / 2, y + row_h / 2, val,
                    fontsize=14, ha="center", va="center",
                    fontweight=("bold" if ri == 0 else "normal"),
                    color=RED if ri == 0 else "black")
            x += col_w[ci]
    ax.text(SLIDE_W / 2, 3.2,
            "★  성능 차이는 2.4%p → 학습 속도는 600배 빠름 → 파라미터는 940배 적음",
            fontsize=16, ha="center", color=NAVY, fontweight="bold")
    ax.text(SLIDE_W / 2, 2.3,
            "그리고 Feature Importance 로 \"왜 그렇게 판단했나\" 설명까지 가능 → 의료에 적합",
            fontsize=14, ha="center", color=GRAY, style="italic")
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def latest_file(folder, prefix=""):
    if not os.path.isdir(folder):
        return None
    files = [f for f in os.listdir(folder)
             if f.startswith(prefix) and f.endswith(".png")]
    if not files:
        return None
    files.sort(reverse=True)
    return os.path.join(folder, files[0])


def slide_12_visuals(pdf, n, total):
    fig, ax = new_slide(
        "11.  시각화 자료",
        "혼동행렬 · 특성 중요도",
        "결과를 시각화해서 살펴보겠습니다. 왼쪽 혼동행렬에서 대각선이 모델이 맞춘 부분이고, "
        "오른쪽 그래프는 어떤 비대칭 지표가 판별에 가장 큰 역할을 했는지 보여줍니다.")
    cm_path = latest_file("outputs/confusion_matrix", "cm_")
    fi_path = latest_file("outputs/feature_importance", "fi_")

    # 두 이미지 나란히
    def show_image(path, x, y, w, h, title):
        ax.text(x + w / 2, y + h + 0.2, title,
                fontsize=16, fontweight="bold", color=NAVY,
                ha="center", va="bottom")
        if path and os.path.exists(path):
            img = mpimg.imread(path)
            # axes-in-axes for image
            sub = fig.add_axes([x / SLIDE_W, y / SLIDE_H, w / SLIDE_W, h / SLIDE_H])
            sub.imshow(img)
            sub.axis("off")
        else:
            ax.add_patch(patches.Rectangle((x, y), w, h,
                                           facecolor=LIGHT, edgecolor=GRAY))
            ax.text(x + w / 2, y + h / 2, "(이미지 없음)",
                    fontsize=12, color=GRAY, ha="center", va="center")

    show_image(cm_path, 0.6, 1.5, 7.2, 5.5, "Confusion Matrix")
    show_image(fi_path, 8.4, 1.5, 6.9, 5.5, "Feature Importance")
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_13_gui(pdf, n, total):
    fig, ax = new_slide(
        "12.  GUI 시연 화면",
        "직접 만든 데스크탑 앱",
        "이제 GUI를 보여드리겠습니다. PyQt5 로 만든 데스크탑 앱이에요. "
        "웹캠 켜고 얼굴을 들이대면 실시간으로 좌우 비대칭을 측정해서 "
        "정상인지 이상인지 큰 글씨로 보여줍니다. (라이브 데모로 전환)")
    add_bullets(ax, [
        "·  웹캠 실시간 분석  (약 8 FPS)",
        "·  카메라 선택 드롭다운  (가상 카메라 회피)",
        "·  얼굴 랜드마크 실시간 시각화",
        "·  큰 결과 라벨  (정상 / 이상 의심)",
        "·  이상 의심 확률 바  (0 ~ 100%)",
        "·  사용자 데이터로 재학습 버튼",
        "·  진행 상태 로그 + 에러 메시지 박스",
        "·  최근 5프레임 이동평균으로 결과 안정화",
    ], x=1.0, y_start=7.4, line_h=0.65, fontsize=17)
    add_box(ax, 11.5, 1.7, 3.8, 5.7,
            "[ LIVE ]\n\n실제 시연은\n\n노트북 화면 전환",
            color=ACCENT, fontsize=18, fontcolor=NAVY, bold=True)
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_14_struggles(pdf, n, total):
    fig, ax = new_slide(
        "13.  시행착오 — 우리가 부딪힌 벽들",
        "그리고 어떻게 해결했나",
        "프로젝트하면서 여러 벽에 부딪혔습니다. 특히 Mac 환경에서 라이브러리 충돌이 많았는데, "
        "5가지 큰 문제를 다 해결하고 최종 시스템을 완성했습니다.")
    items = [
        ("① mediapipe 설치 충돌",
            "Python 3.12 와 안 맞음 → 버전 핀 해제 + 대체 import 경로 fallback"),
        ("② XGBoost libomp 누락 (macOS)",
            "brew install libomp 한 줄로 해결"),
        ("③ PyQt5 cocoa 플러그인 로드 실패",
            "Apple Silicon 환경의 ABI 불일치 → 매칭 버전 (5.15.10 + 5.15.11) 재설치"),
        ("④ 클래스 불균형 (정상 2 : 이상 1)",
            "Recall 이 낮게 측정 → scale_pos_weight 옵션으로 향후 개선"),
        ("⑤ OBS 가상 카메라 우선 인식",
            "GUI 에 카메라 선택 드롭다운 + 자동 검색 버튼 추가"),
    ]
    y = 7.3
    for title, body in items:
        ax.text(1.0, y, title, fontsize=17, fontweight="bold", color=RED)
        ax.text(1.0, y - 0.5, "→ " + body, fontsize=14, color=NAVY)
        y -= 1.15
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_15_limits(pdf, n, total):
    fig, ax = new_slide(
        "14.  한계점 & 향후 개선 방향",
        "여기서 끝이 아니다",
        "물론 한계도 분명합니다. 2D 좌표만 쓰기 때문에 옆모습에 약하고, "
        "한 프레임만 보기 때문에 시간 변화는 못 봅니다. 앞으로는 3D 좌표, 시계열 분석, "
        "딥러닝과의 결합 등으로 더 발전시킬 수 있을 거예요.")
    # 좌: 한계점
    add_box(ax, 0.7, 1.5, 6.8, 6.0,
            "[ 현재 한계점 ]\n"
            "─────────\n\n"
            "• 2D 좌표만 사용 — 옆얼굴/조명에 약함\n\n"
            "• 단일 프레임 분석 — 시간적 변화 못 봄\n\n"
            "• 더미가 아닌 공개 데이터지만\n"
            "      실제 임상 데이터는 아님\n\n"
            "• 정상/이상 2:1 클래스 불균형\n\n"
            "• Recall 72% — 일부 환자 놓칠 수 있음",
            color=RED, fontsize=14, fontcolor=NAVY)
    # 우: 개선
    add_box(ax, 8.1, 1.5, 7.2, 6.0,
            "[ 향후 개선 ]\n"
            "─────────\n\n"
            "• 3D 랜드마크 (z 좌표) 활용\n\n"
            "• 시계열 분석 — 평소 대비 변화량 측정\n\n"
            "• 실제 의료 데이터셋과 협업\n\n"
            "• scale_pos_weight·SMOTE 로 불균형 보정\n\n"
            "• CNN 과 앙상블해서 정확도 ↑\n\n"
            "• 모바일 앱 (TensorFlow Lite)",
            color=GREEN, fontsize=14, fontcolor=NAVY)
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_16_conclusion(pdf, n, total):
    fig, ax = new_slide(
        "15.  결론",
        "Take-aways",
        "정리하겠습니다. 우리는 무거운 딥러닝 대신 정형 feature + XGBoost 부스팅이라는 길을 택했고, "
        "거의 동등한 성능을 훨씬 가볍게 달성했습니다. AI 는 \"무조건 큰 모델\" 이 아니라 "
        "\"문제에 맞는 모델\" 을 골라야 한다는 것이 핵심 교훈입니다.")
    add_bullets(ax, [
        "·  카메라만으로 실시간 얼굴 비대칭 자동 판별 시스템 완성",
        "·  정확도 84.18% · CNN 대비 600배 빠른 학습",
        "·  Feature Importance 로 \"왜 그렇게 판단했나\" 설명 가능",
        "·  유형A (배깅 vs 부스팅) 의 모든 요건 충족",
        "·  GUI · 데이터 학습 · 시각화까지 \"완성형 제품\" 으로 구현",
    ], x=1.0, y_start=7.0, line_h=0.85, fontsize=18, color=NAVY)
    ax.text(SLIDE_W / 2, 1.7,
            "▶  AI 는 \"가장 큰 모델\" 이 아니라 \"문제에 가장 맞는 모델\"",
            fontsize=20, ha="center", color=RED, fontweight="bold")
    page_number(ax, n, total)
    pdf.savefig(fig); plt.close(fig)


def slide_17_qa(pdf, n, total):
    fig = plt.figure(figsize=(SLIDE_W, SLIDE_H), facecolor=NAVY)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, SLIDE_W); ax.set_ylim(0, SLIDE_H); ax.axis("off")
    ax.text(SLIDE_W / 2, 5.5, "감사합니다",
            fontsize=50, fontweight="bold", color="white", ha="center")
    ax.text(SLIDE_W / 2, 4.2, "Q & A",
            fontsize=42, color=ACCENT, ha="center", fontweight="bold")
    ax.text(SLIDE_W / 2, 2.6,
            "※  본 시스템은 의료 보조용 교육 예제이며 실제 진단을 대체하지 않습니다.\n"
            "응급 상황 의심 시 즉시 119 에 연락하세요.",
            fontsize=12, color="#dddddd", ha="center", style="italic")
    ax.text(SLIDE_W / 2, 1.0, "6팀  ·  뇌졸중 얼굴 비대칭 판단 시스템",
            fontsize=13, color="#aaaaaa", ha="center")
    pdf.savefig(fig); plt.close(fig)


# ════════════════════════════════════════════════════════════
def main():
    out_dir = "outputs"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "발표자료_6팀_뇌졸중얼굴비대칭.pdf")

    slides = [
        slide_01_cover, slide_02_problem, slide_03_goal,
        slide_04_pipeline, slide_05_mediapipe, slide_06_math,
        slide_07_xgboost, slide_08_bag_boost, slide_09_dataset,
        slide_code_feature, slide_code_xgboost,   # ← 구현 코드 2장 추가
        slide_10_results, slide_11_compare, slide_12_visuals,
        slide_13_gui, slide_14_struggles, slide_15_limits,
        slide_16_conclusion, slide_17_qa,
    ]

    total = len(slides)
    with PdfPages(out_path) as pdf:
        for i, slide_fn in enumerate(slides, start=1):
            slide_fn(pdf, i, total)
            print(f"  슬라이드 {i}/{total} 생성")
    print(f"\n발표자료 PDF 저장 완료: {os.path.abspath(out_path)}")
    print(f"총 {total} 슬라이드")


if __name__ == "__main__":
    main()
