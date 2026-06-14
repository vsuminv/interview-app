import os   
import json
from collections.abc import AsyncIterator
from dotenv import load_dotenv
from fastapi import APIRouter
from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI
from openai import RateLimitError
from openai import APIError
from pydantic import BaseModel
from pydantic import Field

from backend.roles import get_system_prompt
from backend.sessions import (
    add_message,
    clear_session,
    create_session,
    get_history,
    get_session_role,
    set_session_role,
)
# from backend.usage import record_usage

load_dotenv()

router = APIRouter(prefix="/chat", tags=["chat"])

class InterviewStreamRequest(BaseModel):
    """면접 코치 '/chat/stream' 엔드포인트가 받는 요청 모델입니다."""
    question: str = Field(...,min_length = 1,description = "면접관이 제시한 질문입니다.",examples=["자기소개를 해 주세요."])
    answer :str = Field(...,min_length = 1,description = "지원자가 입력한 답변입니다.",examples=["안녕하세요. 저는..."])
    role :str = Field(default="technical",description = "면접관 유형입니다. friendly, technical, personality, pressure 중 하나를 사용합니다.",examples=["technical"])
    session_id : str | None = Field(default=None, description="UUID 기반 면접 세션 ID입니다.")
    model:str = Field(default="gpt-4o-mini", description="사용할 OpenAI 모델명입니다.")

# 응답 모델
class SessionCreateResponse(BaseModel):
    session_id: str
    role: str

# 세션 생성 요청 모델
class SessionCreateRequest(BaseModel):
    role: str = Field(default="technical", description="초기 면접관 유형")

class HistoryResponse(BaseModel):
    session_id: str
    messages: list[dict[str, str]]
    role: str
    message_count: int

ALLOWED_ROLES = {"friendly", "technical", "personality", "pressure"}

class RoleUpdateRequest(BaseModel):
    role: str = Field(..., description="변경할 면접관 유형 (friendly · technical · personality · pressure)")

class RoleUpdateResponse(BaseModel):
    session_id: str
    role: str
    message: str

def get_interview_openai_client() -> AsyncOpenAI:
    """환경변수에서 OPENAI_API_KEY를 읽어 AsyncOpenAI 클라이언트를 만듭니다."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY in not configured")
    return AsyncOpenAI(api_key=api_key)

def sse_data(payload:dict[str,str]) -> str:
    """dict payload를 SSE data 이벤트 문자열로 변환"""
    body = json.dumps(payload, ensure_ascii=False)
    return f"data: {body}\n\n"

async def interview_event_generator(request:InterviewStreamRequest)->AsyncIterator[str]:

    """면접 코치 피드백을 SSE data 이벤트로 스트리밍합니다.
        작성 흐름:
        1. get_interview_openai_client() 를 호출해 client 를 얻는다.
        2. ROLE_PROMPTS 에서 request.role 에 맞는 system_prompt 를 꺼낸다.(없으면 "technical" 사용)
        3. client.chat.completions.create(..., stream=True) 로 스트림을 연다. messages 는 [system_prompt, user 메시지(질문+답변)] 두 개다.
        4. async for chunk in stream: 으로 순회하며 delta.content 가 있을 때만 f"data: {delta.content}\n\n" 를 yield 한다.
        5. 순회 완료 후 "data: [DONE]\n\n" 을 yield 한다.
        """
    client = get_interview_openai_client()
    try:
        system_prompt = get_system_prompt(request.role)
    except KeyError:
        system_prompt = get_system_prompt("technical")

    #세션 이력 연결:
    history = []
    if request.session_id:
        try:
            history = get_history(request.session_id)
        except KeyError:
            raise HTTPException(status_code=404, detail="session not found")

    user_content = (
        f"[면접 질문]\n{request.question}\n\n"
        f"[지원자 답변]\n{request.answer}\n\n"
        "위 답변을 면접관 역할에 맞게 평가하고 개선 피드백을 제공해 주세요."
    )
    try:
        stream = await client.chat.completions.create(
        model=request.model,
        temperature=0.7,
        stream=True,
        messages= [
                {"role" : "system", "content" : system_prompt},
                *history,
                {"role" : "user", "content" : user_content},
                
            ]
        )

        async for chunk in stream:
            delta = chunk.choices[0].delta
            token = delta.content or ""
            if not token:
                continue
            yield sse_data({"token": token})
        # stream=True + stream_options={"include_usage": True} 
        # record_usage(request.session_id, last_chunk.usage)
        yield "data: [DONE]\n\n"
    except RateLimitError:
        raise HTTPException(status_code=429, detail="RateLimitError")
    except APIError:
        raise HTTPException(status_code=502, detail="APIError")

@router.post("/stream")
async def interview_stream(request:InterviewStreamRequest) -> StreamingResponse:
    """면접관 유형에 맞는 피드백을 SSE 형식으로 스트리밍합니다."""
    return StreamingResponse(
        interview_event_generator(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control" : "no-cache",
            "X-Accel-Buffering" : "no"
        }
    )

@router.post("/session/create", response_model=SessionCreateResponse)
async def create_interview_session(body: SessionCreateRequest) -> SessionCreateResponse:
    session_id = create_session(body.role)
    return SessionCreateResponse(session_id=session_id, role=body.role) 

@router.get("/session/{session_id}/history", response_model=HistoryResponse)
async def get_interview_history(session_id: str) -> HistoryResponse:
    """세션 ID 로 면접 이력을 조회합니다."""
    try:
        messages = get_history(session_id)
        role = get_session_role(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="session not found")

    return HistoryResponse(
        session_id=session_id,
        messages=messages,
        role=role,
        message_count=len(messages),
    )

@router.patch("/session/{session_id}/role", response_model=RoleUpdateResponse)
async def update_interview_role(session_id: str, body: RoleUpdateRequest):
    """면접관 유형 변경"""
    if body.role not in ALLOWED_ROLES:
        raise HTTPException(status_code=400, detail="role not found")
    else:
        try:
            set_session_role(session_id, body.role)
        except KeyError:
            raise HTTPException(status_code=404, detail="session not found")
        return RoleUpdateResponse(
            session_id=session_id,
            role=body.role,
            message="면접관 유형이 성공적으로 변경되었습니다."
        )
