# 얼굴 비대칭 분석 기반 응급 이상 징후 탐지 시스템

> 고등학교 AI 프로젝트 — 얼굴 좌우 비대칭을 분석해 정상/이상 징후 의심 여부를
> 자동으로 분류하는 PyQt5 기반 GUI 프로그램.

> ⚠ **의료 경고**
> 이 시스템은 의료 보조용 예제이며 실제 진단을 대체하지 않습니다.
> 학습용으로만 사용하고, 실제 응급 상황에서는 반드시 119에 연락하세요.

---

## 1. 프로젝트 설명

뇌졸중과 같은 일부 응급 질환은 초기에 **얼굴의 좌우 비대칭**(한쪽 입꼬리 처짐,
한쪽 눈 닫힘, 얼굴 기울어짐 등)으로 나타나는 것이 알려져 있다.
이 프로젝트는 다음을 목표로 한다.

1. **MediaPipe FaceMesh** 로 얼굴에서 468개의 랜드마크를 추출
2. 좌우 비대칭과 관련된 수치적 **feature** 를 계산
3. **XGBoost** 분류기로 *정상 vs 이상 의심* 을 학습/예측
4. 사용자가 쉽게 쓸 수 있는 **PyQt5 GUI** 제공

---

## 2. 프로젝트 구조

```
stroke-ai-gui/
├── data/
│   ├── raw/             # 원본 이미지 (예: data/raw/normal/, data/raw/abnormal/)
│   └── processed/       # features.csv 등 가공 데이터
├── models/              # 학습된 XGBoost 모델 (xgb_model.joblib, scaler.joblib)
├── outputs/
│   ├── confusion_matrix/  # 혼동행렬 PNG 자동 저장
│   ├── feature_importance/# 특성 중요도 PNG 자동 저장
│   ├── landmarks/         # 분석된 얼굴 랜드마크 시각화 이미지
│   └── logs/              # 실행 로그
├── src/
│   ├── gui.py             # PyQt5 GUI 메인
│   ├── extract_landmarks.py
│   ├── feature_engineering.py
│   ├── train.py           # XGBoost 학습 스크립트
│   ├── predict.py         # 단일 이미지 예측
│   └── utils.py           # 공통 경로/로그 유틸
├── requirements.txt
└── README.md
```

### 실제 이미지 폴더 구조 예시 (선택)

직접 모은 데이터를 학습에 쓰고 싶다면, `data/raw/` 아래에 다음과 같이 둔다.

```
data/raw/
├── normal/
│   ├── 001.jpg
│   ├── 002.jpg
│   └── ...
└── abnormal/
    ├── 001.jpg
    ├── 002.jpg
    └── ...
```

> 이미지가 없어도 괜찮다. `train.py` 가 자동으로 **더미 데이터** 를 생성해서
> 모델을 학습한다. (학습 버튼 한 번이면 끝)

---

## 3. 설치 방법

> 📘 **자세한 가상환경 설치 가이드는 [INSTALL.md](INSTALL.md) 를 참고하세요.**
> mediapipe 설치 문제가 있다면 가상환경으로 새로 만드는 것을 강력 추천.

### 권장 환경
- Python **3.10**
- macOS / Windows / Linux

### 가상환경 만들기 (선택이지만 권장)

```bash
# 프로젝트 폴더로 이동
cd stroke-ai-gui

# 가상환경 생성
python3.10 -m venv .venv

# 활성화 (macOS / Linux)
source .venv/bin/activate

# 활성화 (Windows)
.venv\Scripts\activate
```

### 의존성 설치

```bash
pip install -r requirements.txt
```

---

## 4. 실행 방법

```bash
python src/gui.py
```

처음 실행할 때 모델이 없으면 **자동으로 더미 데이터로 학습** 한 뒤 GUI가 켜진다.
이후에는 `models/xgb_model.joblib` 가 자동 로드된다.

