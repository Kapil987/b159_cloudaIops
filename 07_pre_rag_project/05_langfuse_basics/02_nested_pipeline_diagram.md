# 02: Nested parent and child spans

Diagrams for `02_nested_pipeline.py`.

## Problem we are solving

A real request goes through several stages: clean the input, call the LLM, tidy the output. When the final answer looks bad, one flat span can't tell you which stage caused it.
In this exercise you open a root span `pipeline_run` and open one child span inside it for each of the three stages, each with its own input and output.
Done when: the dashboard shows one `pipeline_run` trace that expands into three child spans (`clean_input`, `call_llm`, `format_output`), each with its own input and output.

## Span tree

Each child span is opened with a `with` block inside the root's `with` block. That nesting is the only thing that links them, no parent ID is passed.

```mermaid
flowchart TB
    Root["pipeline_run (root span)"] --> S1["clean_input"]
    Root --> S2["call_llm"]
    Root --> S3["format_output"]
    S1 -->|"output_cleaned_text"| S2
    S2 -->|"output_raw_answer"| S3
    S3 -->|"output_final"| Root
```

The arrows show data moving from stage to stage. The last stage's result is also written onto the root span as `output_final`.

## Output versus metadata

`set_attribute` decides where a value goes by its name.

```mermaid
flowchart LR
    A["set_attribute with key output_xxx"] --> B["span output field"]
    C["set_attribute with any other key, e.g. model"] --> D["span metadata"]
```

In `call_llm`, `output_raw_answer` goes to the output, while `model` goes to metadata. The dashboard then shows the result prominently and keeps side facts separate.
