"""
FastAPI backend for the Skylark Air document assistant.

The user and their roles always come from the signed session token
(app/session.py), never from the request body.

    uvicorn api:app --reload --port 8000
"""
import hashlib
import json
import logging
import queue
import threading
import uuid

# Configured before any app.* import so every module's logger.info/
# logger.exception calls (e.g. app/memory/agentcore_backend.py's
# diagnostic logging) actually reach stdout — Python's root logger
# defaults to WARNING with no handler configured, which silently
# swallows every .info() call project-wide, not just this module's.
logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")

from fastapi import Depends, FastAPI, HTTPException, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from app.config import settings
from app.observability import tracer
from app.agents.graph import rag_agent
from app.auth import exchange_code_for_user, get_login_url, get_logout_url
from app.db import get_connection
from app.guardrails.bedrock import check_input, check_output
from app.memory import recall_memory, save_memory
from app.memory.recent_turns import get_recent_turns, save_recent_turn
from app.session import User, staff_or_manager, create_session_token, current_user, manager_only
from app.storage.queue import send_ingestion_message
from app.storage.s3 import generate_presigned_url, upload_file

app = FastAPI(title="Skylark Air document assistant")

# The frontend is a static HTML/CSS/JS page served by its own nginx
# container (see docker-compose.yml) — a different origin than this API,
# so the browser's fetch()/EventSource calls need CORS allowed. Wide open
# on purpose: this is a course demo with no real auth (see app/auth.py's
# docstring / the original project's design note), not a production
# deployment — don't copy `allow_origins=["*"]` into anything real.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "RAG self-hosted API (live UI edition) is live."}


@app.get("/health")
def health():
    """Checks the dependencies /query actually needs at request time —
    Postgres, Qdrant, Redis, Bifrost — for container-orchestrator
    liveness/readiness probes. Skips S3 (only touched by /upload, and
    a boto3 head_bucket call is slower than the others); use
    test_connections.py for that fuller pre-flight check."""
    checks: dict[str, str] = {}

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("select 1;")
        checks["postgres"] = "ok"
    except Exception as e:
        checks["postgres"] = f"error: {e}"

    try:
        from app.retrieval.vector_store import client as qdrant_client

        qdrant_client.collection_exists(settings.QDRANT_COLLECTION)
        checks["qdrant"] = "ok"
    except Exception as e:
        checks["qdrant"] = f"error: {e}"

    try:
        from app.storage.cache import get_redis

        get_redis().ping()
        checks["redis"] = "ok"
    except Exception as e:
        checks["redis"] = f"error: {e}"

    try:
        import httpx

        # Bifrost's own health address. Asking for /v1/models would fill its log with "list models" rows.
        httpx.get(f"{settings.BIFROST_URL.removesuffix('/v1')}/health", timeout=5.0).raise_for_status()
        checks["bifrost"] = "ok"
    except Exception as e:
        checks["bifrost"] = f"error: {e}"

    healthy = all(status == "ok" for status in checks.values())
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={"status": "ok" if healthy else "degraded", "checks": checks},
    )


class AuthUrlResponse(BaseModel):
    url: str


@app.get("/auth/login-url", response_model=AuthUrlResponse)
def auth_login_url(redirect_uri: str):
    """redirect_uri must be the exact URL the browser is currently on
    (the frontend passes `location.origin + location.pathname`) — Auth0
    checks it against the app's own Allowed Callback URLs list, and
    exchange_code_for_user() below checks it matches whatever was used
    here for this same login attempt."""
    return AuthUrlResponse(url=get_login_url(redirect_uri))


@app.get("/auth/logout-url", response_model=AuthUrlResponse)
def auth_logout_url(return_to: str):
    """Ends the Auth0 SSO session, not just this app's local session —
    without this, logging in again would silently reuse the still-active
    Auth0 cookie instead of showing the login form."""
    return AuthUrlResponse(url=get_logout_url(return_to))


