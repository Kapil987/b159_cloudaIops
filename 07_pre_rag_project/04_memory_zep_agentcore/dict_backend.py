"""
dict_backend.py — the first of two swappable memory backends used by
exercises 3 and 4. Given to you complete: this is exercise 2's fix,
copy-pasted as a standalone module so it can sit behind a toggle next to
jsonfile_backend.py.

Mirrors the SHAPE of `38_rag_selfhosted_stack/app/memory/zep_backend.py`
(a stable per-user key via a hash, silent no-op-safe reads) without any
of Zep's real behavior (no knowledge graph, no cloud API, no entity
extraction) — this is the "cheap/simple" side of the toggle, not a real
Zep stand-in.

Storage lives in a plain in-memory dict: fast, zero setup, and — this is
the point exercise 4 makes concrete — gone the moment the process
restarts.
"""
import hashlib

_store: dict[str, list[str]] = {}


def _key_for(user_id: str) -> str:
    return "user-" + hashlib.sha256(user_id.encode()).hexdigest()[:24]


def recall_memory(user_id: str, query: str) -> str:
    entries = _store.get(_key_for(user_id), [])
    return "\n---\n".join(entries)


def save_memory(user_id: str, question: str, answer: str) -> None:
    key = _key_for(user_id)
    _store.setdefault(key, []).append(f"Q: {question}\nA: {answer}")
