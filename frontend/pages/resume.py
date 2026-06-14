import streamlit as st
import httpx
from frontend.api_client import stream_resume_message

settings = st.session_state.get("settings", {})


def read_resume_text(uploaded_file):
    """업로드된 이력서 파일에서 면접 질문 생성용 텍스트를 준비합니다."""
    if uploaded_file is None:
        return None
    try:
        file_text = uploaded_file.read().decode("utf-8")
        if not file_text.strip():
            st.warning("파일 내용이 비어 있습니다.")
            return None
        return file_text
    except UnicodeDecodeError:
        st.error("utf-8로 읽을 수 없는 파일입니다. .txt 파일로 다시 시도하세요.")
        return None


def stream_agent_response(prompt: str) -> str:
    """에이전트에 프롬프트를 보내고 스트리밍 응답을 누적해 반환합니다."""
    result_text = ""
    result_box = st.empty()
    try:
        for token in stream_resume_message(prompt):
            result_text += token
            result_box.markdown(result_text + "▌")
        result_box.markdown(result_text)
    except RuntimeError as exc:
        st.error(str(exc))
    except httpx.ConnectError:
        st.error("백엔드 서버에 연결할 수 없습니다. uvicorn 실행 상태를 확인하세요.")
    except httpx.HTTPStatusError as exc:
        st.error(f"분석 요청이 실패했습니다. ({exc.response.status_code})")
    return result_text


def save_resume_question_state(file_name: str, questions: list[str]) -> None:
    """이력서 기반 질문 생성 결과를 세션 상태에 저장합니다."""
    st.session_state.resume_file_name = file_name
    st.session_state.resume_questions = questions
    st.session_state.resume_question_count = len(questions)
    st.session_state.resume_step4b_done = bool(questions)


def render_resume_dashboard() -> None:
    """이력서 기반 질문 생성 결과를 대시보드로 표시합니다."""
    q_count = st.session_state.get("resume_question_count", 0)
    questions = st.session_state.get("resume_questions", [])

    st.metric(label="생성된 질문 수", value=f"{q_count} 개")
    progress_percent = min(q_count / 10, 1.0)
    st.progress(progress_percent)

    if questions:
        lengths = [len(q) for q in questions]
        chart_data = {
            "30자 이하": sum(1 for l in lengths if l <= 30),
            "31~60자": sum(1 for l in lengths if 30 < l <= 60),
            "60자 초과": sum(1 for l in lengths if l > 60),
        }
        st.bar_chart(chart_data)


# ─── UI ───

st.title("이력서 분석")
st.caption(f"현재 질문 역할: {settings.get('role_preset', '기술 면접')}")
st.info(
    "💡 **사용 방법**\n"
    "- **이력서 첨삭**: 업로드한 자기소개서의 강점·약점·교정 문장을 AI가 분석합니다.\n"
    "- **면접 질문 생성**: 이력서 내용을 바탕으로 맞춤형 면접 질문을 만들어 줍니다."
)

uploaded_file = st.file_uploader("이력서 텍스트 파일을 업로드하세요 (.txt)", type=["txt"])
resume_text = read_resume_text(uploaded_file)

if resume_text:
    st.write(f"선택한 파일: **{uploaded_file.name}**")
    st.text_area("읽은 텍스트 미리보기", resume_text, height=180)

    tab1, tab2 = st.tabs(["📝 이력서 첨삭", "❓ 면접 질문 생성"])

    with tab1:
        st.subheader("이력서 첨삭")
        st.caption("자소서 문항 성격 파악 → 종합 점수 → 잘한 점 → 부족한 점 → Before/After 교정 문장 순서로 분석합니다.")

        if st.button("이력서 첨삭 시작", use_container_width=True, key="btn_analyze"):
            prompt = f"다음 자기소개서를 분석하고 첨삭해주세요:\n\n{resume_text}"
            with st.spinner("분석 중..."):
                result = stream_agent_response(prompt)
            if result:
                st.session_state.resume_analysis_result = result
                st.success("첨삭 완료!")

        if st.session_state.get("resume_analysis_result"):
            with st.expander("이전 첨삭 결과 보기", expanded=False):
                st.markdown(st.session_state.resume_analysis_result)

    with tab2:
        st.subheader("맞춤형 면접 질문 생성")
        st.caption("이력서 내용을 기반으로 맞춤 면접 질문을 생성합니다.")

        role_hint = settings.get("role_preset", "기술 면접")
        question_count = st.number_input(
            "생성할 질문 수", min_value=1, max_value=10, value=5, step=1
        )

        if st.button("면접 질문 생성", use_container_width=True, key="btn_question"):
            prompt = (
                f"다음 이력서를 참고하여 {role_hint} 면접 질문 {question_count}개를 만들어주세요. "
                f"질문은 번호를 붙여 목록으로 작성해주세요:\n\n{resume_text}"
            )
            with st.spinner("질문 생성 중..."):
                result = stream_agent_response(prompt)

            if result:
                lines = [l.strip() for l in result.split("\n") if l.strip()]
                questions = [l for l in lines if l and l[0].isdigit()] or lines
                save_resume_question_state(uploaded_file.name, questions)
                st.success("질문 생성 완료!")

        if st.session_state.get("resume_questions"):
            st.subheader("생성된 맞춤형 면접 질문")
            for i, q in enumerate(st.session_state.resume_questions, 1):
                st.markdown(f"**Q{i}.** {q}")

else:
    st.info("이력서 파일을 업로드해 주세요.")

st.divider()
if st.session_state.get("resume_questions"):
    with st.expander("📊 질문 분석 대시보드", expanded=False):
        render_resume_dashboard()