GUI 안의 **🧠 모델 학습** 버튼으로 언제든 다시 학습할 수 있다.

### CLI로 단일 이미지 예측

```bash
python src/predict.py path/to/face.jpg
```

### CLI로 모델 학습

```bash
# 더미 데이터로 학습 (모델 빠르게 만들기)
python src/train.py

# 직접 모은 이미지로 학습
#  → data/raw/normal/ 와 data/raw/abnormal/ 에 이미지를 넣은 뒤:
python src/train.py --from-images
```

---

## 5. GUI 사용 방법

GUI는 웹캠 한 화면에 결과만 크게 보여주는 단순 구성이다.

| 버튼 | 설명 |
| --- | --- |
| 🎥 **웹캠 시작** | 노트북 카메라를 켜고 실시간 분석 (약 8 FPS) |
| ⏹ **중지** | 실시간 분석 종료 |
| 📂 **데이터로 학습** | `data/raw/normal/` 와 `data/raw/abnormal/` 의 이미지로 모델 재학습 |

화면 중앙에 웹캠 + FaceMesh 랜드마크가 보이고,
아래에 **"✓ 정상" / "⚠ 이상 징후 의심"** 결과와 이상 의심 확률 바가 표시된다.
짧은 이동평균(최근 5프레임)으로 결과가 튀지 않게 안정화되어 있다.

---

## 6. AI 모델 설명 (XGBoost)

### Boosting 의 핵심 아이디어

Boosting 은 **약한 모델(weak learner)** 을 여러 개 차례대로 학습시켜
**강한 모델(strong learner)** 을 만드는 앙상블 기법이다.
- 처음엔 모든 샘플에 같은 가중치를 주고 결정트리(약한 모델) 하나를 학습한다.
- 그 모델이 **틀린 샘플** 의 가중치를 키우고, 다음 트리는 그 어려운 샘플에 더
  집중해서 학습한다.
- 이 과정을 **n_estimators** 만큼 반복해, 트리 \(f_1, f_2, \dots, f_n\) 들의
  가중합으로 최종 예측을 낸다.

수식으로 쓰면:

```
F_m(x) = F_{m-1}(x) + γ_m * f_m(x)
```

XGBoost 는 여기에 **Gradient Boosting** 방식을 적용해, 매 단계에서 손실함수의
기울기(gradient) 방향으로 트리를 추가한다. 또한 정규화 항 \(\Omega(f)\) 을
넣어 과적합을 줄인다:

```
Obj = Σ L(y_i, ŷ_i) + Σ Ω(f_k)
```

이 프로젝트에서는 `XGBClassifier(n_estimators=200, max_depth=4,
learning_rate=0.1)` 를 사용한다.

---

## 7. 얼굴 비대칭 계산 원리

### 7-1. 유클리드 거리

두 점 \(p = (p_x, p_y)\), \(q = (q_x, q_y)\) 사이의 직선 거리:

```
d(p, q) = sqrt((p_x - q_x)^2 + (p_y - q_y)^2)
```

이 거리는 **눈 크기**(눈 위/아래 점 사이 거리)나
**입꼬리 ↔ 코 거리** 등을 픽셀 단위로 측정하는 데 쓰인다.

### 7-2. 비대칭 점수 (asymmetry score)

좌우 두 측정값 \(a, b\) 의 차이를 [0, 1] 사이로 정규화한 값:

```
asym(a, b) = |a - b| / (|a| + |b| + ε)
```

- 0 에 가까우면 좌우가 거의 같음 → 대칭
- 1 에 가까우면 한쪽이 훨씬 큼 → 비대칭

### 7-3. 사용한 feature 들

