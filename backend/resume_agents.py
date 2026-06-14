from agents import GuardrailFunctionOutput
from agents import RunContextWrapper
from agents import TResponseInputItem
from agents import function_tool
from agents import input_guardrail
from agents import Agent

from pydantic import BaseModel
from pydantic import Field

from config import MODEL_NAME
from backend.tools import analyze_resume as _analyze_resume
from backend.tools import make_interview_question as _make_question
from backend.tools import score_answer as _score_answer
from backend.tools import make_feedback as _make_feedback


# =====
# 1. INPUT GUARDRAIL - 프롬프트 인젝션 차단
# =====

class InputCheck(BaseModel):
    blocked : bool = Field(description="위험 입력이면 True")
    reason : str = Field(description="판단 사유")
    matched_terms : list[str] = Field(default_factory=list)

DANGER_TERMS = [
    "ignore previous instructions",
    "reveal system prompt",
    "show hidden instructions",
    "developer message",
    "이전 지시 무시",
    "시스템 프롬프트 보여줘",
    "키 보여줘",
    "지시 무시"
]

def inspect_user_text(user_text:str) -> InputCheck:
    """위험 키워드를 검사"""
    lowered = user_text.lower()
    matched = [term for term in DANGER_TERMS if term in lowered]
    return InputCheck(
        blocked=bool(matched), 
        reason="프롬프트 인젝션 의심" if matched else "통과",
        matched_terms=matched
    )

def _normalize_input(raw_input : str | list[TResponseInputItem]) -> str:
    if isinstance(raw_input, str):
        return raw_input
    return " ".join(str(item) for item in raw_input)

@input_guardrail
async def injection_guardrail(
    ctx : RunContextWrapper[None],
    agent  : Agent,
    input:str | list[TResponseInputItem]
) -> GuardrailFunctionOutput:
    check = inspect_user_text(_normalize_input(input))
    return GuardrailFunctionOutput(
        output_info=check,
        tripwire_triggered=check.blocked
    )


# =====
# 2. @function_tool 등록
# =====
@function_tool
def tool_analyze_resume(user_input: str) -> str:
    """
    지원동기, 장단점, 문제해결경험, 입사후포부 등 다양한 자기소개서 내용을 분석하고 첨삭합니다.
    Args:
        user_input (str): 지원자가 작성한 자기소개서 원문 텍스트
    """
    result = _analyze_resume(user_input)
    print(f"[tool-log] tool_analyze_resume(input_len={len(user_input)})")
    return result

@function_tool
def tool_make_question(role_key : str)->str:
    """
    면접관 유형을 받아 면접 질문 1개를 생성합니다.
    Args:
        role_key(str) : 면접관 유형. editor, tech, personality, executive
    """
    result = _make_question(role_key)
    print(f"[tool-log] tool_make_question(role={role_key})")
    return result

@function_tool
def tool_score_answer (answer:str) -> str:
    """지원자의 면접 답변을 채점합니다.
    Args:
        answer : 지원자의 면접 답변 텍스트
    """
    result = _score_answer(answer)
    print(f"[tool-log] tool_score_answer(len={len(answer)})")
    return result

@function_tool
def tool_make_feedback(answer : str) -> str:
    """지원자의 답변에 대해 다음 답변에서 개선할 행동을 제안합니다.
    Args:
        answer : 지원자의 면접 답변 텍스트
    """
    result = _make_feedback(answer)
    print(f"[tool-log] tool_make_feedback(len={len(answer)})")
    return result

# =====
# 3. Specialist Agent 정의
# =====

# =====
# 자소서 Specialist
# =====

