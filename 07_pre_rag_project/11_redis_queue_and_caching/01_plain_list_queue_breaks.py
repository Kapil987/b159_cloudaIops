"""
Exercise 1: the naive queue, and how it loses a message.

A plain Redis list (LPUSH to add, BRPOP to take-and-remove) IS a queue
-- but BRPOP removes the item the instant it's read, before the
"worker" has done anything with it. If the worker crashes between
BRPOP and finishing its work, that item is just gone. No retry, no
trace it ever existed.

Run:
    uv run python 01_plain_list_queue_breaks.py
"""
import json

import redis

QUEUE_KEY = "naive_ingestion_queue"

r = redis.Redis(host="localhost", port=6379, decode_responses=True)


def send_message(doc_id: str, s3_key: str) -> None:
    # TODO: r.lpush(QUEUE_KEY, json.dumps({"doc_id": doc_id, "s3_key": s3_key}))
    raise NotImplementedError


def worker_that_crashes(should_crash: bool) -> None:
    """TODO: BRPOP one message off QUEUE_KEY (r.brpop(QUEUE_KEY, timeout=5)
    -- returns (key, value) or None if nothing arrives in time). Parse
    the JSON body. If should_crash is True, raise an exception BEFORE
    printing "processed" -- simulating a worker that dies mid-task,
    after the message was already removed from the list by BRPOP."""
    raise NotImplementedError


def main():
    send_message("doc-1", "s3://bucket/doc-1.pdf")
    print(f"Queue length before processing: {r.llen(QUEUE_KEY)}")

    try:
        worker_that_crashes(should_crash=True)
    except Exception as e:
        print(f"Worker crashed: {e}")

    print(f"Queue length after crash: {r.llen(QUEUE_KEY)}")
    # TODO: is doc-1 anywhere in Redis anymore? Check the list length
    # above -- it should already be 0. The message is unrecoverable:
    # BRPOP already deleted it, and the worker never got far enough to
    # do anything useful with it before crashing.


if __name__ == "__main__":
    main()


# --- Reflection questions ---
# 1. At what EXACT moment is the message deleted from the list --
#    before the worker starts processing, or after it finishes? Why
#    does that ordering make crash-recovery impossible with this data
#    structure, no matter how you write the worker's error handling?
# 2. If you ran TWO workers calling BRPOP on the same list at the same
#    time, could they ever both receive the same message? What
#    property of BRPOP guarantees your answer?
# 3. Real production queues (SQS, and Redis Streams in exercise 2) all
#    have a "the consumer must explicitly say 'I'm done' before the
#    message disappears" step. Name the operation BRPOP is missing
#    that SQS's delete_message and Streams' XACK both have.
