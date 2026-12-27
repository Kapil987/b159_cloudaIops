# 01: A plain list queue loses messages

Diagrams for `01_plain_list_queue_breaks.py`.

## Problem we are solving

A document upload puts a job on a Redis list, and a worker takes it off to ingest the file. The worker crashes halfway. The job is gone, the document is never ingested, and nothing tells anyone.
In this exercise you push one message with `LPUSH`, read it with `BRPOP` in a worker that raises an error on purpose, and then check the list.
Done when: the queue length is 1 before the worker runs and 0 after the crash, so the message is lost.

## Where the message disappears

```mermaid
sequenceDiagram
    participant Main as main()
    participant Redis as Redis list
    participant Worker as worker_that_crashes

    Main->>Redis: LPUSH doc-1
    Main->>Redis: LLEN gives 1
    Main->>Worker: should_crash=True
    Worker->>Redis: BRPOP
    Redis-->>Worker: message, and it is removed from the list
    Worker->>Worker: parse JSON
    Worker--xMain: raises exception before printing processed
    Main->>Redis: LLEN gives 0
```

`BRPOP` takes and deletes in one step. The delete happens before any work, so no error handling in the worker can bring the message back.
