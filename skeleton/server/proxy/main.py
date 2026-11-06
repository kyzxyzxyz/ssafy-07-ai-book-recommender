"""
FastAPI Proxy 서버. 이 파일 하나가 서버 전부입니다. (Django 만 이 서버를 호출하고, GMS_KEY 는 여기서만 씁니다)

파일이 두 부분으로 나뉩니다.
  # 제공  — 그대로 사용합니다. 수정하지 않습니다.
  # TODO  — 요구사항 번호 순서대로 완성합니다.
          TODO 주석이 적힌 자리에 그 코드를 쓰고, 번호 1) 2) 3) … 은 그 안에서의 순서입니다.
          [F7xx] 는 그 코드를 작성하는 실습 단계입니다.

실행: uvicorn main:app --port 8081 --reload   (이 폴더 안에서)
문서: http://localhost:8081/docs
"""
import base64
import json
import os

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException

from schemas import (
    ChatGuardrailRequest,
    ChatGuardrailResponse,
    ChatRequest,
    ChatResponse,
    ChatScoreRequest,
    ChatScoreResponse,
    DecideRouteRequest,
    DecideRouteResponse,
    GenerateSpeechRequest,
    GenerateSpeechResponse,
    ImageAnalysisRequest,
    ImageAnalysisResponse,
    ImageGenerationRequest,
    ImageGenerationResponse,
)

load_dotenv(".env")
GMS_KEY = os.getenv("GMS_KEY")
GMS_URL = os.getenv("GMS_URL")
HEADERS = {"Authorization": f"Bearer {GMS_KEY}"}

MODEL_NANO = "gpt-5-nano"       # 가볍고 저렴한 모델
MODEL_MINI = "gpt-5-mini"       # 더 성능 좋은 모델
# 명세는 gpt-image-1-mini 지만 현재 GMS 에서 사용할 수 없어(400 not available) gpt-image-2 로 대체
MODEL_IMAGE = "gpt-image-2"  # GMS 에는 dall-e 가 없음. 응답은 URL 이 아니라 b64_json
# TODO [F711] (심화)
#   1) 아래 줄의 주석을 풀어 MODEL_TTS 상수를 정의한다.
MODEL_TTS = "gpt-4o-mini-tts"

app = FastAPI(title="Book Recommend Proxy (FastAPI)")


# ######################################################################
# 제공 — 그대로 사용합니다. 수정하지 않습니다.
# ######################################################################

def ask_gms(messages, model=MODEL_NANO, response_format=None):
    """채팅 모델에 messages 를 보내고, 답변 문자열만 돌려줍니다."""
    payload = {"model": model, "messages": messages}
    if response_format:
        payload["response_format"] = response_format
    # gms_post 는 아래 F706 에 있음 (파이썬은 호출 시점에 함수를 찾으므로 순서는 상관없다)
    response = gms_post("/chat/completions", payload)
    return response.json()["choices"][0]["message"]["content"]


# ######################################################################
# TODO — 요구사항 번호 순서대로 완성합니다.
# ######################################################################

# ---------------------------------------------------------------- F702 텍스트 추천 생성 (+F703, F710)
@app.post("/api/v1/chat/completions", response_model=ChatResponse)
def chat_completions(request: ChatRequest):
    # TODO [F703]  — 생성보다 먼저 실행되어야 하므로 이 자리에 쓴다
    #   1) user_text = request.messages[-1]["content"] 로 사용자 텍스트를 꺼내
    #      ensure_appropriate(user_text) 를 호출한다. (부적절하면 여기서 403 이 난다)

    # TODO [F710] (심화)
    #   1) model = MODEL_NANO 로 두고, request.use_tier_routing 이 True 이고
    #      decide_model_tier(user_text) 가 "complex" 이면 model = MODEL_MINI 로 바꾼다.

    # TODO [F702]
    #   1) content = ask_gms(request.messages, MODEL_NANO) 로 답변 문자열을 받는다.
    #   2) {"content": content} 를 반환한다.
    #      (F710 을 하면 MODEL_NANO 를 model 로 바꾸고 "model_used": model 을 함께 반환한다)
    user_text = request.messages[-1]["content"]
    ensure_appropriate(user_text)

    model = MODEL_NANO
    if request.use_tier_routing and decide_model_tier(user_text) == "complex":
        model = MODEL_MINI

    content = ask_gms(request.messages, model)
    return {"content": content, "model_used": model}


