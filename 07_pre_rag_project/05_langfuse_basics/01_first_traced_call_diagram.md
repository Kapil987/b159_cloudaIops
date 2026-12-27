# 01: Your first traced LLM call

Diagrams for `01_first_traced_call.py`.

## Problem we are solving

A support bot answers dozens of questions a minute. One user says "the answer was wrong", and all you have is a pile of `print()` lines with no way to tell which question and answer pair they mean.
In this exercise you wrap one Groq call in a single Langfuse span, so the question is saved as the span input and the answer as its output.
Done when: the Langfuse dashboard, under Traces, shows one trace named `answer_question` with your question as input and Groq's answer as output.

## What happens in one call

`answer_question` opens a span, calls Groq inside it, and stores the answer with the `output_` prefix so it lands in the span's output field.

```mermaid
sequenceDiagram
    participant Script as answer_question
    participant Tracer as tracer.span
    participant Groq
    participant LF as Langfuse

    Script->>Tracer: open span "answer_question" with question as input
    Script->>Groq: chat.completions.create(question)
    Groq-->>Script: answer
    Script->>Tracer: set_attribute("output_answer", answer)
    Script->>Tracer: leave the with block, span closes
    Script->>LF: tracer.flush() before the script exits
```

Spans are sent in batches in the background. A short script must call `tracer.flush()` at the end, or the last batch may never be sent.
