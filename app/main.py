import pathlib
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .orchestrator import Conversation

app = FastAPI(title="Ethicly conversational campaign demo")
SESSIONS: dict[str, Conversation] = {}   # in memory: fine for a demo


class ChatIn(BaseModel):
    session_id: str | None = None
    message: str


@app.post("/api/chat")
def chat(body: ChatIn):
    sid = body.session_id or str(uuid.uuid4())
    conv = SESSIONS.get(sid)
    if conv is None:
        conv = SESSIONS[sid] = Conversation()
    reply = conv.send(body.message)
    return {"session_id": sid, "reply": reply,
            "draft": conv.draft.model_dump(), "missing": conv.draft.missing_fields()}


@app.post("/api/confirm/{sid}")
def confirm(sid: str):
    conv = SESSIONS.get(sid)
    if conv is None:
        raise HTTPException(404, "Unknown session")
    if conv.draft.missing_fields():
        raise HTTPException(400, {"missing": conv.draft.missing_fields()})
    return {"status": "submitted_for_review", "campaign": conv.draft.model_dump()}


STATIC_DIR = pathlib.Path(__file__).parent.parent / "static"
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
