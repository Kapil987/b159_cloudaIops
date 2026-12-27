# Solutions — Langfuse Basics

Reference implementations for the TODOs in each exercise. Exercise files
stay TODO-driven for students; this file is for instructor/self-checking.

## Exercise 1 — `01_first_traced_call.py`

```python
def answer_question(question: str) -> str:
    with tracer.span("answer_question", question=question) as span:
        response = _groq.chat.completions.create(
            model=_MODEL,
            max_tokens=100,
            messages=[{"role": "user", "content": question}],
        )
        answer = response.choices[0].message.content
        span.set_attribute("output_answer", answer)
        return answer
```

Key point: the `with` block wraps the entire call, and `question` is
passed as a keyword into `tracer.span(...)`, landing in the span's
`input` field automatically (see `tracer.py`'s `input=input_attrs`).

## Exercise 2 — `02_nested_pipeline.py`

```python
def run_pipeline(raw_text: str) -> str:
    with tracer.span("pipeline_run", raw_text=raw_text) as root_span:
        with tracer.span("clean_input", raw_text=raw_text) as span:
            cleaned = clean_input(raw_text)
            span.set_attribute("output_cleaned_text", cleaned)

        with tracer.span("call_llm", cleaned_text=cleaned) as span:
            raw_answer = call_llm(cleaned)
            span.set_attribute("output_raw_answer", raw_answer)
            span.set_attribute("model", _MODEL)

        with tracer.span("format_output", raw_answer=raw_answer) as span:
            final = format_output(raw_answer)
            span.set_attribute("output_final", final)

        root_span.set_attribute("output_final", final)
        return final
```

Key point: all three child `with` blocks are nested INSIDE the root
span's `with` block (same indentation level as each other, one level
deeper than `root_span`). Langfuse's SDK tracks the currently-open span
via its own context machinery, so no `parent=...` argument is needed
anywhere.

## Exercise 3 — `03_score_a_past_trace.py`

```python
def ask_question(question: str) -> tuple[str, str]:
    with tracer.span("ask_question", question=question) as span:
        response = _groq.chat.completions.create(
            model=_MODEL,
            max_tokens=100,
            messages=[{"role": "user", "content": question}],
        )
        answer = response.choices[0].message.content
        span.set_attribute("output_answer", answer)
        trace_id = span.trace_id
    return answer, trace_id


def record_feedback(trace_id: str, thumbs_up: bool, comment: str | None = None) -> None:
    tracer.score(
        trace_id,
        name="user_feedback",
        value=1.0 if thumbs_up else 0.0,
        comment=comment,
    )
```

Key point: `trace_id` is read off the span object while still inside the
`with` block (or right after — `_SpanHandle.trace_id` is just a plain
attribute, safe to read any time), then used completely independently in
`record_feedback()`, which never touches a span object at all.

## Exercise 4 — `04_mini_rag_pipeline.py`

```python
def rag_query(user_id: str, question: str) -> tuple[str, str]:
    with tracer.span("rag_query", user_id=user_id, question=question) as root:
        with tracer.span("guardrail_input", question=question) as span:
            is_safe = guardrail_input(question)
            span.set_attribute("output_blocked", not is_safe)
        if not is_safe:
            blocked_msg = "Sorry, I can't help with that."
            root.set_attribute("output_answer", blocked_msg)
            return blocked_msg, root.trace_id

        with tracer.span("recall_memory", user_id=user_id) as span:
            memory_context = recall_memory(user_id)
            span.set_attribute("output_memory_context", memory_context)

        with tracer.span("agent_invoke", question=question) as span:
            answer = agent_invoke(question, memory_context)
            span.set_attribute("output_answer", answer)

        with tracer.span("guardrail_output", answer=answer) as span:
            is_output_safe = guardrail_output(answer)
            span.set_attribute("output_blocked", not is_output_safe)

        final = answer if is_output_safe else "Sorry, I can't share that answer."
        root.set_attribute("output_answer", final)
        return final, root.trace_id
```

And the scoring line in `__main__`:

```python
tracer.score(trace_id, name="user_feedback", value=1.0)
```

Key point: this file is exercises 2 and 3 combined at capstone scale —
five total spans (one root + four children) in one trace, with a score
attached afterward purely by `trace_id`, exactly mirroring
`app/observability.py` + the capstone's `/feedback` endpoint.
