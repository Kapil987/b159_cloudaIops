"""
ROLE: ingestion queue, backed by a Redis Stream + consumer group —
replaces SQS. Streams (not a plain LPUSH/BRPOP list) chosen specifically
because a consumer group gives multiple worker replicas safe concurrent
consumption AND an ack-based redelivery model close to SQS's visibility
timeout: poll_messages() first picks up messages that another try left
unfinished for RETRY_AFTER_SECONDS, and gives up after MAX_TRIES.

send_ingestion_message/poll_messages/delete_message keep the exact same
signatures api.py/worker.py already call — only the implementation
underneath is new.
"""
import json

import redis

from app.config import settings
from app.storage.cache import get_redis

RETRY_AFTER_SECONDS = 60
MAX_TRIES = 3

_GROUP_CREATED = False


def _ensure_group() -> None:
    global _GROUP_CREATED
    if _GROUP_CREATED:
        return
    r = get_redis()
    try:
        r.xgroup_create(
            settings.INGESTION_STREAM, settings.INGESTION_CONSUMER_GROUP, id="0", mkstream=True
        )
    except Exception:
        pass  # group already exists
    _GROUP_CREATED = True


def send_ingestion_message(doc_id: str, s3_key: str) -> None:
    _ensure_group()
    get_redis().xadd(
        settings.INGESTION_STREAM,
        {"body": json.dumps({"doc_id": doc_id, "s3_key": s3_key})},
    )


def _unfinished_messages(consumer_name: str, max_messages: int) -> list[tuple[str, dict]]:
    """Messages that were read but never finished, because a worker crashed or failed."""
    r = get_redis()
    stream, group = settings.INGESTION_STREAM, settings.INGESTION_CONSUMER_GROUP
    waiting = r.xpending_range(stream, group, min="-", max="+", count=20, idle=int(RETRY_AFTER_SECONDS * 1000))
    retry = []
    for item in waiting:
        if item["times_delivered"] >= MAX_TRIES:
            print(f"Giving up on message {item['message_id']} after {MAX_TRIES} tries.")
            r.xack(stream, group, item["message_id"])
        else:
            retry.append(item["message_id"])
    if not retry:
        return []
    return r.xclaim(stream, group, consumer_name, int(RETRY_AFTER_SECONDS * 1000), retry[:max_messages])


def poll_messages(max_messages: int = 1, wait_seconds: int = 10, consumer_name: str = "worker") -> list[dict]:
    """Reads up to max_messages new entries for this consumer, blocking
    up to wait_seconds if none are available yet. Each returned dict has
    'body' (parsed JSON) and 'receipt_handle' (the stream entry ID,
    needed to XACK once processed — same role SQS's receipt handle plays).

    A long BLOCK can occasionally outlast the underlying socket's own
    read timeout (e.g. under Docker's virtualized networking), which
    surfaces as redis.exceptions.TimeoutError even though "no message
    arrived yet" is not an error condition here — treat it the same as
    an empty response instead of letting it propagate and crash the
    caller's poll loop."""
    _ensure_group()
    r = get_redis()
    unfinished = _unfinished_messages(consumer_name, max_messages)
    if unfinished:
        return [{"body": json.loads(fields["body"]), "receipt_handle": entry_id} for entry_id, fields in unfinished]
    try:
        response = r.xreadgroup(
            groupname=settings.INGESTION_CONSUMER_GROUP,
            consumername=consumer_name,
            streams={settings.INGESTION_STREAM: ">"},
            count=max_messages,
            block=int(wait_seconds * 1000),
        )
    except redis.exceptions.TimeoutError:
        return []
    if not response:
        return []

    messages = []
    for _stream_name, entries in response:
        for entry_id, fields in entries:
            messages.append({"body": json.loads(fields["body"]), "receipt_handle": entry_id})
    return messages


def delete_message(receipt_handle: str) -> None:
    """Acks the stream entry (XACK) — SQS's delete_message equivalent."""
    get_redis().xack(settings.INGESTION_STREAM, settings.INGESTION_CONSUMER_GROUP, receipt_handle)