class ExchangeRequest(BaseModel):
    code: str
    redirect_uri: str


class ExchangeResponse(BaseModel):
    auth0_sub: str
    email: str | None
    roles: list[str]
    token: str


@app.post("/auth/exchange", response_model=ExchangeResponse)
def auth_exchange(request: ExchangeRequest):
    """Called once, right after Auth0 redirects back to the frontend with
    ?code=... in the URL. Needs AUTH0_CLIENT_SECRET to complete the token
    exchange — that credential never goes to the browser, which is
    exactly why this has to be a server route and not something app.js
    does directly against Auth0's token endpoint."""
    user = exchange_code_for_user(request.code, redirect_uri=request.redirect_uri)
    session = User(auth0_sub=user["auth0_sub"], email=user.get("email"), roles=user.get("roles") or [])
    return ExchangeResponse(**session.model_dump(), token=create_session_token(session))


def _combine_memory_context(memory_context: str, recent_turns: str) -> str:
    """Combines recall_memory()'s semantic long-term context with the
    deterministic recent-raw-turns buffer (app/memory/recent_turns.py) --
    the semantic backend alone can't reliably answer "what was my last
    question"-style meta-questions, both because of its own async
    extraction lag and because semantic search has nothing to anchor a
    question like that against in the first place."""
    if not recent_turns:
        return memory_context
    recent_block = f"Most recent exchange(s) in this conversation (verbatim):\n{recent_turns}"
    if not memory_context:
        return recent_block
    return f"{memory_context}\n\n{recent_block}"


def _result_payload(r: dict) -> dict:
    """Shapes one retrieved-chunk dict for the API response, attaching a
    presigned S3 citation url when the source document has an s3_key
    (documents ingested via ingest.py's local CLI path have none, so those
    chunks get url=None — filename-only display)."""
    return {
        "source": r["source"],
        "text": r["text"],
        "acl": r["acl"],
        "rrf_score": r["rrf_score"],
        "rerank_score": r["rerank_score"],
        "url": generate_presigned_url(r["s3_key"]) if r.get("s3_key") else None,
    }


class QueryRequest(BaseModel):
    query: str


class QueryResponse(BaseModel):
    answer: str
    intent: str
    blocked: bool
    block_message: str | None = None
    blocked_at: str | None = None
    results: list[dict] = []
    # Echoed back so a later POST /feedback can attach a LangSmith score
    # to this exact trace — see submit_feedback() below.
    trace_id: str | None = None


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest, user: User = Depends(current_user)) -> QueryResponse:
    with tracer.span(
        "rag_query",
        input_query=request.query,
        input_user=user.email,
        input_principals=user.principals,
    ) as query_span:
        with tracer.span("guardrail_input", input_query=request.query) as span:
            blocked, message = check_input(request.query)
            span.set_attribute("output_blocked", blocked)
            span.set_attribute("output_message", message)
        if blocked:
            query_span.set_attribute("output_blocked_at", "input_guardrail")
            return QueryResponse(
                answer="", intent="", blocked=True, block_message=message, blocked_at="input_guardrail",
                trace_id=query_span.trace_id,
            )

        with tracer.span("recall_memory", input_user_id=user.auth0_sub) as span:
            memory_context = recall_memory(user.auth0_sub, request.query)
            memory_context = _combine_memory_context(memory_context, get_recent_turns(user.auth0_sub))
            span.set_attribute("output_memory_context", memory_context)

        initial_state = {
            "query": request.query,
            "principals": user.principals,
            "memory_context": memory_context,
            "intent": "",
            "context_chunks": [],
            "retrieved_results": [],
            "answer": "",
        }

        with tracer.span("agent_invoke", input_query=request.query) as span:
            final_state = rag_agent.invoke(initial_state)
            span.set_attribute("output_intent", final_state["intent"])

        query_span.set_attribute("output_intent", final_state["intent"])

        results = final_state["retrieved_results"]
        context_chunks = final_state["context_chunks"]
        answer = final_state["answer"]

        if context_chunks:
            with tracer.span(
                "guardrail_output", input_query=request.query, input_answer=answer
            ) as span:
                blocked, message = check_output(request.query, context_chunks, answer)
                span.set_attribute("output_blocked", blocked)
                span.set_attribute("output_message", message)
            if blocked:
                query_span.set_attribute("output_blocked_at", "output_guardrail")
                return QueryResponse(
                    answer="", intent=final_state["intent"], blocked=True,
                    block_message=message, blocked_at="output_guardrail",
                    trace_id=query_span.trace_id,
                )

        save_memory(user.auth0_sub, request.query, answer)
        save_recent_turn(user.auth0_sub, request.query, answer)

        query_span.set_attribute("output_answer", answer)

        return QueryResponse(
            answer=answer,
            intent=final_state["intent"],
            blocked=False,
            results=[_result_payload(r) for r in results],
            trace_id=query_span.trace_id,
        )


