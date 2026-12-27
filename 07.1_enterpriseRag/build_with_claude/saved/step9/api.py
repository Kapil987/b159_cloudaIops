"""
The same graph behind a web page. Each box lights up when its step really finishes.

    uv run uvicorn api:api --port 8600      then open http://localhost:8600

The page lets you pick a role. That is only for this demo: in the full app the role comes from the Auth0 login.
"""
import json
import queue
import threading

from fastapi import FastAPI
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from app.access import CAN_READ
from app.documents import decide
from app.graph import ask
from app.store import database

api = FastAPI()


class Question(BaseModel):
    question: str
    role: str
    user: str


@api.get("/")
def page():
    return FileResponse("page.html")


@api.post("/ask")
def ask_live(q: Question):
    """Sends one message to the page after every step, and does not wait for the end."""
    outbox = queue.Queue()

    def run():
        try:
            role = q.role if q.role in CAN_READ else "public"
            result = ask(q.question, role, q.user, lambda name, update: outbox.put({
                "step": name, "blocked": update.get("blocked", False), "route": update.get("route"),
                "sources": [c["source"] for c in update.get("found", [])],
            }))
            outbox.put({"answer": result["answer"]})
        except Exception as error:
            outbox.put({"answer": f"Something went wrong: {type(error).__name__}"})
        outbox.put(None)

    def messages():
        threading.Thread(target=run, daemon=True).start()
        while (message := outbox.get()) is not None:
            yield f"data: {json.dumps(message)}\n\n"

    return StreamingResponse(messages(), media_type="text/event-stream")


@api.get("/documents")
def documents():
    with database() as db:
        return [dict(d) for d in db.execute("SELECT id, name, version, access, status FROM documents ORDER BY id DESC")]


@api.post("/documents/{document_id}/{action}")
def decide_document(document_id: int, action: str, role: str):
    return {"message": decide(document_id, role, action == "approve")}
