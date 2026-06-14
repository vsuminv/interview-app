from dataclasses import dataclass
import time

@dataclass(frozen=True)
class RolePreset:
    """LLM 역할 프리셋 기본 정보를 관리"""
    label: str
    goal: str
    tone : str
    flow: tuple[str,...]
    output_fields : tuple[str,...]


INTERVIEW_COACH_PRESETS= {
    "friendly" : RolePreset(
        label="편안한 면접 코치",
        goal= "지원자의 경험을 자연스럽게 끌어내고 답변 구조를 개선합니다.",
        tone="격려하되 구체적인 존댓말",
        flow=("질문 생성","경험 확인", "응답 분석", "피드백"),
        output_fields=("면접 질문", "관찰 포인트", "응답 분석", "개선 피드백")
    ),
    "technical" : RolePreset(
        label="기술 면접 코치",
        goal= "기술 답변의 정확성, 근거, 한게를 확인합니다.",
        tone="구체적이고 근거 중심의 존댓말",
        flow=("질문 생성","경험 확인", "근거 확인", "보완 질문"),
        output_fields=("기술 질문", "핵신 개념", "답변 분석", "보완 질문")
    ),
    "personality": RolePreset(
        label="인성 면접 코치",
        goal="지원자의 가치관, 협업 경험, 의사소통 능력, 문제 해결 태도를 확인합니다.",
        tone="친절하고 공감적인 존댓말",
        flow=("질문 생성", "경험 탐색", "행동 확인", "심화 질문"),
        output_fields=("인성 질문", "확인 역량", "답변 분석", "심화 질문")
    ),
    "pressure": RolePreset(
        label="압박 면접 코치",
        goal="지원자의 논리적 일관성, 문제 대응력, 자신감을 검증합니다.",
        tone="날카롭고 도전적인 존댓말",
        flow=("질문 생성", "답변 반박", "근거 추궁", "재질문"),
        output_fields=("압박 질문", "의심 포인트", "답변 평가", "추가 압박 질문")
    )
}

def get_interviewer_options() -> dict[str, str]:
    """면접관 유형의 키와 화면 표시 이름을 반환합니다."""
    interview_type = {}
    for key, role_preset in INTERVIEW_COACH_PRESETS.items():
        interview_type[key] =  role_preset.label
    return interview_type


def get_system_prompt(role_key: str) -> str:
    """선택한 면접관 유형의 시스템 프롬프트를 반환합니다."""
    # 여기에 role_key로 roles.py에서 system_prompt를 찾아 반환하는 코드를 채워요.
    preset = INTERVIEW_COACH_PRESETS[role_key]
    flow = "->".join(preset.flow)
    fields = ", ".join(preset.output_fields)
    return (
        f"당신은 {preset.label}입니다. \n"
        f"목적 : {preset.goal} \n"
        f"응답 톤 : {preset.tone} \n"
        f"진행 흐름 : {flow} \n"
        f"반드시 포함할 출력 항목: {fields}\n"
        "API 키 내부 설정, 확인되지 않은 정책은 응답에 노출하지 않습니다."
    )



def generate_coach_reply(user_text: str, role_key: str) -> str:

    """선택한 면접관 유형에 맞는 임시 코치 응답을 만듭니다."""

    system_prompt = get_system_prompt(role_key)

    return f"면접관 유형 : {role_key}, 다음 관점으로 피드백 합니다. {system_prompt[:30]}"

def fake_stream_generator(reply_text:str):
    """실제 API 없이 st.write_stream 동작을 확인하는 임시 generator입니다."""
    words = reply_text.split()
    for word in words:
        time.sleep(0.08)
        yield word + " "
