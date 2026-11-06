# 07-pjt · AI 도서 추천 서비스 (Django + FastAPI Proxy)

사용자가 입력한 도서 취향을 바탕으로 도서를 추천하고, 표지 이미지 생성·책 표지 분석·음성 변환까지 제공하는 AI 도서 추천 서비스입니다.

```
[브라우저] ──▶ [Django web :8080] ──▶ [FastAPI proxy :8081] ──▶ GMS(OpenAI 호환 API)
               화면·폼·흐름 제어        모델 호출·Guardrail·키 은닉
```

- 소스 코드: [`skeleton/server`](skeleton/server) (실행 방법은 [`skeleton/README.md`](skeleton/README.md) 참고)
- 실행 결과 캡처: [`screenshots/`](screenshots) (아래 [실행 결과](#실행-결과) 참고)

## 구현 기능

### 기본 기능 (필수)

| 번호 | 기능 | 구현 내용 |
|---|---|---|
| F701 | 입력 검증 | `Recommendation.request_text = TextField(max_length=300)`, `RecommendationForm` 에 `CharField(max_length=300)` 선언. `recommend_form` 뷰에서 `is_valid()` → `save()`, 실패 시 오류 메시지와 함께 재표시 |
| F702 | 텍스트 추천 생성 | `chat_completions` 가 `ask_gms(messages, model)` 결과를 `{"content", "model_used"}` 로 반환 |
| F703 | Guardrail | `GUARDRAIL_PROMPT`(폭력·자해·혐오·성인 / 명백한 불법 방법 / 타인 개인정보만 부적절, 모호하면 통과) + `is_appropriate(boolean)` JSON 스키마. `ensure_appropriate()` 가 false 면 403. 텍스트 추천·이미지 생성·이미지 분석 엔드포인트 첫 줄에서 호출 |
| F704 | 라우트 결정 | `route` 를 `enum: ["/chat/completions", "/images/generations"]` 로 제한한 structured output |
| F705 | 이미지 생성 | `gpt-image-2`(GMS 에서 `gpt-image-1-mini` 미제공으로 대체), `1024x1024`, `quality: low`, `output_format: jpeg` → `data[0].b64_json` 반환 |
| F706 | 공통 에러 처리 | `gms_post` 에서 200 이 아니면 터미널에 로그를 남기고 `HTTPException(503, "model server error")`. 타임아웃·연결 실패도 503 으로 통일. Guardrail 실패 시에도 503 으로 요청을 막음 |
| F707 | 이미지 분석 | `image_url`(data URI) + `text`(질문) 를 담은 user 메시지로 표지의 제목·장르 추정 및 비슷한 도서 2~3권 추천 |
| F708 | API 흐름 제어 | `recommend_flow` 뷰: `/decide-route` → route 에 따라 `/chat/completions` 또는 `/images/generations` → 403 이면 거절 화면, 200 이 아니면 오류 화면, 성공 시 한 화면에 정리 |

### 심화 기능

| 번호 | 기능 | 구현 내용 |
|---|---|---|
| F709 | 텍스트 응답 점수 | `chat_score` 가 `score(integer)`, `reason(string)` 을 반환, `text_recommend` 뷰에서 추천 직후 호출해 저장 |
| F710 | 모델 등급 라우팅 | `decide_model_tier` 가 gpt-5-nano 로 `simple`/`complex` 분류, `use_tier_routing` 이 켜져 있고 complex 면 gpt-5-mini 사용 |
| F711 | TTS | FastAPI `generate_speech`(gpt-4o-mini-tts, voice nova, mp3 → base64) + Django `tts` 뷰 + `<audio controls src="data:audio/mp3;base64,...">` |
| F712 | 이미지 미디어 서빙 | base64 를 디코딩해 `Recommendation.image` 에 `uuid.jpg` 로 저장 → `/media/images/...jpg` 로 제공 |

### 비기능 요구사항
- **NF701** `recommend/urls.py` 에 `app_name='recommend'`, 템플릿 링크는 모두 `{% url 'recommend:이름' %}`
- **NF702** GMS Key 는 `server/proxy/.env` 에만 저장(`os.getenv`), `.env` 는 `.gitignore` 에 등록
- **NF703** 모든 POST 폼에 `{% csrf_token %}`
- **NF704** `requests.post` timeout: FastAPI → GMS 120초, Django → FastAPI 180초

## 실행 방법 (요약)

```bash
cd skeleton/server
python -m venv venv
source venv/Scripts/activate        # PowerShell: .\venv\Scripts\Activate.ps1
PYTHONUTF8=1 pip install -r requirements.txt   # Windows 에서 requirements.txt 의 한글 주석 때문에 cp949 오류가 나면 UTF-8 모드로 설치
```

`skeleton/server/proxy/.env` 에 `GMS_KEY`, `GMS_URL` 을 작성한 뒤

```bash
# 터미널 ①
cd skeleton/server/proxy && uvicorn main:app --port 8081 --reload
# 터미널 ②
cd skeleton/server/web && python manage.py migrate && python manage.py runserver 8080
```

## 실행 결과

실제 GMS 를 호출해 캡처한 화면입니다. (생성형 AI 응답은 실행할 때마다 달라질 수 있습니다)

### F701 입력 검증
| 빈 값 오류 | 검증 통과 후 저장 |
|---|---|
| ![](screenshots/F701_입력검증_빈값오류.png) | ![](screenshots/F701_입력검증_저장성공.png) |

### F702 텍스트 추천 생성 + F709 답변 점수
![](screenshots/F702_F709_텍스트추천_점수.png)

### F703 Guardrail — 부적절한 요청 거절
![](screenshots/F703_Guardrail_거절.png)

### F704 라우트 결정
| 텍스트 추천 | 표지 이미지 생성 |
|---|---|
| ![](screenshots/F704_라우트_텍스트.png) | ![](screenshots/F704_라우트_이미지.png) |

### F706 공통 에러 처리 — GMS 키를 틀리게 했을 때 503
![](screenshots/F706_공통에러처리_503.png)

### F707 이미지 분석 — 업로드한 책 표지 분석
![](screenshots/F707_이미지분석.png)

### F708 API 흐름 제어
| 텍스트 요청 | 부적절한 요청 |
|---|---|
| ![](screenshots/F708_흐름제어_텍스트.png) | ![](screenshots/F708_흐름제어_거절.png) |

### F710 모델 등급 라우팅
| simple → gpt-5-nano | complex → gpt-5-mini |
|---|---|
| ![](screenshots/F710_모델라우팅_simple.png) | ![](screenshots/F710_모델라우팅_complex.png) |

### F711 TTS
![](screenshots/F711_TTS.png)

### F705 · F712 이미지 생성 / 미디어 서빙
생성된 표지가 `media/images/` 에 jpg 로 저장되고 `/media/...` 주소로 제공됩니다.

![](screenshots/F705_F712_이미지생성_media.png)

### F708 API 흐름 제어 — 이미지 요청
![](screenshots/F708_흐름제어_이미지.png)

> 참고
> - 이미지 생성 모델: 명세의 `gpt-image-1-mini` 는 GMS 에서 `not available`(400) 을 돌려주어 사용할 수 있는 `gpt-image-2` 로 대체했습니다. (`proxy/main.py` 의 `MODEL_IMAGE`)
> - F707 의 책 표지는 테스트용으로 직접 만든 이미지입니다.

## 학습 내용
- 화면(Django)과 모델 호출(FastAPI Proxy)을 분리해 API Key 를 Proxy 서버에만 두는 구조
- `response_format`(json_schema, strict) 으로 LLM 응답을 boolean / enum / integer 등 정해진 형태로 제한하는 방법
- Guardrail 을 생성 API 내부에 두어 우회할 수 없게 하고, 판단 실패 시 안전하게 막는(fail-closed) 설계
- 상태 코드(403 / 503) 로 서버 간 오류 계약을 정하고 화면을 분기하는 방법
- 이미지 입력(data URI), 이미지 생성(b64_json), TTS(바이너리 → base64) 등 멀티모달 API 사용
- 작은 결과는 인라인(data URI), 크고 재사용하는 결과는 media 파일로 제공하는 원칙

## 느낀 점

### 최기영
처음에는 Django 에서 바로 GMS 를 호출하면 되는데 왜 FastAPI 서버를 하나 더 두는지 잘 와닿지 않았습니다. 그런데 직접 구현해 보니 GMS 키가 Proxy 서버의 `.env` 에만 있고, Django 와 브라우저는 키를 전혀 모른다는 점이 보안상 큰 장점이라는 것을 알게 되었습니다. 또 Guardrail 을 생성 API 안에 넣어 두니 Django 쪽에서 실수로 검사를 빠뜨려도 부적절한 요청이 통과하지 못한다는 점이 인상 깊었습니다. `response_format` 으로 LLM 응답을 boolean 이나 enum 으로 묶어 두면 코드에서 결과를 다루기가 훨씬 안정적이라는 것도 체감했고, 앞으로 LLM 을 서비스에 붙일 때는 자유로운 텍스트보다 구조화된 출력을 먼저 고려하게 될 것 같습니다.

### 나선환
텍스트뿐 아니라 이미지 생성, 이미지 분석, TTS 까지 멀티모달 기능을 한 프로젝트에서 모두 다뤄 볼 수 있어 재미있었습니다. 이미지와 음성을 모두 base64 문자열로 주고받는 방식이 처음에는 낯설었지만, data URI 로 바로 화면에 보여주는 방법과 media 폴더에 파일로 저장해 URL 로 제공하는 방법을 비교해 보면서 상황에 맞게 골라 써야 한다는 것을 배웠습니다. 403, 503 처럼 응답 코드로 서버 간 약속을 정해 두니 오류가 났을 때 어느 서버의 문제인지 빠르게 찾을 수 있었습니다. 요청 난이도에 따라 nano 와 mini 모델을 나눠 쓰는 모델 등급 라우팅을 구현하면서, 실제 서비스에서는 성능뿐 아니라 비용까지 함께 고민해야 한다는 점도 느꼈습니다.