def _sse(event: dict) -> str:
    return f"data: {json.dumps(event)}\n\n"


@app.post("/query/stream")
def query_stream(request: QueryRequest, user: User = Depends(current_user)):
    """Same pipeline as /query above, line for line — the only difference
    is a Server-Sent Event yielded around each real stage as it actually
    runs. The agent-internal nodes (planner/retriever/responder/
    general_chat) are surfaced via `rag_agent.stream(...)`, LangGraph's own
    built-in per-node streaming mode — not a hand-rolled fake timeline.
    Powers the live workflow animation in the new UI; /query is untouched
    and still works exactly as before for any client that doesn't need
    live progress (e.g. curl, the eval scripts)."""

    def generate():
        with tracer.span(
            "rag_query",
            input_query=request.query,
            input_user=user.email,
            input_principals=user.principals,
        ) as query_span:
            yield _sse({"stage": "guardrail_input", "status": "start"})
            with tracer.span("guardrail_input", input_query=request.query) as span:
                blocked, message = check_input(request.query)
                span.set_attribute("output_blocked", blocked)
                span.set_attribute("output_message", message)
            if blocked:
                yield _sse({"stage": "guardrail_input", "status": "blocked", "message": message})
                query_span.set_attribute("output_blocked_at", "input_guardrail")
                yield _sse({
                    "stage": "done", "status": "blocked", "blocked_at": "input_guardrail",
                    "answer": "", "intent": "", "results": [], "block_message": message,
                    "trace_id": query_span.trace_id,
                })
                return
            yield _sse({"stage": "guardrail_input", "status": "done"})

            yield _sse({"stage": "recall_memory", "status": "start"})
            with tracer.span("recall_memory", input_user_id=user.auth0_sub) as span:
                memory_context = recall_memory(user.auth0_sub, request.query)
                memory_context = _combine_memory_context(memory_context, get_recent_turns(user.auth0_sub))
                span.set_attribute("output_memory_context", memory_context)
            yield _sse({"stage": "recall_memory", "status": "done", "memory_context": memory_context})

            initial_state = {
                "query": request.query,
                "principals": user.principals,
                "memory_context": memory_context,
                "intent": "",
                "context_chunks": [],
                "retrieved_results": [],
                "answer": "",
            }

            yield _sse({"stage": "planner", "status": "start"})
            final_state = dict(initial_state)
            with tracer.span("agent_invoke", input_query=request.query) as span:
                for step in rag_agent.stream(initial_state):
                    for node_name, node_output in step.items():
                        final_state.update(node_output)

                        if node_name == "planner":
                            intent = node_output.get("intent")
                            yield _sse({"stage": "planner", "status": "done", "intent": intent})
                            yield _sse({
                                "stage": "retriever" if intent == "document" else "general_chat",
                                "status": "start",
                            })
                        elif node_name == "retriever":
                            yield _sse({
                                "stage": "retriever", "status": "done",
                                "results": [
                                    {"source": r["source"], "rerank_score": r["rerank_score"]}
                                    for r in node_output.get("retrieved_results", [])
                                ],
                            })
                            yield _sse({"stage": "responder", "status": "start"})
                        elif node_name == "responder":
                            yield _sse({
                                "stage": "responder", "status": "done",
                                "answer": node_output.get("answer"),
                            })
                        elif node_name == "general_chat":
                            yield _sse({
                                "stage": "general_chat", "status": "done",
                                "answer": node_output.get("answer"),
                            })
                span.set_attribute("output_intent", final_state["intent"])
            query_span.set_attribute("output_intent", final_state["intent"])

            results = final_state["retrieved_results"]
            context_chunks = final_state["context_chunks"]
            answer = final_state["answer"]

            if context_chunks:
                yield _sse({"stage": "guardrail_output", "status": "start"})
                with tracer.span(
                    "guardrail_output", input_query=request.query, input_answer=answer
                ) as span:
                    blocked, message = check_output(request.query, context_chunks, answer)
                    span.set_attribute("output_blocked", blocked)
                    span.set_attribute("output_message", message)
                if blocked:
                    yield _sse({"stage": "guardrail_output", "status": "blocked", "message": message})
                    query_span.set_attribute("output_blocked_at", "output_guardrail")
                    yield _sse({
                        "stage": "done", "status": "blocked", "blocked_at": "output_guardrail",
                        "answer": "", "intent": final_state["intent"], "results": [],
                        "block_message": message, "trace_id": query_span.trace_id,
                    })
                    return
                yield _sse({"stage": "guardrail_output", "status": "done"})

            yield _sse({"stage": "save_memory", "status": "start"})
            save_memory(user.auth0_sub, request.query, answer)
            save_recent_turn(user.auth0_sub, request.query, answer)
            yield _sse({"stage": "save_memory", "status": "done"})

            query_span.set_attribute("output_answer", answer)

            yield _sse({
                "stage": "done", "status": "ok",
                "answer": answer, "intent": final_state["intent"],
                "results": [_result_payload(r) for r in results],
                "trace_id": query_span.trace_id,
            })

    def events():
        # Run the whole pipeline in one thread so that every step lands in the same trace.
        outbox: queue.Queue = queue.Queue()

        def run():
            try:
                for event in generate():
                    outbox.put(event)
            except Exception:
                logging.exception("query failed")
                outbox.put(_sse({
                    "stage": "done", "status": "blocked", "blocked_at": "error", "answer": "",
                    "intent": "", "results": [], "block_message": "Something went wrong. Check the API logs.",
                }))
            finally:
                outbox.put(None)

        threading.Thread(target=run, daemon=True).start()
        while (event := outbox.get()) is not None:
            yield event

    return StreamingResponse(events(), media_type="text/event-stream")


