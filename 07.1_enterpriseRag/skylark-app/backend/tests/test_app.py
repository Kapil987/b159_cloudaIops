"""
Checks that need no Docker, AWS or internet.
    uv run --extra api --extra worker --with pytest --with fakeredis python -m pytest -q
"""
import json
import os
import time
from types import SimpleNamespace

os.environ.update(
    POSTGRES_DSN="x", BEDROCK_GUARDRAIL_ID="x", AUTH0_DOMAIN="x", AUTH0_CLIENT_ID="x", AUTH0_CLIENT_SECRET="x",
    S3_BUCKET_NAME="x", SESSION_SECRET="s" * 32, FEEDBACK_ENABLED="true", LANGSMITH_TRACING="false",
    AWS_ACCESS_KEY_ID="x", AWS_SECRET_ACCESS_KEY="x", MODEL_FAMILY="claude",
)

import fakeredis
import jwt
import pytest
from fastapi.testclient import TestClient

import api
from app.config import settings
from app.retrieval import embedding, rate_limiter
from app.session import User, create_session_token
from app.storage import cache, queue

client = TestClient(api.app)


def login(*roles):
    return {"Authorization": f"Bearer {create_session_token(User(auth0_sub='u1', email='a@b.c', roles=list(roles)))}"}


@pytest.fixture(autouse=True)
def redis(monkeypatch):
    fake = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(cache, "_client", fake)
    monkeypatch.setattr(queue, "_GROUP_CREATED", False)
    return fake


def test_env_switches_the_model():
    assert settings.GENERATION_MODEL == "bedrock/claude"


def test_no_login_is_refused():
    assert client.post("/query", json={"query": "hi"}).status_code == 401
    assert client.get("/documents/pending").status_code == 401


def test_made_up_manager_token_is_refused():
    fake = jwt.encode({"auth0_sub": "u1", "roles": ["manager"]}, "k" * 32, algorithm="HS256")
    r = client.post("/documents/1/approve", headers={"Authorization": f"Bearer {fake}"})
    assert r.status_code == 401


def test_roles_decide_who_can_upload_and_approve():
    file = {"file": ("a.txt", b"x")}
    assert client.post("/upload", headers=login(), files=file, data={"acl": "[]"}).status_code == 403
    assert client.post("/documents/1/approve", headers=login("staff")).status_code == 403


def test_manager_can_also_read_staff_documents():
    assert User(auth0_sub="m", roles=["manager"]).principals == ["public", "role:manager", "role:staff"]
    assert User(auth0_sub="p").principals == ["public"]


def test_stream_uses_roles_from_the_token(monkeypatch):
    seen = {}

    def fake_agent(state):
        seen.update(state)
        yield {"planner": {"intent": "general"}}
        yield {"general_chat": {"answer": "hello", "context_chunks": [], "retrieved_results": []}}

    monkeypatch.setattr(api, "check_input", lambda q: (False, None))
    monkeypatch.setattr(api, "rag_agent", SimpleNamespace(stream=fake_agent))
    body = {"query": "hi", "principals": ["role:manager"]}  # a cheating browser
    text = client.post("/query/stream", headers=login("staff"), json=body).text
    last = json.loads(text.strip().split("\n\n")[-1][6:])
    assert (last["status"], last["answer"]) == ("ok", "hello")
    assert seen["principals"] == ["public", "role:staff"]


def test_stream_reports_an_error_instead_of_hanging(monkeypatch):
    def broken(q):
        raise RuntimeError("bedrock is down")

    monkeypatch.setattr(api, "check_input", broken)
    text = client.post("/query/stream", headers=login(), json={"query": "hi"}).text
    assert "Something went wrong" in text and "bedrock is down" not in text


def test_steps_of_one_question_share_one_trace(monkeypatch):
    from langsmith.run_helpers import get_current_run_tree

    traces = []

    def look(*_):
        traces.append(get_current_run_tree().trace_id)
        return False, None

    def fake_agent(state):
        look()
        yield {"planner": {"intent": "document"}}
        yield {"retriever": {"retrieved_results": [], "context_chunks": ["c"]}}
        yield {"responder": {"answer": "a"}}

    monkeypatch.setattr("langsmith.utils.tracing_is_enabled", lambda *a, **k: "local")
    monkeypatch.setattr(api, "check_input", look)
    monkeypatch.setattr(api, "check_output", look)
    monkeypatch.setattr(api, "rag_agent", SimpleNamespace(stream=fake_agent))
    client.post("/query/stream", headers=login(), json={"query": "q"})
    assert len(traces) == 3 and len(set(traces)) == 1


def test_a_long_document_does_not_wait_forever(monkeypatch):
    sizes = []

    def create(model, input):
        sizes.append(len(input))
        return SimpleNamespace(data=[SimpleNamespace(embedding=[0.0]) for _ in input])

    monkeypatch.setattr(embedding, "_client", SimpleNamespace(embeddings=SimpleNamespace(create=create)))
    monkeypatch.setattr(rate_limiter.time, "sleep", lambda s: None)
    assert len(embedding.embed_texts(["t"] * 45)) == 45
    assert max(sizes) <= 20


def test_a_crashed_job_is_retried_then_dropped(monkeypatch, redis):
    monkeypatch.setattr(queue, "RETRY_AFTER_SECONDS", 0.001)
    queue.send_ingestion_message("d1", "k1")
    tries = 0
    while queue.poll_messages(wait_seconds=0.01):  # never finished, like a crash
        tries += 1
        assert tries < 10
        time.sleep(0.02)
    assert tries == queue.MAX_TRIES


def test_a_finished_job_is_not_repeated(monkeypatch):
    monkeypatch.setattr(queue, "RETRY_AFTER_SECONDS", 0.001)
    queue.send_ingestion_message("d1", "k1")
    queue.delete_message(queue.poll_messages(wait_seconds=0.01)[0]["receipt_handle"])
    time.sleep(0.02)
    assert queue.poll_messages(wait_seconds=0.01) == []
