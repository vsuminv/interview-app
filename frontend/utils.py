from __future__ import annotations
import streamlit as st
import httpx
from typing import Any


def render_waiting_state(message: str) -> None:
    """면접 코치 응답 대기 상태를 화면에 표시한다."""
    with st.spinner(message):
        pass


def render_empty_interview_state(message_count: int) -> None:
    """아직 면접이 시작되지 않았을 때 첫 화면 안내를 표시한다."""
    placeholder = st.empty()
    if message_count == 0:
        placeholder.info(" 안녕하세요! 면접 코치 앱에 오신 것을 환영합니다. 아래 채팅창에 첫인사나 준비된 답변을 입력하시면 모의 면접이 시작됩니다.")


def render_streaming_answer(tokens: list[str]) -> str:
    """수신 토큰을 하나의 placeholder에 누적 표시한다."""
    placeholder = st.empty()
    answer = ""
    
    for token in tokens:
        answer += token
        placeholder.markdown(answer + "▌")
        
    placeholder.markdown(answer)
    return answer


def format_error_message(error: Exception) -> dict[str, str]:
    """프론트엔드에서 보여 줄 오류 메시지와 표시 수준을 만든다."""
    if isinstance(error, httpx.ConnectError):
        return {
            "level": "error",
            "message": "백엔드 서버(FastAPI)가 작동하지 않거나 연결이 원활하지 않습니다. 터미널에서 uvicorn 서버 실행 상태를 확인하세요."
        }
    elif isinstance(error, httpx.TimeoutException):
        return {
            "level": "warning",
            "message": "AI 에이전트의 응답 시간이 초과되었습니다. 잠시 후 다시 시도하거나 입력 문장을 짧게 조정해 주세요."
        }
    elif isinstance(error, httpx.HTTPStatusError):
        return {
            "level": "error",
            "message": f"서버 응답 에러가 발생했습니다. (상태 코드: {error.response.status_code}). 요청 정보를 다시 확인하세요."
        }
        
    return {"level": "error", "message": "알 수 없는 예외 에러가 발생했습니다. 시스템 관리자에게 문의하세요."}


def show_api_error(error: Exception) -> None:
    """오류 종류에 맞는 Streamlit 메시지를 표시한다."""
    err_info = format_error_message(error)
    
    if err_info["level"] == "warning":
        st.warning(err_info["message"])
    else:
        st.error(err_info["message"])


def check_backend_health(backend_url: str = "http://localhost:8000") -> bool:
    """FastAPI /health endpoint를 호출해 백엔드 생존 여부를 확인한다."""
    try:
        with httpx.Client(timeout=3.0) as client:
            response = client.get(f"{backend_url}/health")
            response.raise_for_status()
            return response.json().get("status") == "ok"
    except Exception:
        return False


def render_feedback_widget(message_id: str, conversation_id: str, index: int) -> None:
    """AI 응답에 대한 thumbs 피드백 입력 위치를 만든다."""
    feedback_key = f"fb_{conversation_id}_{message_id}_{index}"
    
    feedback_value = st.feedback("thumbs", key=feedback_key)
    
    if feedback_value is not None:
        rating = "up" if feedback_value == 1 else "down"
        
        payload = {
            "conversation_id": conversation_id,
            "message_id": message_id,
            "rating": rating
        }
        
        safe_post_feedback(payload)


def safe_post_feedback(payload: dict[str, Any]) -> dict[str, Any] | None:
    """피드백 저장 요청을 보내고 사용자 친화적인 오류 메시지를 표시한다."""
    try:
        response = httpx.post("http://localhost:8000/feedback", json=payload, timeout=5.0)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.caption("피드백 데이터 일시 전송 실패 (백엔드 상태를 확인하세요)")
        return None

def filter_conversations(
    messages: list[dict[str, str]],
    keyword: str,
    roles: list[str],
) -> list[dict[str, str]]:
    """대화 내역에서 조건에 맞는 메시지를 찾는다."""
    filtered: list[dict[str, str]] = []
    
    normalized_keyword = keyword.strip().lower()
    
    for message in messages:
        keyword_matches = not normalized_keyword or normalized_keyword in message.get("content", "").lower()
        
        role_matches = not roles or message.get("role") in roles
        
        if keyword_matches and role_matches:
            filtered.append(message)
            
    return filtered
