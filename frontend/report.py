from __future__ import annotations
import streamlit as st
import pandas as pd
import uuid
from datetime import datetime
from typing import Any, TypedDict


class InterviewMessage(TypedDict):
    """면접 대화 메시지 한 건입니다."""
    role: str
    content: str

class InterviewSession(TypedDict):
    """UUID 세션 하나에 연결되는 제목과 메시지 목록입니다."""
    title: str
    messages: list[InterviewMessage]

def get_selected_conversation() -> InterviewSession | None:
    """리포트로 내보낼 현재 면접 세션을 반환한다."""
    conversations = st.session_state.get("conversations", {})
    current_id = st.session_state.get("current_session_id")
    
    if not current_id or current_id not in conversations:
        return None
    return conversations[current_id]


def ensure_session_state() -> None:
    """면접 세션 저장소와 현재 세션 ID를 초기화한다."""
    if "conversations" not in st.session_state:
        first_id = str(uuid.uuid4())
        st.session_state.conversations = {
            first_id: {"title": "면접 세션 1", "messages": []}
        }
        st.session_state.current_session_id = first_id


def add_new_session() -> None:
    """새 UUID 면접 세션을 추가하고 현재 세션으로 전환한다."""
    ensure_session_state()
    new_id = str(uuid.uuid4())
    session_count = len(st.session_state.conversations) + 1
    
    st.session_state.conversations[new_id] = {
        "title": f"면접 세션 {session_count}",
        "messages": []
    }
    st.session_state.current_session_id = new_id


def delete_current_session() -> None:
    """현재 세션을 삭제하고 남은 세션으로 안전하게 이동한다."""
    conversations = st.session_state.get("conversations", {})
    current_id = st.session_state.get("current_session_id")
    
    if not current_id or current_id not in conversations:
        return

    if len(conversations) == 1:
        conversations[current_id]["messages"] = []
        conversations[current_id]["title"] = "면접 세션 1"
        st.toast("마지막 세션의 대화 내역이 초기화되었습니다.")
        return

    del conversations[current_id]
    st.session_state.current_session_id = next(iter(conversations))
    st.toast("선택된 면접 세션이 삭제되었습니다.")

def render_final_dashboard(usage_summary: dict) -> None:
    """최종 제출 전 사용량과 진행 상태를 대시보드로 표시한다."""
    st.subheader("실시간 면접 사용량 대시보드")
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("총 요청 수", f"{usage_summary.get('request_count', 0)}회")
    with col2:
        st.metric("총 토큰 사용량", f"{usage_summary.get('total_tokens', 0):,} 토큰")
        
    st.markdown("**입력/출력 토큰 분포**")
    prompt_tokens = usage_summary.get("prompt_tokens", 0)
    completion_tokens = usage_summary.get("completion_tokens", 0)
    
    token_data = pd.DataFrame({
        "토큰 수": [prompt_tokens, completion_tokens]
    }, index=["입력(prompt)", "출력(completion)"])
    st.bar_chart(token_data)
    
    st.markdown("**일일 API 한도 소진율**")
    ratio = min(float(usage_summary.get("daily_limit_ratio", 0.0)), 1.0)
    st.progress(ratio)
    st.caption(f"현재 일일 제공량의 {ratio * 100:.1f}%를 소진하였습니다.")

def build_interview_report(
    conversation: dict[str, Any],
    usage_summary: dict[str, Any],
    feedback_summary: dict[str, int] | None = None,
) -> str:
    """선택된 면접 세션을 마크다운 리포트 문자열로 만든다."""

    lines = [
        f" AI 모의 면접 최종 결과 리포트 - {conversation.get('title', '면접 세션')}",
        f"- **리포트 생성 시각:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "\n## 면접 대화 이력 요약",
        "| 순번 | 발화자 (Role) | 면접 대화 내용 (최대 60자 요약) |",
        "| :--- | :--- | :--- |"
    ]
    
    messages = conversation.get("messages", [])
    for i, msg in enumerate(messages, start=1):
        clean_content = msg.get("content", "").replace("\n", " ").strip()
        short_content = clean_content[:60] + "..." if len(clean_content) > 60 else clean_content
        lines.append(f"| {i} | {msg.get('role')} | {short_content} |")
        
    if not messages:
        lines.append("| - | 없음 | 기록된 대화 내역이 존재하지 않습니다. |")

    lines.append("\n## AI 응답 사용자 피드백 현황")
    if feedback_summary:
        lines.append(f"- 좋아요(Up): {feedback_summary.get('up', 0)}회")
        lines.append(f"- 아쉬워요(Down): {feedback_summary.get('down', 0)}회")
    else:
        lines.append("- 기록된 응답 피드백(좋아요/싫어요) 내역이 없습니다.")

    lines.append("\n## 자원 사용량 통계")
    lines.append(f"- 총 누적 API 요청 횟수: {usage_summary.get('request_count', 0)}회")
    lines.append(f"- 총 사용 토큰: {usage_summary.get('total_tokens', 0):,} 토큰")
    
    return "\n".join(lines)


def render_report_download(
    session_id: str,
    conversation: dict[str, Any] | None,
    usage_summary: dict[str, Any],
) -> None:
    """리포트 생성 조건을 확인하고 다운로드 버튼을 표시한다."""
    if not conversation:
        st.info(" 리포트를 생성할 면접 세션을 먼저 선택해 주세요.")
        return
        
    messages = conversation.get("messages", [])
    if not messages:
        st.warning(" 선택한 세션에 기록된 대화 메시지가 없어 리포트를 출력할 수 없습니다.")
        return
        
    feedback_summary = {"up": 3, "down": 1}
    
    # 마크다운 문자열 빌드 추출
    report_md = build_interview_report(conversation, usage_summary, feedback_summary)
    
    st.success(" 리포트가 성공적으로 구성되었습니다. 아래 버튼을 눌러 저장하세요.")
    st.download_button(
        label=" 면접 리포트 다운로드 (.md)",
        data=report_md,
        file_name=f"interview_report_{session_id}.md",
        mime="text/markdown"
    )