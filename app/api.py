
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from app.auth import authenticate
from app.agent import ask_agent
from app.audit import log_event

app = FastAPI(title="Secure Knowledge Assistant")


class AskRequest(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/ask")
def ask(
    request: AskRequest,
    authorization: str | None = Header(default=None)
):
    try:
        team = authenticate(authorization)
    except HTTPException:
        log_event("unknown", "ask", request.question, "unauthorized")
        raise

    try:
        result = ask_agent(request.question, team)
        outcome = "refused" if result.get("refused") else "success"
        log_event(team, "ask", request.question, outcome)
        return result
    except Exception:
        log_event(team, "ask", request.question, "error")
        raise HTTPException(
            status_code=500,
            detail="Unable to process the request."
        )
