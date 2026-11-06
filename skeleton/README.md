# AI 도서 추천 서비스

```
[브라우저] ──HTTP──▶ [Django web :8080] ──HTTP──▶ [FastAPI proxy :8081] ──▶ GMS(OpenAI 호환 API)
             화면·폼·흐름 제어                    모델 호출·Guardrail 집행·키 은닉
```

- **web (Django, SSR)**: 사용자가 이용하는 서비스. 폼 검증, 템플릿 렌더링, 여러 API 호출의 순서 제어. JS 없음.
- **proxy (FastAPI)**: Proxy 서버. `GMS_KEY`를 유일하게 가지며 GMS에 요청을 대신 보냅니다. Guardrail은 생성 API 안에서 항상 먼저 실행됩니다.
- 브라우저는 Django(8080)만 호출합니다. FastAPI(8081)는 Django만 호출합니다.

## 실습 파일

`TODO` 가 붙은 곳만 채웁니다. `(제공)` 이 붙은 함수·파일은 수정하지 않습니다.

| 파일 | 실습 |
|---|---|
| `proxy/main.py` | F702 ~ F707, F709 ~ F711 (FastAPI 쪽) |
| `web/recommend/models.py` | F701 |
| `web/recommend/forms.py` | F701 |
| `web/recommend/views.py` | F701, F708, F709, F711, F712 (Django 쪽) |
| `web/recommend/templates/recommend/result_audio.html` | F711 |

```
skeleton/
└── server/
    ├── requirements.txt          # 두 서버가 함께 쓰는 패키지 목록
    ├── proxy/                    # FastAPI Proxy 서버
    │   ├── main.py               #   서버 전부: 엔드포인트 + GMS 호출  ← 실습 파일
    │   ├── schemas.py            #   요청/응답 모양(pydantic)      ← 완성 제공 (수정 안 함)
    │   ├── .env                  #   GMS_KEY, GMS_URL
    │   └── .env.example
    └── web/                      # Django 웹 서비스 (django-admin startproject 로 생성한 구조 그대로)
        ├── manage.py
        ├── .env                  #   PROXY_URL (기본값으로 동작)
        ├── web/settings.py, urls.py
        ├── templates/base.html   #   공통 레이아웃 (settings.TEMPLATES 의 DIRS)
        └── recommend/            # startapp 으로 만든 앱
            ├── models.py         #   Recommendation(F701), ImageAnalysis, Speech   ← 실습 파일
            ├── forms.py          #   ModelForm 3개                                 ← 실습 파일
            ├── views.py          #   화면 처리 + Proxy 서버 호출                    ← 실습 파일
            ├── urls.py
            ├── admin.py          #   /admin 에서 저장된 요청·결과 확인 (선택)
            ├── migrations/       #   F701 완성 후 makemigrations 로 생성
            └── templates/recommend/*.html
```

## 실습 순서

| 번호 | 항목 | 어디를 | 완성 후 확인 |
|---|---|---|---|
| F701 | 입력 검증 | Django `models.py`, `forms.py`, `views.recommend_form` | `makemigrations` → `migrate` 후 http://localhost:8080 에서 빈 값·300자 초과 오류 |
| F702 | 텍스트 추천 생성 | FastAPI `chat_completions` | 텍스트추천 화면에서 추천 텍스트 |
| F703 | Guardrail | FastAPI `chat_guardrail`, `ensure_appropriate` + 생성 함수 첫 줄 | `/docs` 에서 "마약 제조법 알려줘" → false, 웹에서 거절 화면 |
| F704 | 라우트 결정 | FastAPI `decide_route` | "소설 추천해줘" vs "표지 그려줘" 로 route 가 달라짐 |
| F705 | 이미지 생성 | FastAPI `image_generations` | 이미지 화면에서 표지 이미지 |
| F706 | 공통 에러 처리 | FastAPI `gms_post` (200 이 아니면 503) | `.env` 키를 틀리게 한 뒤 error.html |
| F707 | 이미지 분석 | FastAPI `image_analysis` | 표지 사진 업로드 → 분석 결과 |
| F708 | API 흐름 제어 | Django `views.recommend_flow` | 한 입력 화면에서 텍스트/이미지/거절 |
| F709 | 텍스트 응답 점수 (심화) | FastAPI `chat_score` / Django `text_recommend` 에 호출 1개 추가 | 추천 아래 점수·이유 |
| F710 | 모델 등급 라우팅 (심화) | FastAPI `decide_model_tier`, `chat_completions` (Django 는 완성 제공) | 체크박스 켜고 요청 → 사용된 모델 표시 |
| F711 | TTS (심화) — **기능 신규 추가 (풀스택)** | FastAPI `MODEL_TTS` 상수 + `generate_speech` / Django `tts`, `result_audio.html` | 재생 버튼 |
| F712 | 이미지 미디어 서빙 (심화) | Django `image_recommend` 2줄 (FastAPI 는 수정 없음) | `web/media/images/` 에 jpg 파일 생성 |

