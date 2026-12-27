"""
Exercise 1 — break it first: a memory store keyed by a RANDOM id.

Scenario: you're building the same narrow interface
`38_rag_selfhosted_stack/app/memory/__init__.py` dispatches to:

    recall_memory(user_id, query) -> str
    save_memory(user_id, question, answer) -> None

Both Zep and AgentCore backends there key their storage by something
STABLE per user (Zep: a sha256 hash of the user id; AgentCore: the
sanitized user id itself, used as both actor_id and session_id). This
exercise deliberately gets that wrong first: it generates a brand-new
random key on every single call, so you can watch memory silently fail
to do its one job.

Run:
    uv run python ex1_random_key_never_persists.py
"""
import uuid

# The "database" — a plain dict, good enough to prove the point. Keyed
# by whatever key save_memory/recall_memory decide to use, NOT by
# user_id directly (that's the bug we're about to introduce).
_store: dict[str, list[str]] = {}


def _get_key_for(user_id: str) -> str:
    # TODO (deliberately wrong): return a brand NEW random key every
    # time this is called, ignoring `user_id` entirely. Use
    # str(uuid.uuid4()).
    #
    # Yes, this looks obviously broken written out loud — the point is
    # to run it anyway and see exactly WHERE the breakage shows up, not
    # just intellectually agree it's wrong.
    raise NotImplementedError


def save_memory(user_id: str, question: str, answer: str) -> None:
    key = _get_key_for(user_id)
    _store.setdefault(key, []).append(f"Q: {question}\nA: {answer}")


def recall_memory(user_id: str, query: str) -> str:
    key = _get_key_for(user_id)
    entries = _store.get(key, [])
    return "\n---\n".join(entries)


if __name__ == "__main__":
    user_id = "auth0|user-123"

    # Simulate two separate turns of a conversation with the SAME user.
    save_memory(user_id, "What's the leave policy?", "You get 20 days per year.")
    recalled = recall_memory(user_id, "What did I ask before?")

    print(f"Right after saving, recall_memory returns: {recalled!r}")
    print(f"_store currently has {len(_store)} key(s): {list(_store.keys())}")


# --- Reflection ---------------------------------------------------------
# 1. Run this file. recall_memory returns an empty string immediately
#    after save_memory was just called for the SAME user_id, in the SAME
#    process, seconds apart. Trace through _get_key_for to explain
#    exactly why — what does save_memory's key have in common with
#    recall_memory's key, and what does that number tell you about your
#    odds of a hit?
# 2. Why must the memory key be a deterministic FUNCTION of user_id
#    rather than something random per call? What's the actual
#    user-visible bug this causes in a real chat app — what would a
#    user see happen (or not happen) across their next few messages?
# 3. _store ended up with exactly as many keys as calls that wrote to
#    it, never fewer. What would _store look like after 100 messages
#    from the same 5 users, and what does that number alone tell you
#    about whether this implementation could possibly be working?