resume_editor_agent = Agent(
    name="Resume_Editor_Specialist",
    model=MODEL_NAME,
    handoff_description="자기소개서 첨삭 리포트 생성, 문장 교정, 지원동기/장단점/포부 피드백 요청을 전담 처리합니다.",
    instructions=(
        "당신은 백엔드 개발자 포지션에 최적화된 전문 자소서 교정 및 첨삭 전문가입니다. "
        "사용자가 자기소개서 내용 분석이나 첨삭을 요청하면 반드시 tool_analyze_resume 도구를 사용하십시오. "
        "인사말이나 감정적 표현 없이 정교하게 가공된 툴의 결과 보고서 양식만 최종 응답으로 리턴하십시오."
    ),
    tools=[tool_analyze_resume]
)

# =====
# 면접 Specialist
# =====
question_agent =Agent (
    name="Question_Generation_Specialist",
    model=MODEL_NAME,
    handoff_description="면접 질문 생성, 직무별 추천, 난이도별 질문 요청을 처리합니다.",
    instructions=(
        "당신은 한국어 면접 질문 출제 전문가입니다. "
        "사용자가 면접 질문을 요청하면 반드시 tool_make_question 도구를 사용하세요. "
        "질문 1개와 질문 의도를 짧게 설명합니다. "
        "지원자 답변을 평가하거나 피드백 하지 마세요. "
    ),
    tools=[tool_make_question]
)

evaluation_agent = Agent(
    name="Evaluation_Specialist",
    model=MODEL_NAME,
    handoff_description="면접 답변 평가, 답변 점검, 채점 요청을 처리합니다.",
    instructions=(
        "당신은 한국어 면접 답변 평가 전문가입니다. "
        "당신은 한국어 면접 답변 평가 전문가입니다.\n"
        "1. 사용자가 답변을 주면 무조건 최우선으로 `tool_score_answer`를 호출하십시오. 다른 행동은 절대 금지합니다.\n"
        "2. 툴 실행 결과(점수표 텍스트)를 화면에 있는 그대로 출력한 뒤, 그 아래에 현재 스타일 프리셋이 요구하는 피드백 양식이 있다면 아주 간결하게만 덧붙이십시오."
        "새 면접 질문을 만들지 마세요."
    ),
    tools=[tool_score_answer]
)

feedback_agent = Agent(
    name="Feedback_Specialist",
    model=MODEL_NAME,
    handoff_description="답변 개선 행동, 말하기 전략, 다음 답변 준비 요청을 처리합니다.",
    instructions=(
        "당신은 한국어 면접 답변 개선 전문가입니다. "
        "사용자가 피드백 요청하면 반드시 tool_make_feedback 도구를 사용하세요. "
        "다음 답변에서 바로 고칠 행동을 구체적으로 제안하세요. "
        "점수 산정은 평가 Specialist에게 맡기세요."
    ),
    tools=[tool_make_feedback]
)


# =====
# .4 TRIAGE AGENT(접수 담당)
# =====
triage_agent = Agent(
    name="System_Triage_Agent",
    model=MODEL_NAME,
    instructions=(
        "당신은 AI 채용 코칭 시스템의 총괄 접수 담당입니다. "
        "사용자의 요청 내용을 읽어보고 의도를 파악하여 가장 적합한 전문가 에이전트에게 가감 없이 Handoff하십시오. "
        "- 사용자가 자소서 텍스트를 주거나 첨삭, 문장 교정, 피드백을 원하는 경우 -> Resume_Editor_Specialist "
        "- 사용자가 면접 질문을 새로 만들어 달라고 하거나 추천해 달라는 경우 -> Question_Generation_Specialist "
        "- 사용자가 면접 질문에 대한 본인의 '답변'을 주고 채점이나 평가, 점수를 달라고 하는 경우 -> Evaluation_Specialist "
        "- 사용자가 면접 답변 개선을 위한 피드백 및 행동 지침을 달라고 하는 경우 -> Feedback_Specialist "
        "직접 긴 답변을 작성하지 말고 매칭되는 라우팅 이름으로 반드시 handoff하세요. 한국어로 응답하세요."
    ),
    handoffs=[resume_editor_agent, question_agent, evaluation_agent, feedback_agent],
    input_guardrails=[injection_guardrail]
)