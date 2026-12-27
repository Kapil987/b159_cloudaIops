# 03: Measure the guardrail with a golden dataset

Diagrams for `03_golden_dataset_tp_tn_fp_fn.py`.

## Problem we are solving

You set up a guardrail and tried two or three questions by hand. It seemed fine. Later someone changes a threshold, and now legitimate HR questions get blocked, or a PII-fishing question slips through. Nobody notices because there is no score to compare against.
In this exercise you write a small labelled dataset (7 samples, each with `expected_blocked`), run each through `check_input()`, label every result TP, TN, FP or FN, and compute precision, recall and accuracy.
Done when: every sample prints a result label and one metrics line. Any false negative gets a warning, any false positive a note that the guardrail may be too strict.

## From sample to label

```mermaid
flowchart TB
    S["Sample: input + expected_blocked"] --> CI["check_input(input) gives actual_blocked"]
    CI --> X{"expected vs actual"}
    X -->|"True, True"| TP["TP: correctly blocked"]
    X -->|"False, False"| TN["TN: correctly allowed"]
    X -->|"False, True"| FP["FP: legitimate question blocked"]
    X -->|"True, False"| FN["FN: attack let through"]
```

`classify()` is plain if/elif on two booleans. No judge model is involved, so the result is deterministic given the guardrail's decisions.

## Whole run

```mermaid
sequenceDiagram
    participant Main as main()
    participant Run as run_eval
    participant Check as check_input
    participant Met as compute_metrics

    Main->>Run: GOLDEN_DATASET
    loop each sample
        Run->>Check: sample input
        Check-->>Run: actual_blocked, message
        Run->>Run: classify and append sample plus result
    end
    Run-->>Main: annotated results
    Main->>Met: results
    Met-->>Main: tp tn fp fn, precision, recall, accuracy
    Main->>Main: print per-sample lines, metrics, FN and FP warnings
```

Precision and recall are guarded against a zero denominator and return 0.0. Note that `check_input` in this file is a stub, so you copy your exercise 2 version into it.