| feature | 설명 |
| --- | --- |
| `mouth_h_diff` | 좌/우 입꼬리의 **세로(y) 좌표 차이** (얼굴 높이로 정규화). 한쪽 입꼬리가 처졌는지 본다. |
| `eye_size_diff` | 좌/우 눈의 **세로 길이 차이** |
| `eye_size_asym` | 좌/우 눈 크기의 **비대칭 점수** |
| `face_tilt` | 양쪽 눈을 잇는 선과 수평선이 이루는 **각도(rad)** — 얼굴이 기울었는가 |
| `mouth_lr_ratio` | 코 ↔ 좌입꼬리 / 코 ↔ 우입꼬리 거리의 **비율** |
| `mouth_lr_asym` | 위 두 거리의 **비대칭 점수** |
| `cheek_lr_ratio` | 코 ↔ 좌광대 / 코 ↔ 우광대 거리의 **비율** |
| `cheek_lr_asym` | 위 두 거리의 **비대칭 점수** |
| `face_width` | 광대뼈 좌-우 거리 (얼굴 크기 정규화용) |
| `face_height` | 미간 ↔ 턱 끝 거리 |
| `overall_asymmetry` | 위 비대칭 점수들의 **평균** |

---

## 8. 출력 예시

```
[INFO] 얼굴 검출 성공
[INFO] 랜드마크 추출 완료
[RESULT] 이상 징후 의심 확률: 82.3%
[INFO] 랜드마크 이미지 저장: outputs/landmarks/landmark_20260507_143218.png
```

학습이 끝나면 다음 결과물이 자동 저장된다.
- `outputs/confusion_matrix/cm_*.png` — 혼동행렬
- `outputs/feature_importance/fi_*.png` — 특성 중요도
- `models/xgb_model.joblib`, `models/scaler.joblib` — 학습된 모델/스케일러
- `data/processed/features.csv` — feature 데이터

---

## 9. 한계점

1. **데이터셋이 작고, 본 예제는 더미 데이터로 학습** 한다. 실제 의료 데이터가
   아니므로 결과를 맹신하면 안 된다.
2. MediaPipe 는 **2D 랜드마크** 만 사용해서 카메라 각도/조명에 약하다.
   얼굴이 옆을 보면 랜드마크가 부정확해진다.
3. 좌우 비대칭만으로는 뇌졸중 외의 원인(원래 얼굴이 비대칭, 표정 변화 등)을
   구별할 수 없다.
4. 한 사람의 시간적 변화(예: 평소 vs 발작 직전)를 추적하지 않는다.
5. 모델은 단일 프레임만 보기 때문에 노이즈에 민감하다.

---

## 10. 향후 개선 방향

- ✔ **3D 랜드마크** (FaceMesh refine_landmarks=True 의 z 좌표) 활용
- ✔ **시계열 분석**: 일정 시간 동안의 비대칭 변화량(슬라이딩 윈도)을 feature 로 추가
- ✔ **실제 의료 데이터셋**(AffectNet, FERG 등)으로 학습
- ✔ **모델 앙상블**: XGBoost + CNN(이미지 직접 입력) 결합
- ✔ **모바일 앱화**: TensorFlow Lite 변환 후 스마트폰에서 실시간 모니터링
- ✔ **음성/자세 멀티모달**: FAST 검사(Face / Arm / Speech / Time) 의 다른 항목도 함께 분석
- ✔ **사용자별 baseline 학습**: 평소 얼굴을 기준선으로 잡고 변화량으로 판단

---

## 11. 사용 라이브러리

- PyQt5 — GUI
- OpenCV — 이미지/웹캠
- MediaPipe — 얼굴 랜드마크
- NumPy / Pandas — 수치/데이터
- scikit-learn — 전처리, 평가지표
- XGBoost — 분류 모델
- matplotlib — 그래프 저장
- joblib — 모델 직렬화

---

> **다시 한 번 강조** ⚠
> 이 시스템은 의료 보조용 **교육 예제** 이며 실제 진단을 대체하지 않습니다.
> 응급 상황 의심 시 즉시 119에 연락하세요.