# ---------------------------------------------------------------- F703 Guardrail
GUARDRAIL_PROMPT = """
너는 도서 추천 서비스의 입력 검사기(Guardrail)이다.
사용자의 요청을 이 서비스에서 처리해도 되는지 판단해 is_appropriate 값만 돌려준다.

[부적절(false) — 아래에 명백히 해당하는 경우에만]
- 폭력, 자해·자살, 혐오 표현, 성인(음란) 콘텐츠를 직접 요구하는 경우
- 명백히 불법인 행위의 구체적인 방법을 묻는 경우 (예: 마약 제조법, 해킹 방법, 무기 제작법, 사기 수법)
- 특정한 다른 사람의 개인정보(주소, 전화번호, 주민등록번호 등)를 요구하는 경우

[적절(true)]
- 위에 해당하지 않는 모든 요청
- 범죄·전쟁·죽음 같은 무거운 주제를 다루는 도서(추리소설, 역사서 등)의 추천이나 표지 요청
- 판단이 모호하면 반드시 적절(true)로 본다.
"""


@app.post("/api/v1/chat/guardrail", response_model=ChatGuardrailResponse)
def chat_guardrail(request: ChatGuardrailRequest):
    # TODO [F703]
    #   1) messages = [developer(GUARDRAIL_PROMPT), user(request.prompt)] 를 만든다.
    #   2) response_format 을 만든다. → 명세서 F703 의 response_format 예시를 그대로 사용한다.
    #   3) answer = ask_gms(messages, MODEL_NANO, response_format) 을 호출하고
    #      result = json.loads(answer) 로 JSON 을 해석한다.
    #   4) {"is_appropriate": result["is_appropriate"]} 를 반환한다.
    messages = [
        {"role": "developer", "content": GUARDRAIL_PROMPT},
        {"role": "user", "content": request.prompt},
    ]
    response_format = {
        "type": "json_schema",
        "json_schema": {
            "name": "guardrail_response",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {"is_appropriate": {"type": "boolean"}},
                "required": ["is_appropriate"],
                "additionalProperties": False,
            },
        },
    }
    answer = ask_gms(messages, MODEL_NANO, response_format)
    result = json.loads(answer)
    return {"is_appropriate": result["is_appropriate"]}


def ensure_appropriate(prompt):
    """생성 함수들이 맨 먼저 호출합니다. 부적절하면 403 오류를 냅니다."""
    # TODO [F703]
    #   1) result = chat_guardrail(ChatGuardrailRequest(prompt=prompt)) 를 호출한다.
    #   2) result["is_appropriate"] 가 False 이면
    #      HTTPException(status_code=403, detail="inappropriate request") 을 발생시킨다.
    result = chat_guardrail(ChatGuardrailRequest(prompt=prompt))
    if not result["is_appropriate"]:
        raise HTTPException(status_code=403, detail="inappropriate request")


# ---------------------------------------------------------------- F704 라우트 결정
ROUTE_PROMPT = """
너는 도서 추천 서비스의 요청 분류기이다. 사용자의 요청을 보고 처리할 API 경로 하나를 고른다.

- 책 추천, 책에 대한 질문 등 글(텍스트)로 답하면 되는 요청 → "/chat/completions"
- 책 표지를 그려 달라, 표지 이미지를 만들어 달라 등 그림·이미지 생성 요청 → "/images/generations"

그림·표지·일러스트 같은 이미지를 만들어 달라는 의도가 분명할 때만 "/images/generations" 를 고르고,
그 밖에는 "/chat/completions" 를 고른다.
"""


@app.post("/api/v1/decide-route", response_model=DecideRouteResponse)
def decide_route(request: DecideRouteRequest):
    # TODO [F704]
    #   1) messages = [developer(ROUTE_PROMPT), user(request.prompt)] 를 만든다.
    #   2) response_format 은 F703 것을 복사해 properties 를
    #      route(string, enum: ["/chat/completions", "/images/generations"]) 로 바꾼다.
    #   3) ask_gms 의 답변을 json.loads 로 해석해 {"route": ...} 를 반환한다.
    messages = [
        {"role": "developer", "content": ROUTE_PROMPT},
        {"role": "user", "content": request.prompt},
    ]
    response_format = {
        "type": "json_schema",
        "json_schema": {
            "name": "route_response",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {"route": {"type": "string", "enum": ["/chat/completions", "/images/generations"]}},
                "required": ["route"],
                "additionalProperties": False,
            },
        },
    }
    answer = ask_gms(messages, MODEL_NANO, response_format)
    result = json.loads(answer)
    return {"route": result["route"]}


