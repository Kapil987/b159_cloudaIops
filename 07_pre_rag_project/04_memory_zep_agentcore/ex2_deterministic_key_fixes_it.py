"""
Exercise 2 — fix exercise 1 with a deterministic per-user key.

Same recall_memory/save_memory interface as exercise 1, same plain-dict
store. The ONLY change: `_get_key_for(user_id)` becomes a pure function
of `user_id` — same input always produces the same output — matching
`38_rag_selfhosted_stack/app/memory/zep_backend.py`'s real
`_thread_id_for`:

    def _thread_id_for(user_id: str) -> str:
        return "user-" + hashlib.sha256(user_id.encode()).hexdigest()[:24]

Run:
    uv run python ex2_deterministic_key_fixes_it.py
"""
import hashlib

_store: dict[str, list[str]] = {}


def _get_key_for(user_id: str) -> str:
    # TODO: return a deterministic key derived from user_id — e.g.
    # "user-" + hashlib.sha256(user_id.encode()).hexdigest()[:24],
    # exactly like zep_backend.py's _thread_id_for. Calling this twice
    # with the SAME user_id must return the SAME string both times.
    raise NotImplementedError


def save_memory(user_id: str, question: str, answer: str) -> None:
    key = _get_key_for(user_id)
    _store.setdefault(key, []).append(f"Q: {question}\nA: {answer}")


def recall_memory(user_id: str, query: str) -> str:
    key = _get_key_for(user_id)
    entries = _store.get(key, [])
    return "\n---\n".join(entries)


if __name__ == "__main__":
    alice = "auth0|alice-111"
    bob = "auth0|bob-222"

    # Simulate THREE separate "sessions" (e.g. three separate page loads
    # / API requests) for Alice, plus one for Bob, all against module-
    # level _store as if each were a fresh call into this module.
    save_memory(alice, "What's the leave policy?", "20 days per year.")
    save_memory(alice, "And sick leave?", "10 days per year, separate pool.")
    save_memory(bob, "What's the WiFi password?", "Ask IT, rotates monthly.")

    print("Alice recalls:")
    print(recall_memory(alice, "what have we discussed?"))
    print(f"\n_get_key_for(alice) called twice gives the same key: "
          f"{_get_key_for(alice) == _get_key_for(alice)}")

    print("\nBob recalls (should NOT contain Alice's leave policy questions):")
    print(recall_memory(bob, "what have we discussed?"))

    print(f"\n_store has {len(_store)} key(s) for 2 distinct users — "
          f"one bucket per user, not one bucket per call.")


# --- Reflection ---------------------------------------------------------
# 1. Compare this file's _store contents to exercise 1's after the same
#    number of save_memory calls. What's the concrete difference in key
#    count, and why does that number now make sense?
# 2. Both zep_backend.py and agentcore_backend.py hash/sanitize user_id
#    before using it as a key (sha256 for Zep, a `|` -> `-` replace for
#    AgentCore) rather than using the raw auth0_sub string directly.
#    zep_backend.py's is a real cryptographic hash; AgentCore's is a
#    simple character substitution. What does each one actually protect
#    against — are they solving the same problem or two different ones?
# 3. If two different users somehow produced the SAME deterministic key
#    (a hash collision, astronomically unlikely with sha256 but not
#    zero), what would that bug look like from inside the app? Would it
#    look like a crash, or like something quieter and worse?