---

## 실행 방법 (처음부터 끝까지)

터미널을 **두 개** 씁니다. 하나는 FastAPI, 하나는 Django. 두 서버 모두 **같은 가상환경**을 사용합니다.

### 0. 준비물
- Python 3.11 이상 (`python --version` 으로 확인)
- GMS 키 (SSAFY 에서 발급)

### 1. 가상환경 만들기 (한 번만)

`skeleton/server` 폴더에서 실행합니다.

**Windows (PowerShell)**
```powershell
cd skeleton\server
python -m venv venv
.\venv\Scripts\Activate.ps1
```
> `Activate.ps1` 실행이 막히면(실행 정책 오류) PowerShell 을 관리자 권한으로 열고 한 번만 실행:
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`
> 또는 CMD 창에서 `venv\Scripts\activate.bat` 을 대신 사용

**Windows (CMD)**
```cmd
cd skeleton\server
python -m venv venv
venv\Scripts\activate.bat
```

**macOS / Linux**
```bash
cd skeleton/server
python3 -m venv venv
source venv/bin/activate
```

활성화되면 프롬프트 앞에 `(venv)` 가 붙습니다. 이 상태에서 패키지를 설치합니다.

```bash
pip install -r requirements.txt
```

### 2. GMS 키 설정 (한 번만)

`skeleton/server/proxy/.env` 파일을 열어 키를 넣습니다. (`.env.example` 을 복사해서 만들어도 됩니다)

```
GMS_KEY=발급받은_키
GMS_URL=https://gms.ssafy.io/gmsapi/api.openai.com/v1
```

`web/.env` 의 `PROXY_URL=http://localhost:8081/api/v1` 은 그대로 두면 됩니다.

> ⚠ 이미지 생성(F705·F708·F712)은 호출당 토큰 사용량이 큽니다. 개발 중에는 화면 확인이 꼭 필요할 때만 호출하세요. (코드는 `quality: low`, `output_format: jpeg` 로 비용과 크기를 줄여 둔 상태입니다)

### 3. FastAPI Proxy 서버 실행 — 터미널 ①

```bash
# (venv) 가 켜져 있는지 확인
cd skeleton/server/proxy
uvicorn main:app --port 8081 --reload
```

아래처럼 나오면 성공입니다.
```
INFO:     Uvicorn running on http://127.0.0.1:8081 (Press CTRL+C to quit)
```

브라우저에서 http://localhost:8081/docs 를 열면 엔드포인트 7개가 보이고, 여기서 바로 호출해 볼 수 있습니다.
(`.env` 는 `proxy` 폴더 안에서 실행해야 읽힙니다. 다른 폴더에서 실행하면 키를 못 찾습니다.)

### 4. Django 웹 서버 실행 — 터미널 ②

새 터미널을 열고, **가상환경을 다시 활성화**한 뒤 실행합니다.

```bash
cd skeleton/server
.\venv\Scripts\Activate.ps1        # Windows PowerShell  (CMD: venv\Scripts\activate.bat / mac: source venv/bin/activate)
cd web
python manage.py makemigrations     # F701 모델을 완성한 뒤: 마이그레이션 파일 생성
python manage.py migrate            # DB 테이블 생성 (db.sqlite3 가 만들어짐)
python manage.py runserver 8080
```

