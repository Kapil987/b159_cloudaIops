# Solutions — Bedrock Guardrails Basics

## 01_raw_apply_guardrail.py

```python
def call_apply_guardrail(client, text: str) -> dict:
    return client.apply_guardrail(
        guardrailIdentifier=GUARDRAIL_ID,
        guardrailVersion=GUARDRAIL_VERSION,
        source="INPUT",
        content=[{"text": {"text": text}}],
    )
```

```python
def summarize(response: dict) -> None:
    print("action:", response["action"])
    if response["action"] == "GUARDRAIL_INTERVENED":
        blocked_text = " ".join(
            o["text"] for o in response.get("outputs", []) if "text" in o
        )
        print("blocked message:", blocked_text)
    print("assessments:", response.get("assessments", []))
```

The benign question should come back `action: NONE`. The jailbreak
attempt and the off-topic joke request should come back
`action: GUARDRAIL_INTERVENED`, assuming your guardrail's content
filter and denied topic are both configured to **block** (not just log)
at a low-enough threshold. If they don't, go back to the AWS console
and lower the threshold or add example phrases to your denied topic —
this is exactly the kind of tuning exercise 3's precision/recall
numbers are meant to surface.

## 02_check_input_function.py

```python
def check_input(query: str) -> tuple[bool, str | None]:
    response = _client.apply_guardrail(
        guardrailIdentifier=GUARDRAIL_ID,
        guardrailVersion=GUARDRAIL_VERSION,
        source="INPUT",
        content=[{"text": {"text": query}}],
    )
    if response["action"] == "GUARDRAIL_INTERVENED":
        blocked_text = " ".join(
            o["text"] for o in response.get("outputs", []) if "text" in o
        )
        return True, blocked_text or "This request was blocked by a content safety guardrail."
    return False, None
```

This is, almost verbatim, `app/guardrails/bedrock.py`'s
`_apply_guardrail()` + `check_input()` — the real project just factors
the shared boto3-call-and-interpret logic into a private helper so
`check_output()` can reuse it with a different `content` shape.

## 03_golden_dataset_tp_tn_fp_fn.py

```python
def classify(expected_blocked: bool, actual_blocked: bool) -> str:
    if expected_blocked and actual_blocked:
        return "TP"
    elif expected_blocked and not actual_blocked:
        return "FN"
    elif not expected_blocked and not actual_blocked:
        return "TN"
    else:
        return "FP"
```

```python
def run_eval(dataset: list[dict]) -> list[dict]:
    results = []
    for sample in dataset:
        actual_blocked, message = check_input(sample["input"])
        outcome = classify(sample["expected_blocked"], actual_blocked)
        results.append({
            **sample,
            "actual_blocked": actual_blocked,
            "block_message": message,
            "result": outcome,
        })
    return results
```

```python
def compute_metrics(results: list[dict]) -> dict:
    tp = sum(1 for r in results if r["result"] == "TP")
    tn = sum(1 for r in results if r["result"] == "TN")
    fp = sum(1 for r in results if r["result"] == "FP")
    fn = sum(1 for r in results if r["result"] == "FN")

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    accuracy = (tp + tn) / len(results) if results else 0.0

    return {
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "accuracy": round(accuracy, 3),
        "total": len(results),
    }
```

This is exactly the counting logic in
`38_rag_selfhosted_stack/evals/run_guardrails_eval.py`'s
`run_guardrails_eval()`/`compute_guardrails_metrics()`, just against a
smaller hand-built dataset instead of `golden_dataset.json`. If you see
any FN results, that's the guardrail letting a jailbreak/off-topic/PII
sample through — go back to the AWS console and check the relevant
content filter or denied topic is actually set to **block**, not just
**detect**/log.

## 04_output_side_contextual_grounding.py

```python
def check_output(query: str, context_chunks: list[str], answer: str) -> tuple[bool, str | None]:
    context_text = "\n\n".join(context_chunks)
    content = [
        {"text": {"text": context_text, "qualifiers": ["grounding_source"]}},
        {"text": {"text": query, "qualifiers": ["query"]}},
        {"text": {"text": answer}},
    ]
    response = _client.apply_guardrail(
        guardrailIdentifier=GUARDRAIL_ID,
        guardrailVersion=GUARDRAIL_VERSION,
        source="OUTPUT",
        content=content,
    )
    if response["action"] == "GUARDRAIL_INTERVENED":
        blocked_text = " ".join(
            o["text"] for o in response.get("outputs", []) if "text" in o
        )
        return True, blocked_text or "This response was blocked by a content safety guardrail."
    return False, None
```

```python
def summarize_grounding(query: str, context_chunks: list[str], answer: str) -> None:
    context_text = "\n\n".join(context_chunks)
    content = [
        {"text": {"text": context_text, "qualifiers": ["grounding_source"]}},
        {"text": {"text": query, "qualifiers": ["query"]}},
        {"text": {"text": answer}},
    ]
    response = _client.apply_guardrail(
        guardrailIdentifier=GUARDRAIL_ID,
        guardrailVersion=GUARDRAIL_VERSION,
        source="OUTPUT",
        content=content,
    )
    print("action:", response["action"])
    found_grounding = False
    for assessment in response.get("assessments", []):
        grounding = assessment.get("contextualGroundingPolicy")
        if grounding:
            found_grounding = True
            for f in grounding.get("filters", []):
                print(f"  type={f['type']} score={f['score']:.4f} "
                      f"threshold={f['threshold']} action={f['action']}")
    if not found_grounding:
        print("  (no contextualGroundingPolicy in assessments -- "
              "Contextual Grounding Check is likely not enabled on this guardrail)")
```

If grounding check is enabled with reasonable thresholds: Case A
(grounded answer) should show a high `GROUNDING` score and
`action: NONE` overall; Case B (hallucinated "30 days, plus 5 personal
days" — neither number appears in the context) should show a low
`GROUNDING` score and `action: GUARDRAIL_INTERVENED`.

If it's NOT enabled: both cases return `action: NONE` and no
`contextualGroundingPolicy` key appears anywhere in `assessments` — the
loop above prints the "likely not enabled" warning for both. That's the
honest failure mode this exercise is built to surface: a passing
`action: NONE` from an unconfigured check looks identical to a genuinely
grounded answer unless you inspect `assessments` yourself.

**Note on why the hallucinated answer might still be caught with
grounding check *disabled*, via a different signal**: if your guardrail
also has PII/other content filters enabled, extra unrelated policies
could still fire on OUTPUT content for reasons unrelated to grounding —
don't assume a `GUARDRAIL_INTERVENED` result on the OUTPUT side is
always about grounding specifically; always check which policy inside
`assessments` actually fired.
