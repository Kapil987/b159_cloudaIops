# 03: Break it on purpose

Diagrams for `03_break_it_on_purpose.py`.

## Problem we are solving

A team adds a quality metric to their dashboard and trusts it. Nobody has checked that it drops when an answer is wrong. A metric that scores a bad answer at 0.9 is worse than no metric.
In this exercise you write two answers for the same question and the same context. One is faithful. The other states something the context never says, such as a different return window.
You score both with `faithfulness` and compare.
Done when: the faithful row scores clearly higher than the unfaithful row.

## Two rows, one context

```mermaid
flowchart TB
    Ctx["Same context: returns within 30 days for a full refund"] --> R1["Row 1: faithful answer"]
    Ctx --> R2["Row 2: answer that contradicts the context"]
    R1 --> E["evaluate with faithfulness"]
    R2 --> E
    E --> S1["High score expected"]
    E --> S2["Low score expected"]
```

Only the `answer` text differs between rows. If both scores come out close, check that the right answer is paired with the right context.

## Reading the result

```mermaid
flowchart LR
    G["Gap between the two scores"] --> Big{"Large gap?"}
    Big -- yes --> T["Metric can tell good from bad on obvious cases"]
    Big -- no --> C["Check wiring, then the judge model or prompt"]
```

This test uses an obvious contradiction. Passing it does not prove the metric catches subtle errors.
