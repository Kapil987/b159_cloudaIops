# 02: Feedback form surviving its own rerun

Diagrams for `02_feedback_form_session_state.py`.

## Problem we are solving

A user submits feedback and then clicks a "Helpful" button under it. That click is a new rerun, `submitted` is False again, and the card showing their feedback vanishes. Anything shown after an action must survive later, unrelated reruns.
In this exercise you save the submission in `st.session_state["last_feedback"]` and render the card from that, not from `submitted`. Two buttons then set the rating on the saved dict.
Done when: the card stays on screen after you click Helpful or Not helpful, and the rating shows under it.

## submitted is one-shot, session_state is not

```mermaid
sequenceDiagram
    participant Browser
    participant App as Streamlit script
    participant State as st.session_state

    Browser->>App: type comment, click "Submit feedback"
    App->>App: submitted = True (this rerun only)
    App->>State: last_feedback = {comment, rating: None}
    App-->>Browser: render card

    Browser->>App: click "Helpful"
    App->>App: submitted = False (form wasn't touched this time)
    App->>State: read last_feedback (still there from before)
    App->>State: last_feedback.rating = "up"
    App->>App: st.rerun()
    App-->>Browser: render card, rating shown
```

## Why the card can't be guarded by `submitted`

```mermaid
flowchart TB
    Sub["if submitted: (local var)"] --> SubTrue["True on exactly ONE rerun,\nright after clicking Submit"]
    SubTrue --> SubFalse["False on every later rerun,\nincluding the rating buttons' own reruns"]
    SubFalse --> Gone["Card would vanish the instant\nyou click a rating button"]

    Guard["if 'last_feedback' in st.session_state:"] --> GuardTrue["True on every rerun,\nfrom the moment it's first set"]
    GuardTrue --> Stays["Card survives rating clicks\nand anything else clicked after"]
```

`submitted` only answers "was the form just submitted, this exact rerun." `session_state` answers "does this still exist, no matter what else happened since."
