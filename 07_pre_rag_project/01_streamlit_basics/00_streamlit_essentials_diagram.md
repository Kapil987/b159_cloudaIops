# 00: The rerun model, session_state, and form batching

Diagrams for `00_streamlit_essentials.py`.

## Problem we are solving

A new learner writes a counter with a normal variable, clicks the button, and it never goes past 1. Streamlit reruns the whole script on every click, so the variable is recreated each time. Typing in two fields also fires two reruns, which feels broken.
In this exercise you compare a plain local counter with an `st.session_state` counter, then compare two loose fields with the same fields inside `st.form`.
Done when: the local counter stays at 1, the session counter keeps climbing, and the form fields trigger one rerun on Submit instead of one per field.

## The rerun model

Every widget click reruns the whole script from the top. A plain local variable is recreated each time; `st.session_state` is not.

```mermaid
sequenceDiagram
    participant Browser
    participant Script as Whole script (top to bottom)
    participant State as st.session_state

    Browser->>Script: click "Increment local counter"
    Script->>Script: plain_local_counter = 0 (recreated)
    Script->>Script: plain_local_counter += 1
    Script-->>Browser: render local=1

    Browser->>Script: click "Increment session_state counter"
    Script->>Script: plain_local_counter = 0 (recreated again)
    Script->>State: real_counter += 1
    Script-->>Browser: render local=0, session=N+1
```

Local counter never gets past 1. Session counter keeps climbing, because it lives outside the script's own variables.

## The batching problem (section 4) vs the fix (section 5)

Without `st.form`, each field commits and reruns on its own. With `st.form`, nothing commits until Submit.

```mermaid
flowchart TB
    subgraph Problem["No st.form"]
        A1[Type name, click away] --> R1[Rerun]
        A2[Toggle checkbox] --> R2[Rerun]
    end

    subgraph Fix["st.form"]
        B1[Type name, click away] --> N1[No rerun]
        B2[Toggle checkbox] --> N2[No rerun]
        N1 --> B3[Click Submit]
        N2 --> B3
        B3 --> R3[One rerun, both values delivered together]
    end
```

Two fields outside a form cost two separate reruns. Inside a form, the same two fields cost zero reruns until you submit, then exactly one.

No `SOLUTIONS.md` entry for this one, `00_streamlit_essentials.py` is already fully working, nothing to implement.
