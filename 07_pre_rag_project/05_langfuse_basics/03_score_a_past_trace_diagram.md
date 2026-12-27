# 03: Score a past trace from a later call

Diagrams for `03_score_a_past_trace.py`.

## Problem we are solving

A user reads an answer and clicks thumbs-down a few minutes later. That click arrives as a different request, and the code handling it has no access to the span that made the answer.
In this exercise you return the `trace_id` along with the answer, then write `record_feedback`, which uses only that ID string to attach a `user_feedback` score to the old trace.
Done when: you open that trace in Langfuse and see a score named `user_feedback` with value 0.0 and your comment.

## Two separate calls, one shared ID

Only the `trace_id` string crosses from call 1 to call 2. In a real app the app would store it next to the chat message.

```mermaid
sequenceDiagram
    participant Main as main block
    participant Ask as ask_question
    participant Fb as record_feedback
    participant LF as Langfuse

    Main->>Ask: ask_question("Name one moon of Jupiter.")
    Ask->>LF: span "ask_question" with the answer as output
    Ask-->>Main: answer and trace_id
    Main->>LF: flush
    Note over Main,Fb: time passes, a separate request
    Main->>Fb: record_feedback(trace_id, thumbs_up=False, comment)
    Fb->>LF: tracer.score(trace_id, "user_feedback", 0.0, comment)
    Main->>LF: flush
```

`ask_question` copies `span.trace_id` into a variable before the `with` block closes. `record_feedback` maps thumbs up to 1.0 and thumbs down to 0.0.
