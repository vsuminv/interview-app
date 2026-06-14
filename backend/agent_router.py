from __future__ import annotations
import json
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel
from pydantic import Field
from fastapi.responses import StreamingResponse

from backend.resume_agents import triage_agent
from agents import Runner




router = APIRouter(prefix="/agents", tags=["agents"])


class InterviewAgentRequest(BaseModel):
    """면접 에이전트 스트림 요청 값을 담습니다."""
    message : str = Field(...,min_length=1)
    model: str = "gpt-5.4-nano"
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    mode: Literal["single", "multi"] = Field(default="single")


async def run_interview_agent_stream(message: str, mode: str):
    """면접 질문을 에이전트 스트림으로 실행합니다."""
    agent = triage_agent if mode == "multi" else triage_agent
    try:
        stream_result = Runner.run_streamed(agent, message)

        if hasattr(stream_result, "stream_text_deltas"):
            # openai-agents 최신 버전: 텍스트 델타만 추출
            async for text_delta in stream_result.stream_text_deltas():
                if text_delta:
                    body = json.dumps({"delta": text_delta}, ensure_ascii=False)
                    yield f"data: {body}\n\n"
        else:
            # 폴백: stream_events()에서 직접 텍스트 추출
            async for event in stream_result.stream_events():
                if hasattr(event, "data"):
                    data = event.data
                    if hasattr(data, "delta") and isinstance(data.delta, str) and data.delta:
                        body = json.dumps({"delta": data.delta}, ensure_ascii=False)
                        yield f"data: {body}\n\n"
    except Exception as exc:
        body = json.dumps({"error": str(exc)[:300]}, ensure_ascii=False)
        yield f"data: {body}\n\n"
    yield "data: [DONE]\n\n"

async def iter_agent_events(agent_stream):
    """에이전트 원본 스트림 이벤트를 프론트엔드가 파싱하기 좋은 구조화된 SSE 형식으로 정리합니다."""
    async for event in agent_stream:
        if isinstance(event, ResponseTextDeltaEvent):
            yield sse_data({"type": "token", "delta": event.delta})
            
        elif isinstance(event, RunItemStreamEvent):
            yield sse_data({"type": "status", "label": f"running_{event.item.name if hasattr(event.item, 'name') else 'task'}"})
            
        elif hasattr(event, "name") and "handoff" in str(event.name).lower():
            yield sse_data({"type": "status", "label": "handoff_detected"})
            
    yield "data: [DONE]\n\n"

def sse_data(payload:dict[str,str]) -> str:
    """dict payload를 SSE data 이벤트 문자열로 변환"""
    body = json.dumps(payload, ensure_ascii=False)
    return f"data: {body}\n\n"


@router.post("/stream")
async def stream_interview_agent_endpoint(request: InterviewAgentRequest) -> StreamingResponse:
    """면접 에이전트의 스트리밍 응답을 SSE로 전달합니다."""
    return StreamingResponse(
        run_interview_agent_stream(request.message, request.mode),
        media_type="text/event-stream"
    )