class UploadResponse(BaseModel):
    doc_id: str
    version_number: int
    skipped: bool = False
    approval_status: str = "approved"
    message: str


class PendingDocument(BaseModel):
    doc_id: str
    filename: str
    version_number: int | None
    uploaded_by: str | None
    acl: list[str]
    created_at: str


def _find_active_version(filename: str) -> dict | None:
    """Finds the row to chain the next version onto. Matches any
    non-superseded status (pending_upload/uploaded/processing/active), not
    just 'active' — a document sits in those earlier statuses until the
    worker finishes embedding it. 'upload_failed' is also excluded — a
    row that never made it past the S3 write is a dead end, not
    something a retry should chain onto as "the next version"."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT doc_id, doc_family_id, version_number, file_hash, approval_status, s3_key
                FROM documents
                WHERE filename = %s AND status NOT IN ('superseded', 'upload_failed')
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (filename,),
            )
            row = cur.fetchone()

    if row is None:
        return None
    return {
        "doc_id": row[0], "doc_family_id": row[1], "version_number": row[2],
        "file_hash": row[3], "approval_status": row[4], "s3_key": row[5],
    }


@app.post("/upload", response_model=UploadResponse)
async def upload(
    file: UploadFile,
    acl: str = Form(..., description="JSON list, e.g. '[\"public\", \"role:staff\"]'"),
    user: User = Depends(staff_or_manager),
) -> UploadResponse:
    """Staff and managers can upload. A manager's file goes straight to the
    queue. A staff file waits until a manager approves it. The same file
    again is skipped, and a changed file becomes the next version."""
    filename = file.filename
    file_bytes = await file.read()
    file_hash = hashlib.sha256(file_bytes).hexdigest()
    acl_list = json.loads(acl)
    needs_approval = "manager" not in user.roles

    previous = _find_active_version(filename)

    if previous is not None and previous["file_hash"] == file_hash:
        # A manager uploading the same waiting file counts as an approval.
        if previous["approval_status"] == "pending_approval" and not needs_approval:
            with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE documents SET approval_status = 'approved' WHERE doc_id = %s",
                        (str(previous["doc_id"]),),
                    )
                conn.commit()
            send_ingestion_message(str(previous["doc_id"]), previous["s3_key"])
            return UploadResponse(
                doc_id=str(previous["doc_id"]),
                version_number=previous["version_number"] or 0,
                approval_status="approved",
                message=f"'{filename}' was already uploaded and pending approval — approved now and queued for processing.",
            )

        if previous["approval_status"] == "pending_approval":
            message = (
                f"'{filename}' is byte-identical to your existing upload, which is still "
                f"pending manager approval (doc_id={previous['doc_id']}) — a manager needs to "
                f"approve it before it's searchable."
            )
        else:
            message = f"'{filename}' is byte-identical to the current active version — nothing to do."

        return UploadResponse(
            doc_id=str(previous["doc_id"]),
            version_number=previous["version_number"] or 0,
            approval_status=previous["approval_status"],
            skipped=True,
            message=message,
        )

    doc_id = uuid.uuid4()
    doc_family_id = (previous["doc_family_id"] if previous else None) or uuid.uuid4()
    previous_version = (previous["version_number"] if previous else None) or 0
    version_number = previous_version + 1
    s3_key = f"uploads/{doc_id}/{filename}"
    approval_status = "pending_approval" if needs_approval else "approved"

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO documents
                    (doc_id, doc_family_id, version_number, filename, s3_key,
                     file_hash, uploaded_by, acl, sensitivity_level, status, approval_status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    str(doc_id), str(doc_family_id), version_number, filename,
                    s3_key, file_hash, user.auth0_sub, acl_list, "internal", "pending_upload", approval_status,
                ),
            )
        conn.commit()

    try:
        upload_file(file_bytes, s3_key)
    except Exception as e:
        # Without this, a failed S3 write (bad AWS creds, bucket
        # unreachable, etc.) leaves the row stuck at 'pending_upload'
        # forever — _find_active_version's "status != 'superseded'"
        # check would then treat every retry as chaining onto this dead
        # row instead of starting a fresh upload.
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE documents SET status = 'upload_failed' WHERE doc_id = %s", (str(doc_id),))
            conn.commit()
        raise HTTPException(status_code=502, detail=f"Upload to S3 failed: {e}")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE documents SET status = 'uploaded' WHERE doc_id = %s", (str(doc_id),))
        conn.commit()

    if needs_approval:
        message = (
            f"Uploaded '{filename}' as v{version_number} — awaiting manager approval "
            f"(doc_id={doc_id}). It will not be searchable until approved."
        )
    else:
        send_ingestion_message(str(doc_id), s3_key)
        message = f"Uploaded '{filename}' as v{version_number} — queued for processing (doc_id={doc_id})."
        if previous:
            message += f" v{previous_version} will be superseded once ingested."

    return UploadResponse(
        doc_id=str(doc_id), version_number=version_number,
        approval_status=approval_status, message=message,
    )


@app.get("/documents/pending", response_model=list[PendingDocument])
def list_pending_documents(user: User = Depends(staff_or_manager)) -> list[PendingDocument]:
    """Pending-approval queue. Managers see every pending document; staff
    see just their own uploads."""
    is_manager = "manager" in user.roles

    with get_connection() as conn:
        with conn.cursor() as cur:
            if is_manager:
                cur.execute(
                    """
                    SELECT doc_id, filename, version_number, uploaded_by, acl, created_at
                    FROM documents
                    WHERE approval_status = 'pending_approval'
                    ORDER BY created_at
                    """
                )
            else:
                cur.execute(
                    """
                    SELECT doc_id, filename, version_number, uploaded_by, acl, created_at
                    FROM documents
                    WHERE approval_status = 'pending_approval' AND uploaded_by = %s
                    ORDER BY created_at
                    """,
                    (user.auth0_sub,),
                )
            rows = cur.fetchall()

    return [
        PendingDocument(
            doc_id=str(r[0]), filename=r[1], version_number=r[2],
            uploaded_by=r[3], acl=r[4] or [], created_at=r[5].isoformat(),
        )
        for r in rows
    ]


@app.post("/documents/{doc_id}/approve")
def approve_document(doc_id: str, user: User = Depends(manager_only)):
    """Manager-only. Flips approval_status to 'approved' and enqueues the
    document for ingestion."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT s3_key, approval_status FROM documents WHERE doc_id = %s", (doc_id,)
            )
            row = cur.fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Document not found.")
            s3_key, approval_status = row
            if approval_status != "pending_approval":
                raise HTTPException(status_code=409, detail=f"Document is '{approval_status}', not pending.")

            cur.execute("UPDATE documents SET approval_status = 'approved' WHERE doc_id = %s", (doc_id,))
        conn.commit()

    send_ingestion_message(doc_id, s3_key)
    return {"doc_id": doc_id, "approval_status": "approved", "message": "Approved — queued for processing."}