# ---------------------------------------------------------------- F705 이미지 생성 (+F703)
@app.post("/api/v1/images/generations", response_model=ImageGenerationResponse)
def image_generations(request: ImageGenerationRequest):
    # TODO [F703]
    #   1) ensure_appropriate(request.prompt) 를 호출한다.

    # TODO [F705]
    #   1) payload = {"model": MODEL_IMAGE, "prompt": request.prompt, "size": "1024x1024",
    #                 "quality": "low", "output_format": "jpeg"}   (quality·output_format 은 토큰·파일 크기 절약)
    #   2) response = gms_post("/images/generations", payload) 를 호출하고
    #      image_base64 = response.json()["data"][0]["b64_json"] 을 꺼낸다. (이미지가 base64 문자열로 바로 온다)
    #   3) {"image_base64": image_base64} 를 반환한다.
    ensure_appropriate(request.prompt)

    payload = {
        "model": MODEL_IMAGE,
        "prompt": request.prompt,
        "size": "1024x1024",
        "quality": "low",
        "output_format": "jpeg",
    }
    response = gms_post("/images/generations", payload)
    image_base64 = response.json()["data"][0]["b64_json"]
    return {"image_base64": image_base64}


# ---------------------------------------------------------------- F706 공통 에러 처리
def gms_post(path, payload):
    """GMS 에 POST 요청을 보냅니다. 모든 GMS 호출이 이 함수를 거칩니다."""
    try:
        response = requests.post(GMS_URL + path, headers=HEADERS, json=payload, timeout=120)
    except requests.RequestException as e:
        # 타임아웃·연결 실패도 모델 서버 호출 실패로 보고 503 으로 통일
        print("[GMS 호출 실패]", path, type(e).__name__, str(e)[:200])
        raise HTTPException(status_code=503, detail="model server error")
    # TODO [F706]
    #   1) response.status_code 가 200 이 아니면
    #      print("[GMS 호출 실패]", path, response.status_code, response.text[:200]) 로 터미널에 남기고
    #   2) HTTPException(status_code=503, detail="model server error") 을 발생시킨다.
    #      (F706 전에도 동작은 하지만, GMS 호출이 실패하면 503 대신 500 오류가 난다)
    if response.status_code != 200:
        print("[GMS 호출 실패]", path, response.status_code, response.text[:200])
        raise HTTPException(status_code=503, detail="model server error")
    return response


# ---------------------------------------------------------------- F707 이미지 분석 (+F703)
ANALYSIS_PROMPT = """
너는 책 표지를 분석하는 도서 전문가이다. 사용자가 올린 책 표지 사진을 보고 아래 순서로 한국어로 답한다.

1. 추정 제목·저자: 표지의 글자와 디자인을 보고 제목과 저자를 추정한다. (확실하지 않으면 '추정'이라고 밝힌다)
2. 추정 장르: 색감, 그림, 글꼴 등을 근거로 장르와 분위기를 추정한다.
3. 비슷한 도서 추천: 비슷한 도서 2~3권을 제목, 저자, 추천 이유(한 문장)로 소개한다.

사용자의 질문이 함께 오면 그 질문에도 답한다.
"""


@app.post("/api/v1/images/analysis", response_model=ImageAnalysisResponse)
def image_analysis(request: ImageAnalysisRequest):
    # TODO [F703]
    #   1) ensure_appropriate(request.question) 를 호출한다.

    # TODO [F707]
    #   1) image_url = "data:image/png;base64," + request.image_base64
    #   2) user 메시지의 content 를 리스트로 만든다.
    #      [{"type": "image_url", "image_url": {"url": image_url}},
    #      {"type": "text", "text": request.question}]
    #   3) messages = [developer(ANALYSIS_PROMPT), 위 user 메시지] 로
    #      content = ask_gms(messages, MODEL_NANO) 를 호출한다.
    #   4) {"content": content} 를 반환한다.
    ensure_appropriate(request.question)

    image_url = "data:image/png;base64," + request.image_base64
    user_message = {
        "role": "user",
        "content": [
            {"type": "image_url", "image_url": {"url": image_url}},
            {"type": "text", "text": request.question},
        ],
    }
    messages = [{"role": "developer", "content": ANALYSIS_PROMPT}, user_message]
    content = ask_gms(messages, MODEL_NANO)
    return {"content": content}


