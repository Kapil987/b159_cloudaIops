"""
Exercise 3 — dispatch to one of two backends via a single if/else.

This is the EXACT toggle shape `38_rag_selfhosted_stack/app/memory/
__init__.py` uses to choose between its real Zep and AgentCore
backends: a plain if/else on a setting, no factory function, no class
hierarchy, no plugin registry.

    from app.config import settings
    from app.memory import zep_backend, agentcore_backend

    def recall_memory(user_id: str, query: str) -> str:
        if settings.MEMORY_BACKEND == "agentcore":
            return agentcore_backend.recall_memory(user_id, query)
        return zep_backend.recall_memory(user_id, query)

Here you dispatch between `dict_backend.py` (in-memory, exercise 2's
fix) and `jsonfile_backend.py` (disk-backed, which you wrote in
exercise 2's companion file) instead of Zep/AgentCore — but the SHAPE,
and the reason callers never need to know which backend is active, is
identical.

Run twice in a row, changing MEMORY_BACKEND between runs:
    MEMORY_BACKEND=dict     uv run python ex3_swappable_backends.py
    MEMORY_BACKEND=jsonfile uv run python ex3_swappable_backends.py
"""
import os

import dict_backend
import jsonfile_backend

# Real project reads settings.MEMORY_BACKEND: Literal["zep", "agentcore"]
# (a pydantic-settings field, default "zep"). Here, an env var keeps
# this file runnable standalone with no other config machinery.
MEMORY_BACKEND = os.environ.get("MEMORY_BACKEND", "dict")


def recall_memory(user_id: str, query: str) -> str:
    # TODO: if MEMORY_BACKEND == "jsonfile", call
    # jsonfile_backend.recall_memory; otherwise call
    # dict_backend.recall_memory. Same if/else shape as
    # app/memory/__init__.py above — no factory, no class hierarchy.
    raise NotImplementedError


def save_memory(user_id: str, question: str, answer: str) -> None:
    # TODO: same if/else, dispatching to whichever backend's
    # save_memory.
    raise NotImplementedError


if __name__ == "__main__":
    user_id = "auth0|user-456"

    print(f"MEMORY_BACKEND={MEMORY_BACKEND!r}")
    save_memory(user_id, "What's our refund window?", "30 days, full refund.")
    print("Recall:", recall_memory(user_id, "what did we discuss?"))

    if MEMORY_BACKEND == "jsonfile":
        print("\nCheck memory_data.json next to this file — your data just "
              "survived being written to disk.")
    else:
        print("\nThis ran against dict_backend's in-memory dict — nothing "
              "was written to disk. Re-run this exact command again and "
              "notice you get the SAME single Q/A back, not two — because "
              "the process restarted and the dict was recreated empty. "
              "Now try MEMORY_BACKEND=jsonfile and compare.")


# --- Reflection ---------------------------------------------------------
# 1. Nothing in recall_memory/save_memory's CALLERS (the __main__ block
#    above) changed between a dict_backend run and a jsonfile_backend
#    run — only an environment variable did. What specifically makes
#    that possible? (Hint: look at what's identical between
#    dict_backend.py's and jsonfile_backend.py's function signatures.)
# 2. Real Zep and AgentCore are WILDLY different under the hood — one
#    builds a temporal knowledge graph across a user's whole history,
#    the other extracts facts/summaries asynchronously with no
#    relationships between them at all. Given how different they are,
#    why does app/memory/__init__.py get away with such a tiny
#    dispatcher? What had to be true about zep_backend.py and
#    agentcore_backend.py's function signatures for that to work?
# 3. Run dict_backend against two DIFFERENT user_ids in the same
#    process, then switch to jsonfile_backend and do the same. Do the
#    two backends share any data with each other for the same user? Is
#    that a bug, or expected given how each one derives its storage key
#    independently?
