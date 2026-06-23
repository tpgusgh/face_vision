# 🛠 venv 가상환경 설치 가이드 (macOS)

> Python **3.10** 으로 venv 가상환경을 만들어서 mediapipe 충돌 없이 깨끗하게 실행합니다.

---

## ✅ 한 줄 빠른 시작

이미 Python 3.10 이 설치되어 있다면 아래 한 줄을 터미널에 붙여넣으세요:

```bash
cd ~/Desktop/face_vision/stroke-ai-gui && \
python3.10 -m venv .venv && \
source .venv/bin/activate && \
python -m pip install --upgrade pip && \
python -m pip install -r requirements.txt && \
python src/gui.py
```

그 다음부터는:

```bash
cd ~/Desktop/face_vision/stroke-ai-gui
source .venv/bin/activate
python src/gui.py
```

---

## 📖 단계별 설명

### 1단계. Python 3.10 이 깔려 있는지 확인

```bash
python3.10 --version
```

**예상 출력:**
```
Python 3.10.13
```

→ 안 나오면 [python.org/downloads](https://www.python.org/downloads/release/python-31013/) 에서 macOS 용 Python 3.10 인스톨러 받아서 설치.

> 왜 3.10? mediapipe 가 가장 안정적으로 동작하는 버전. 3.12 도 되지만 의존성 충돌 가능성이 있음.

### 2단계. 프로젝트 폴더로 이동

```bash
cd ~/Desktop/face_vision/stroke-ai-gui
```

### 3단계. venv 가상환경 생성

```bash
python3.10 -m venv .venv
```

→ 프로젝트 폴더 안에 `.venv/` 폴더가 생깁니다. (이 안에 격리된 Python 과 라이브러리가 들어감)

### 4단계. 가상환경 활성화

```bash
source .venv/bin/activate
```

성공하면 프롬프트가 이렇게 바뀝니다:
```
(.venv)  ~/Desktop/face_vision/stroke-ai-gui
```

> 앞에 `(.venv)` 가 보여야 가상환경이 켜진 상태!

### 5단계. pip 업그레이드 + 라이브러리 설치

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

설치는 약 1~3분 정도 걸려요. (PyQt5, opencv, mediapipe, xgboost 등 다 깔림)

### 6단계. mediapipe 정상 동작 확인

```bash
python -c "import mediapipe as mp; print('mediapipe', mp.__version__, 'solutions:', hasattr(mp,'solutions'))"
```

**예상 출력:**
```
mediapipe 0.10.21 solutions: True
```

→ `solutions: True` 가 나오면 성공! 🎉

### 7단계. 프로그램 실행

```bash
python src/gui.py
```

> 첫 실행 시 macOS 가 **카메라 권한** 을 물어봅니다. "허용" 클릭.

---

## ⏻ 다음번에 다시 실행할 때

```bash
cd ~/Desktop/face_vision/stroke-ai-gui
source .venv/bin/activate
python src/gui.py
```

## 🛑 가상환경 끄기

```bash
deactivate
```

## 🗑 가상환경 완전 삭제

```bash
rm -rf .venv
```

→ `.venv` 폴더만 지우면 끝. 깨끗하게 새로 만들고 싶을 때 유용.

---

## 🆘 자주 나는 오류 해결법

### ❌ `command not found: python3.10`

Python 3.10 이 설치 안 됨. 두 가지 방법:

**A. 공식 인스톨러 (가장 쉬움)**
1. https://www.python.org/downloads/release/python-31013/ 접속
2. **macOS 64-bit universal2 installer** 다운로드
3. 더블클릭해서 설치
4. 터미널 새로 켜고 `python3.10 --version` 다시 확인

**B. Homebrew 로 설치**
```bash
brew install python@3.10
```

---

### ❌ `AttributeError: module 'mediapipe' has no attribute 'solutions'`

mediapipe 깨진 설치. 가상환경 안에서:

```bash
python -m pip uninstall mediapipe -y
python -m pip cache purge
python -m pip install --upgrade mediapipe
```

---

### ❌ `source: no such file or directory: .venv/bin/activate`

venv 생성이 실패한 상태. 다시 만들기:

```bash
rm -rf .venv
python3.10 -m venv .venv
source .venv/bin/activate
```

---

### ❌ 가상환경 켰는데 `pip install` 했더니 다른 곳에 깔림

`pip` 대신 무조건 **`python -m pip`** 사용:

```bash
python -m pip install -r requirements.txt
```

이렇게 하면 **현재 활성화된 가상환경의 pip** 가 무조건 사용됨.

---

### ❌ 카메라가 안 켜짐 / 검은 화면

macOS → **시스템 설정 → 개인정보 보호 및 보안 → 카메라**
→ **터미널** 또는 **VSCode** 권한을 켜주세요.

---

### ❌ `qt.qpa.fonts: ... Consolas` 경고

폰트 경고일 뿐. 동작에는 영향 없음. 무시해도 됨.

---

### ❌ `[libprotobuf ERROR ...]`

protobuf 버전 충돌. 가상환경 안에서:

```bash
python -m pip install --force-reinstall mediapipe
python -m pip install "protobuf>=4.25.3,<5"
```

---

### ❌ `Library not loaded: @rpath/libomp.dylib` (XGBoost)

macOS에 OpenMP 라이브러리가 없어서. **가상환경 밖에서** 한 줄:

```bash
brew install libomp
```

> Homebrew가 없다면 먼저 설치:
> `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"`

---

## 💡 venv 가 켜져 있는지 확인하는 방법

```bash
which python
```

**가상환경 켜져 있을 때:**
```
/Users/hyunho/Desktop/face_vision/stroke-ai-gui/.venv/bin/python
```

**가상환경 꺼져 있을 때 (시스템 Python):**
```
/opt/anaconda3/bin/python   ← 또는 /usr/bin/python3
```

→ 프로젝트 폴더 안의 `.venv/bin/python` 이 나와야 정상.

---

## 📝 정리

| 명령 | 의미 |
| --- | --- |
| `python3.10 -m venv .venv` | 가상환경 만들기 (한 번만) |
| `source .venv/bin/activate` | 가상환경 켜기 (매번) |
| `python -m pip install -r requirements.txt` | 라이브러리 설치 (한 번만) |
| `python src/gui.py` | 프로그램 실행 |
| `deactivate` | 가상환경 끄기 |
| `rm -rf .venv` | 가상환경 삭제 |



cd ~/Desktop/face_vision/stroke-ai-gui
source .venv/bin/activate
python src/gui.py