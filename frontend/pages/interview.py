import streamlit as st
import httpx
from frontend.api_client import stream_interview_message
from backend.roles import get_interviewer_options

settings = st.session_state.get("settings", {})

ROLE_LABELS = {
    "friendly": "편안한 면접 코치",
    "technical": "기술 면접 코치",
    "personality": "인성 면접 코치",
    "pressure": "압박 면접 코치",
}

WELCOME_MESSAGE = """\
안녕하세요! AI 면접 코치입니다. 아래 예시를 참고해 원하는 기능을 자유롭게 입력하세요.

| 기능 | 입력 예시 |
|------|----------|
| 📝 질문 생성 | `기술 면접 질문 1개 만들어줘` |
| ⭐ 답변 채점 | `제 답변 채점해줘: 저는 3년간 Python 백엔드를 개발했고...` |
| 🔄 피드백 | `제 답변에 피드백 주세요: 팀 갈등이 생겼을 때 저는...` |
| 📄 자소서 첨삭 | `제 자소서를 첨삭해줘: 저는 성실함이 강점이며...` |

> 💡 사이드바에서 면접관 유형(4종)을 선택하면 그 역할에 맞게 응답합니다.\
"""


def initialize_messages() -> None:
    """대화 기록이 없을 때 웰컴 가이드 메시지를 초기화합니다."""
    if "messages" not in st.session_state:
        st.session_state.messages = []

    if not st.session_state.messages:
        st.session_state.messages = [{"role": "assistant", "content": WELCOME_MESSAGE}]

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])


def handle_user_input(user_text: str, selected_role: str, chat_mode: str) -> None:
    """사용자 입력을 받아 에이전트에 요청하고 스트리밍 응답을 표시합니다."""
    st.session_state.messages.append({"role": "user", "content": user_text})
    with st.chat_message("user"):
        st.markdown(user_text)

    role_label = ROLE_LABELS.get(selected_role, "기술 면접 코치")
    agent_message = f"[면접관 유형: {role_label}]\n{user_text}"

    assistant_text = ""
    with st.chat_message("assistant"):
        message_box = st.empty()
        try:
            for token in stream_interview_message(agent_message, chat_mode=chat_mode, role=selected_role):
                assistant_text += token
                message_box.markdown(assistant_text + "▌")
            message_box.markdown(assistant_text)
        except RuntimeError as exc:
            st.error(str(exc))
        except httpx.HTTPError as exc:
            st.error(f"백엔드 연결 확인: {exc}")

    if assistant_text:
        st.session_state.messages.append({"role": "assistant", "content": assistant_text})


st.title("면접 연습")

with st.sidebar:
    st.header("면접관 설정")
    if "selected_role" not in st.session_state:
        st.session_state.selected_role = "technical"

    selected_role = st.selectbox(
        "면접관 유형 (4종)",
        options=list(get_interviewer_options().keys()),
        format_func=lambda k: get_interviewer_options()[k],
        key="selected_role",
    )

    st.subheader("채팅 모드")
    chat_mode = st.radio(
        "응답 방식",
        options=["멀티에이전트", "일반 챗봇"],
        index=0,
        help="멀티에이전트: /agents/stream (질문생성·채점·피드백·자소서 전담 에이전트) | 일반 챗봇: /interview/stream",
    )

    st.divider()
    st.subheader("💡 사용 예시")
    role_label = ROLE_LABELS.get(selected_role, "기술 면접 코치")

    st.caption("**📝 질문 생성**")
    st.code(f"{role_label} 질문 1개 만들어줘", language=None)

    st.caption("**⭐ 답변 채점** (100점 만점 점수표)")
    st.code("제 답변 채점해줘:\n[여기에 내 답변을 붙여넣기]", language=None)

    st.caption("**🔄 피드백** (STAR 기준 개선 행동 3가지)")
    st.code("제 답변에 피드백 주세요:\n[여기에 내 답변을 붙여넣기]", language=None)

    st.caption("**📄 자소서 첨삭** (강점·약점·교정 문장)")
    st.code("제 자소서를 첨삭해줘:\n[여기에 자소서를 붙여넣기]", language=None)

    st.divider()
    if st.button("🗑️ 대화 초기화", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

initialize_messages()

user_input = st.chat_input("메시지를 입력하세요 (왼쪽 사이드바 예시 참고)")

if user_input:
    handle_user_input(user_text=user_input, selected_role=selected_role, chat_mode=chat_mode)
    st.rerun()