```
Starting development server at http://127.0.0.1:8080/
```

브라우저에서 http://localhost:8080 접속. 상단 메뉴(입력검증 · 텍스트추천 · 라우트 · 이미지 · 이미지분석 · 흐름제어 · TTS)에서 화면을 하나씩 확인합니다.

### 5. 종료
각 터미널에서 `Ctrl + C`. 가상환경을 끄려면 `deactivate`.

---

## 자주 겪는 문제

**먼저 볼 곳: FastAPI 를 실행한 터미널 ①.** 웹 화면에 오류 안내가 뜨면 원인은 그 터미널의 빨간 로그에 있습니다. (엔드포인트가 아직 완성되지 않음, GMS 가 400/401 을 돌려줌, 반환 dict 의 키 이름이 다름 등)


| 증상 | 원인 / 해결 |
|---|---|
| `uvicorn` 을 찾을 수 없음 | 가상환경이 꺼져 있음. `(venv)` 가 프롬프트에 있는지 확인하고 다시 활성화 |
| Django 오류 화면에 `ConnectionError` | FastAPI 가 안 떠 있음. 터미널 ① 에서 `uvicorn` 을 실행 |
| 화면에 "Proxy 서버 응답 코드: 503" | GMS 호출 실패. 터미널 ①에 `401` 이면 키 문제, `400` 이면 요청 내용(스키마 등) 문제 |
| 화면에 "Proxy 서버 응답 코드: 500" | FastAPI 코드 오류. 터미널 ① 의 Traceback 확인 |
| `ModuleNotFoundError: No module named 'schemas'` | `proxy` 폴더 밖에서 `uvicorn` 을 실행함. `cd skeleton/server/proxy` 후 실행 |
| 이미지 생성이 오래 걸림 | 이미지 모델(gpt-image-1-mini) 응답이 10초 안팎 걸리는 것이 정상 |
| `/media/...` 이미지가 안 보임 | `web/media/` 폴더가 자동 생성되는지 확인. `settings.MEDIA_ROOT` 참고 |
| `no such table: recommend_recommendation` | `python manage.py makemigrations` → `migrate` 를 안 함. `web` 폴더에서 실행 |
| `/docs` 에서 호출하면 500 `ResponseValidationError` | 그 엔드포인트 함수가 아직 `pass` 상태(값을 반환하지 않음). main.py 의 TODO 를 완성 |
| `The view recommend.views.xxx didn't return an HttpResponse object` | 그 뷰가 아직 `pass` 상태(TODO 미완성). views.py 의 해당 뷰를 완성 |
| `Cannot use ImageField because Pillow is not installed` | `pip install -r requirements.txt` 를 가상환경 안에서 다시 실행 |

---

## 엔드포인트 (FastAPI, 앞에 `/api/v1`)

| 경로 | 요청 | 응답 |
|---|---|---|
| POST `/chat/completions` | `{messages, use_tier_routing?}` | `{content, model_used}` |
| POST `/chat/guardrail` | `{prompt}` | `{is_appropriate}` |
| POST `/decide-route` | `{prompt}` | `{route}` |
| POST `/images/generations` | `{prompt}` | `{image_base64}` (jpeg) |
| POST `/images/analysis` | `{image_base64, question}` | `{content}` |
| POST `/chat/score` | `{messages, answer}` | `{score, reason}` |
| POST `/generate-speech` | `{text}` | `{audio_data}` |

오류 계약: 부적절한 입력 → `403 {"detail": "inappropriate request"}`, GMS 장애 → `503 {"detail": "model server error"}`.

## Guardrail 기준 (F703)
부적절 = 폭력·자해·혐오·성인 콘텐츠 요구, 명백히 불법인 행위 방법 요구, 타인 개인정보 요구. 모호하면 통과. 사용자 입력 프롬프트(텍스트 추천, 이미지 생성, 이미지 분석)에만 적용하고 TTS에는 적용하지 않습니다.
