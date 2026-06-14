from __future__ import annotations
import os
import json
from typing import Any
import httpx
from fastapi import HTTPException
from dotenv import load_dotenv
from collections.abc import Iterator


load_dotenv()

def get_backend_url() -> str:
    """면접 코치 FastAPI 백엔드 주소를 환경변수 또는 기본값으로 가져옵니다."""
    return os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")

def post_interview_message(message: str) -> dict[str, Any]:
    """면접 코치 백엔드에 일반 응답 요청을 보냅니다."""
    backend_url = get_backend_url()
    with httpx.Client(base_url=backend_url, timeout=10.0) as client:
        response = client.post("/chat",json={"message" : message})
        response.raise_for_status()
        return response.json()

def _parse_sse_line(raw: str) -> str:
    """SSE data 라인에서 텍스트를 추출합니다. JSON {"delta":...} 또는 {"token":...} 형식을 파싱합니다."""
    try:
        parsed = json.loads(raw)
        return parsed.get("delta") or parsed.get("token") or ""
    except (json.JSONDecodeError, AttributeError):
        return raw

def _stream_sse(url: str, payload: dict, timeout: float = 30.0) -> Iterator[str]:
    """공통 SSE 스트림 소비 로직입니다."""
    try:
        with httpx.stream("POST", url, json=payload, timeout=timeout) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line:
                    continue
                if not line.startswith("data:"):
                    continue
                raw = line[5:].strip()
                if raw == "[DONE]":
                    break
                text = _parse_sse_line(raw)
                if text:
                    yield text
    except httpx.ConnectError as exc:
        raise RuntimeError("백엔드 실행 여부와 8000번 포트를 확인하세요.") from exc
    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code
        raise RuntimeError(f"HTTP 상태 코드를 확인하세요. {status_code}") from exc
    except httpx.ReadTimeout as exc:
        raise RuntimeError("SSE 라인 수집이 지연되었습니다. [DONE] 처리와 백엔드 yield 확인!") from exc
    except httpx.RemoteProtocolError as exc:
        raise RuntimeError(f"백엔드가 스트리밍 중 오류로 연결을 닫았습니다. 백엔드 터미널 로그를 확인하세요. ({exc})") from exc

def stream_interview_message(message: str, chat_mode: str = "일반 챗봇", role: str = "technical") -> Iterator[str]:
    """면접 코치 백엔드의 SSE 응답을 순서대로 전달합니다."""
    if chat_mode == "멀티에이전트":
        payload = {"message": message}
        endpoint = "/agents/stream"
    else:
        # /chat/stream은 question + answer 두 필드를 요구함
        payload = {"question": "면접 코칭 요청", "answer": message, "role": role}
        endpoint = "/chat/stream"
    url = f"{get_backend_url()}{endpoint}"
    yield from _stream_sse(url, payload)

def stream_resume_message(message: str) -> Iterator[str]:
    """이력서 분석/첨삭 SSE 응답을 순서대로 전달합니다."""
    url = f"{get_backend_url()}/agents/stream"
    payload = {"message": message}
    yield from _stream_sse(url, payload, timeout=60.0)

def render_streaming_answer(placeholder: Any, message: str) -> str:
    """스트리밍 토큰을 누적해 면접 코치 답변을 화면에 표시합니다.
    Args:
        placeholder: st.empty()로 만든 Streamlit placeholder 객체
        message: 면접 질문 문자열
        Returns:누적된 전체 답변 문자열
    """
    full_text = ""
    placeholder: st.empty()
    for token in stream_interview_message(message):
        full_text += token
        placeholder.markdown(full_text)
    return full_text
