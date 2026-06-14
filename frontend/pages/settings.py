import streamlit as st
import os
import httpx
from dotenv import load_dotenv
from frontend.api_client import stream_interview_message

load_dotenv()

st.title("설정")
st.caption("면접 코치 앱 전체에서 공유할 설정을 관리합니다.")

ROLE_PRESETS={
    "편안한 면접 코치" : "당신은 편안한 면접 코치입니다. 지원자의 경험을 자연스럽게 끌어내고 답변 구조를 개선합니다.",
    "기술 면접 코치" : "당신은 기술 면접 코치입니다. 기술 답변의 정확성, 근거, 한게를 확인합니다",
    "인성 면접 코치" : "당신은 인성 면접 코치입니다. 지원자의 가치관, 협업 경험, 의사소통 능력, 문제 해결 태도를 확인합니다.",
    "압박 면접 코치" : "당신은 압박 면접 코치입니다. 지원자의 논리적 일관성, 문제 대응력, 자신감을 검증합니다.",
        
}

# settings 키워드가 없을 때만 기본값을 만듦
if "settings" not in st.session_state:
    st.session_state.settings = {
        "model" : "gpt-5.4-nano",
        "temperature" : 0.7,
        "system_prompt" : ROLE_PRESETS["편안한 면접 코치"],
        "role_preset" : "편안한 면접 코치"
    }
# settings = st.session_state.settings 
# selected_role = st.selectbox("역할 프리셋", list(ROLE_PRESETS.keys()), index=list(ROLE_PRESETS.keys()).index(settings.get("role_preset","편안한 면접 코치")))


def ensure_settings() -> dict:
    """OPENAI_API_KEY 확인"""
    api_key = os.getenv("OPENAI_API_KEY")
    return {"status": "true" if api_key else "false"}

settings = st.session_state.settings

selected_model = st.selectbox("LLM 엔진 모델", ["gpt-4o-mini", "gpt-4o"], index=0)
selected_temperature = st.slider("생성 온도 (Temperature)", min_value=0.0, max_value=2.0, value=float(settings.get("temperature", 0.7)), step=0.1)
selected_role = st.selectbox("역할 프리셋", list(ROLE_PRESETS.keys()), index=list(ROLE_PRESETS.keys()).index(settings.get("role_preset", "편안한 면접 코치")))

# 현재 저장된 역할과 새로 고른 역할이 다르면 프리셋 초안을 보여준다.
default_prompt = (
    ROLE_PRESETS[selected_role]
    if selected_role != settings.get("role_preset")
    else settings.get("system_prompt",ROLE_PRESETS[selected_role])
)
edited_prompt = st.text_area("시스템 프롬프트", value=default_prompt, height=150)

if st.button("프롬프트 설정 저장"):
    st.session_state.settings["model"] = selected_model
    st.session_state.settings["temperature"] = selected_temperature
    st.session_state.settings["role_preset"] = selected_role
    st.session_state.settings["system_prompt"] = edited_prompt
    st.success("프롬프트 설정을 저장했습니다.")

st.json(
    {
        "role_preset" : st.session_state.settings["role_preset"],
        "system_prompt" : st.session_state.settings["system_prompt"]
    }
)

st.write('현재 세팅스:', st.session_state.settings)
