# AI 글쓰기 자동화봇 (Gemini)

첨부 화면과 유사한 형태로 동작하는 **Gemini 기반 블로그 글 자동 생성 GUI 프로그램**입니다.
(현재 저장소에는 Windows 빌드 스크립트가 포함되어 있습니다.)

## 주요 기능
- Gemini API 키 입력 후 키워드 기반 블로그 글 자동 생성
- 한 번에 단일 키워드 또는 CSV/TXT 키워드 일괄 생성
- 생성 본문/이미지 프롬프트 분리 미리보기
- 결과물 자동 파일 저장 (`outputs/*.md`, `outputs/*_prompts.txt`)
- 로그인 정보/API 키 로컬 설정 저장 (`settings.json`)

## 실행 방법

### 1) Ubuntu에서 실행
Tkinter가 없으면 GUI가 뜨지 않으므로 먼저 패키지를 설치하세요.

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-tk

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

> 서버 환경(헤드리스)에서는 화면이 없어 Tkinter GUI 실행이 어렵습니다.

### 2) Windows에서 개발 실행
```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## 윈도우 exe 빌드
1. Windows에서 `build_windows.bat` 더블클릭 또는 CMD 실행
2. 빌드 완료 후 `dist\AIBlogAutoWriter.exe` 실행

## 키워드 파일 형식
- `.csv`: 첫 번째 열에 키워드
- `.txt`: 한 줄에 키워드 하나

예시:
```text
아이폰 16 프로
갤럭시 S25 울트라
맥북 에어 M4
```

## 참고
- 본 프로그램은 글 생성 자동화 도구이며, 실제 블로그 플랫폼 자동 로그인/자동 발행 API 연동은 대상 플랫폼 정책에 맞춰 별도 구현이 필요합니다.