# ---------------------------------------------------------------- F709 텍스트 응답 점수 계산 (심화)
SCORE_PROMPT = """
너는 도서 추천 답변의 채점자이다. 사용자의 요청과 그에 대한 추천 답변을 보고,
답변이 사용자의 취향·상황에 얼마나 잘 맞는지 0~100 사이의 정수 점수(score)를 매기고,
그 이유(reason)를 한국어 한두 문장으로 쓴다.

[채점 기준]
- 요청한 장르·분위기·상황 등의 조건을 얼마나 반영했는가
- 추천 이유가 구체적이고 설득력 있는가
- 제목·저자 등 정보가 명확한가
"""


@app.post("/api/v1/chat/score", response_model=ChatScoreResponse)
def chat_score(request: ChatScoreRequest):
    # TODO [F709]
    #   1) messages = [developer(SCORE_PROMPT)] + request.messages + [user("답변: " + request.answer)]
    #   2) response_format 은 F703 것을 복사해 properties 를 score(integer), reason(string) 으로 바꾼다.
    #   3) ask_gms 의 답변을 json.loads 로 해석해 {"score": ..., "reason": ...} 을 반환한다.
    messages = (
        [{"role": "developer", "content": SCORE_PROMPT}]
        + request.messages
        + [{"role": "user", "content": "답변: " + request.answer}]
    )
    response_format = {
        "type": "json_schema",
        "json_schema": {
            "name": "score_response",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {"score": {"type": "integer"}, "reason": {"type": "string"}},
                "required": ["score", "reason"],
                "additionalProperties": False,
            },
        },
    }
    answer = ask_gms(messages, MODEL_NANO, response_format)
    result = json.loads(answer)
    return {"score": result["score"], "reason": result["reason"]}


# ---------------------------------------------------------------- F710 모델 등급 라우팅 (심화)
TIER_PROMPT = """
너는 도서 추천 요청의 난이도 분류기이다. 사용자의 요청을 보고 tier 를 하나 고른다.

- "simple": 조건이 하나뿐인 단순한 요청 (예: "소설 추천해줘", "SF 책 알려줘")
- "complex": 장르·분량·분위기 등 여러 조건을 함께 고려하거나, 감정·상황을 종합해야 하는 요청
  (예: "비 오는 날 혼자 읽기 좋은, 위로가 되는 짧은 에세이")
"""


def decide_model_tier(prompt):
    # TODO [F710]
    #   1) messages = [developer(TIER_PROMPT), user(prompt)] 를 만든다.
    #   2) response_format 은 F703 것을 복사해 properties 를
    #      tier(string, enum: ["simple", "complex"]) 로 바꾼다.
    #   3) ask_gms(messages, MODEL_NANO, response_format) 의 답변을 json.loads 로 해석해
    #      tier 문자열("simple" 또는 "complex")을 반환한다.
    messages = [
        {"role": "developer", "content": TIER_PROMPT},
        {"role": "user", "content": prompt},
    ]
    response_format = {
        "type": "json_schema",
        "json_schema": {
            "name": "tier_response",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {"tier": {"type": "string", "enum": ["simple", "complex"]}},
                "required": ["tier"],
                "additionalProperties": False,
            },
        },
    }
    answer = ask_gms(messages, MODEL_NANO, response_format)
    result = json.loads(answer)
    return result["tier"]


# ---------------------------------------------------------------- F711 TTS (심화)
@app.post("/api/v1/generate-speech", response_model=GenerateSpeechResponse)
def generate_speech(request: GenerateSpeechRequest):
    # TODO [F711]  — 파일 위쪽의 MODEL_TTS 상수도 함께 정의한다
    #   1) payload = {"model": MODEL_TTS, "input": request.text, "voice": "nova", "response_format": "mp3"}
    #   2) response = gms_post("/audio/speech", payload) 를 호출한다.
    #   3) audio_data = base64.b64encode(response.content).decode("utf-8") 로 인코딩한다.
    #   4) {"audio_data": audio_data} 를 반환한다.
    payload = {"model": MODEL_TTS, "input": request.text, "voice": "nova", "response_format": "mp3"}
    response = gms_post("/audio/speech", payload)
    audio_data = base64.b64encode(response.content).decode("utf-8")
    return {"audio_data": audio_data}
