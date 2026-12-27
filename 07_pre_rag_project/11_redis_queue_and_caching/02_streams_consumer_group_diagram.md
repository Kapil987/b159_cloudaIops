# 02: Redis Stream with a consumer group

Diagrams for `02_streams_consumer_group.py`.

## Problem we are solving

The list queue from exercise 1 deletes a job the moment a worker reads it, so a crashed worker means a lost document. Production queues like SQS keep the message until the worker says it is done.
In this exercise you use a Redis Stream and a consumer group: `XADD` to send, `XREADGROUP` to read, `XACK` to confirm. A message that is read but not acked stays in the pending list.
Done when: after reading without acking, `XPENDING` shows 1 pending message. After `XACK` it shows 0.

## Message lifecycle

```mermaid
sequenceDiagram
    participant Main as main()
    participant Redis as Redis Stream and group

    Main->>Redis: ensure_group (XGROUP CREATE, ignore if it exists)
    Main->>Redis: XADD body with doc_id and s3_key
    Main->>Redis: XREADGROUP as worker-1
    Redis-->>Main: entry id and body
    Note over Main,Redis: Simulated crash, no ack sent
    Main->>Redis: XPENDING shows 1 unacked
    Main->>Redis: XACK entry id
    Main->>Redis: XPENDING shows 0
```

Reading only hands the message to a consumer. It is not removed until the ack. The exercise acks by hand to stand in for a successful retry. It does not call `XCLAIM`.

## ensure_group

```mermaid
flowchart TB
    S["send_message or poll_one_message"] --> E["ensure_group"]
    E --> F{"_group_created already True?"}
    F -->|yes| X["return"]
    F -->|no| C["XGROUP CREATE with mkstream"]
    C --> D{"group already exists?"}
    D -->|"BUSYGROUP error"| I["Ignore, expected"]
    D -->|no error| N["Group and stream created"]
```

It is called before every send and poll, so a worker that restarts on its own still works even if it did not create the stream.
