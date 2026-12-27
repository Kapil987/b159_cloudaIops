"""
Exercise 2: fix exercise 1 with a Redis Stream + consumer group.

Mirrors app/storage/queue.py's send_ingestion_message/poll_messages/
delete_message exactly -- same three operations (XADD, XREADGROUP,
XACK), same idea: a message isn't gone when read, only when explicitly
acked.

Run:
    uv run python 02_streams_consumer_group.py
"""
import json

import redis

STREAM_KEY = "ingestion_stream"
GROUP_NAME = "workers"

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

_group_created = False


def ensure_group() -> None:
    """TODO: same as queue.py's _ensure_group() -- try
    r.xgroup_create(STREAM_KEY, GROUP_NAME, id="0", mkstream=True),
    catch and ignore the exception if the group already exists (Redis
    raises BUSYGROUP on a repeat call -- that's expected, not a bug)."""
    global _group_created
    if _group_created:
        return
    raise NotImplementedError


def send_message(doc_id: str, s3_key: str) -> None:
    ensure_group()
    # TODO: r.xadd(STREAM_KEY, {"body": json.dumps({"doc_id": doc_id, "s3_key": s3_key})})
    raise NotImplementedError


def poll_one_message(consumer_name: str) -> dict | None:
    """TODO: r.xreadgroup(groupname=GROUP_NAME, consumername=consumer_name,
    streams={STREAM_KEY: ">"}, count=1, block=2000) -- returns a nested
    list structure if a message is available, or None/empty if not.
    Parse it into {"body": <parsed json>, "entry_id": <the stream entry id>}
    (or return None if nothing was read)."""
    ensure_group()
    raise NotImplementedError


def ack_message(entry_id: str) -> None:
    # TODO: r.xack(STREAM_KEY, GROUP_NAME, entry_id)
    raise NotImplementedError


def main():
    send_message("doc-1", "s3://bucket/doc-1.pdf")

    msg = poll_one_message(consumer_name="worker-1")
    print(f"Read: {msg}")

    # Simulate a crash: do NOT ack. Check the pending entries list --
    # the message should still be sitting there, unacknowledged.
    pending = r.xpending(STREAM_KEY, GROUP_NAME)
    print(f"Pending (unacked) count after 'crash': {pending}")

    # Now a SECOND worker (or the same one, retried) can pick it up --
    # for this simple exercise, just directly XCLAIM or re-read to prove
    # it's recoverable, unlike exercise 1:
    # TODO: acknowledge it now, as if a retry succeeded, then confirm
    # pending count drops back to 0.
    if msg is not None:
        ack_message(msg["entry_id"])
    pending_after = r.xpending(STREAM_KEY, GROUP_NAME)
    print(f"Pending count after ack: {pending_after}")


if __name__ == "__main__":
    main()


# --- Reflection questions ---
# 1. In exercise 1, a crashed worker meant the message was gone for
#    good. Here, what specific piece of Redis state (visible via
#    XPENDING) proves the message survives a worker that never acks?
# 2. `ensure_group()` is written to be safe to call every single time
#    before send/poll, not just once at startup. Why does that
#    matter for a worker process that might restart independently of
#    whoever created the stream in the first place?
# 3. This exercise never calls XCLAIM (reassigning a pending message
#    from a dead consumer to a new one) -- it just acks manually to
#    simulate a successful retry. In a real multi-worker deployment,
#    what would decide WHEN it's safe to XCLAIM a pending message
#    (hint: how would you know the original consumer is actually dead,
#    not just slow)?