@app.post("/documents/{doc_id}/reject")
def reject_document(doc_id: str, user: User = Depends(manager_only)):
    """Manager-only. Flips approval_status to 'rejected' — a terminal
    state; the document is never enqueued."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE documents SET approval_status = 'rejected' WHERE doc_id = %s "
                "RETURNING doc_id",
                (doc_id,),
            )
            row = cur.fetchone()
        conn.commit()

    if row is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    return {"doc_id": doc_id, "approval_status": "rejected", "message": "Rejected."}


# --- Feedback (thumbs up/down) — only registered when FEEDBACK_ENABLED ----
if settings.FEEDBACK_ENABLED:

    class FeedbackRequest(BaseModel):
        question: str
        answer: str
        context_sources: list[str] = []
        rating: str  # "up" or "down"
        comment: str | None = None
        # QueryResponse.trace_id from the /query call this feedback is
        # about — optional since older clients or feedback submitted
        # without a preceding /query (unlikely, but not enforced) won't
        # have one; feedback is still recorded in Postgres either way,
        # just without a LangSmith score attached.
        trace_id: str | None = None

    @app.post("/feedback")
    def submit_feedback(request: FeedbackRequest, user: User = Depends(current_user)):
        if request.rating not in ("up", "down"):
            raise HTTPException(status_code=400, detail="rating must be 'up' or 'down'.")

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO feedback
                        (feedback_id, auth0_sub, question, answer, context_sources, rating, comment)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        str(uuid.uuid4()), user.auth0_sub, request.question, request.answer,
                        request.context_sources, request.rating, request.comment,
                    ),
                )
            conn.commit()

        if request.trace_id:
            tracer.score(
                trace_id=request.trace_id,
                name="user_feedback",
                value=1.0 if request.rating == "up" else 0.0,
                comment=request.comment,
            )

        return {"message": "Feedback recorded."}
