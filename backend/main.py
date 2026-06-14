from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware # CORS 보안 설정
import os
from backend import interview_router
from backend import agent_router

app = FastAPI(title="Interview Support Chatbot API")

app.include_router(interview_router.router)
app.include_router(agent_router.router)

@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}