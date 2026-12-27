"""
ROLE: deterministic "last N raw turns" buffer, backed by Redis --
supplements recall_memory()'s semantic search (app/memory/__init__.py),
which only searches already-extracted long-term memory
(AgentCore's strategy-processed records). AgentCore has real async
extraction lag between save_memory() and the very next recall_memory()
call, AND semantic search is the wrong retrieval strategy for
meta-questions like "what was my last question" -- there's nothing for
a similarity search to anchor a question like that against. This module
sidesteps both problems by keeping the literal last few exchanges
directly, independent of AgentCore's own pipeline.

Not a replacement for recall_memory() -- api.py combines both: semantic
memory_context for facts/preferences across sessions, plus this buffer
for "what did I just say" style immediate recency.
"""
import json

from app.storage.cache import get_redis

RECENT_TURNS_LIMIT = 5  # how many past exchanges to keep per user
RECENT_TURNS_TTL_SECONDS = 60 * 60 * 24  # 24h -- an inactive user's buffer expires rather than growing forever


def _key(user_id: str) -> str:
    return f"recent_turns:{user_id}"


def save_recent_turn(user_id: str, question: str, answer: str) -> None:
    """Push this exchange onto the user's recency buffer, trimmed to the
    last RECENT_TURNS_LIMIT and refreshed to a rolling TTL. Never blocks
    the response on failure -- same fail-open contract as
    recall_memory/save_memory."""
    try:
        client = get_redis()
        key = _key(user_id)
        client.lpush(key, json.dumps({"question": question, "answer": answer}))
        client.ltrim(key, 0, RECENT_TURNS_LIMIT - 1)
        client.expire(key, RECENT_TURNS_TTL_SECONDS)
    except Exception:
        pass


def get_recent_turns(user_id: str, limit: int = RECENT_TURNS_LIMIT) -> str:
    """Returns the user's last `limit` exchanges as a readable transcript,
    oldest first and newest last, or "" if none/on failure. Deliberately NOT a
    semantic search -- just the literal raw turns, so "what was my last
    question" always has something concrete to answer from regardless of
    whether the semantic backend's async extraction has caught up."""
    try:
        raw_turns = get_redis().lrange(_key(user_id), 0, limit - 1)
    except Exception:
        return ""

    lines = []
    for raw in reversed(raw_turns):  # Redis gives newest first, the model reads oldest first
        try:
            turn = json.loads(raw)
        except (TypeError, ValueError):
            continue
        lines.append(f"User: {turn['question']}\nAssistant: {turn['answer']}")
    return "\n\n".join(lines)
