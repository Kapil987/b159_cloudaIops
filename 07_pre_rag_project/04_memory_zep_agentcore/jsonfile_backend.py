"""
jsonfile_backend.py — the second swappable memory backend for exercises
3 and 4. YOU implement this one (unlike dict_backend.py, given complete).

Same recall_memory/save_memory interface, same deterministic per-user
key as dict_backend.py — the only real difference is WHERE the data
lives: a JSON file on disk (`memory_data.json` next to this file)
instead of a dict that dies with the process.

This is deliberately still not a real Zep/AgentCore stand-in (no
knowledge graph, no async fact extraction, no cloud API) — the point of
this pair of backends is the SWAP, not reproducing either real
backend's actual smarts. Compare this shape to
`38_rag_selfhosted_stack/app/memory/agentcore_backend.py`: same idea of
"look up this user's bucket, read/write a list of records," just backed
by a file instead of AWS.
"""
import hashlib
import json
import os

_FILE_PATH = os.path.join(os.path.dirname(__file__), "memory_data.json")


def _key_for(user_id: str) -> str:
    # TODO: same deterministic key as dict_backend.py — keep it
    # IDENTICAL so a given user_id maps to the same bucket regardless of
    # which backend is active. (In the real project, Zep and AgentCore
    # derive their keys differently from each other — that's fine, since
    # a user's history doesn't need to carry over between backends. What
    # matters here is that each backend, on its own, always resolves the
    # same user_id to the same bucket.)
    raise NotImplementedError


def _load_all() -> dict[str, list[str]]:
    # TODO: if _FILE_PATH doesn't exist yet, return {}. Otherwise open it
    # and json.load() the contents. Handle the "file exists but is empty
    # or corrupt" case by falling back to {} rather than crashing --
    # memory should never be a hard blocker (same principle
    # zep_backend.py/agentcore_backend.py both follow with their
    # try/except-and-return-empty pattern).
    raise NotImplementedError


def _save_all(data: dict[str, list[str]]) -> None:
    # TODO: json.dump(data, ...) to _FILE_PATH, overwriting whatever was
    # there. Use indent=2 so the file is human-readable if you want to
    # open it and look while debugging.
    raise NotImplementedError


def recall_memory(user_id: str, query: str) -> str:
    # TODO: load all data, look up this user's key, join their entries
    # with "\n---\n" (matching dict_backend.py's format), return "" if
    # they have none yet.
    raise NotImplementedError


def save_memory(user_id: str, question: str, answer: str) -> None:
    # TODO: load all data, append f"Q: {question}\nA: {answer}" to this
    # user's list (creating it if it doesn't exist yet), save all data
    # back to disk.
    raise NotImplementedError
