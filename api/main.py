# api/main.py
from __future__ import annotations
import uuid
from typing import Optional, Dict, Any
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from utils.log_handler import fetch_logs
from agent.agent import quick_analyze, detailed_analyze

load_dotenv()

app = FastAPI(title="AI API Support Chatbot")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

# very simple in-memory session state
SESSIONS: Dict[str, Dict[str, Any]] = {}   # {session_id: {"stage": str, "issue": str}}

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    transaction_id: Optional[str] = None

class ChatResponse(BaseModel):
    session_id: str
    response: str
    follow_up: Optional[str] = None
    stage: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    # ensure session
    sid = req.session_id or str(uuid.uuid4())
    if sid not in SESSIONS:
        SESSIONS[sid] = {"stage": "initial", "issue": None}
    stage = SESSIONS[sid]["stage"]

    # --- Stage machine ---
    # Stage 1: first user message -> quick analysis (no logs)
    if stage == "initial":
        SESSIONS[sid]["issue"] = req.message
        summary = quick_analyze(req.message)
        SESSIONS[sid]["stage"] = "confirm"
        return ChatResponse(
            session_id=sid,
            response=summary,
            follow_up="Would you like a detailed analysis using transaction logs? (yes/no)",
            stage="confirm",
        )

    # Stage 2: confirm yes/no
    if stage == "confirm":
        msg = req.message.strip().lower()
        if msg in {"yes", "y", "yeah", "yep", "please", "sure"}:
            SESSIONS[sid]["stage"] = "awaiting_tx"
            return ChatResponse(
                session_id=sid,
                response="Great. Please provide the transaction ID so I can inspect the logs.",
                stage="awaiting_tx",
            )
        if msg in {"no", "n", "nope", "not now"}:
            SESSIONS.pop(sid, None)
            return ChatResponse(session_id=sid, response="Okay! Ping me if you need deeper analysis.", stage="done")
        # if unclear, ask again
        return ChatResponse(
            session_id=sid,
            response="Please reply with 'yes' to proceed with log-based analysis, or 'no' to finish.",
            stage="confirm",
        )

    # Stage 3: awaiting transaction id -> run detailed analysis
    if stage == "awaiting_tx":
        tx = req.transaction_id or req.message.strip()  # allow user to paste TX in the message box
        if not tx:
            return ChatResponse(
                session_id=sid,
                response="I need a transaction ID to continue. Please provide it.",
                stage="awaiting_tx",
            )
        logs = fetch_logs(tx)
        result = detailed_analyze(SESSIONS[sid]["issue"], logs)
        SESSIONS.pop(sid, None)  # end session
        return ChatResponse(session_id=sid, response=result, stage="done")

    # Fallback
    return ChatResponse(session_id=sid, response="Let's start again — tell me your issue.", stage="initial")
