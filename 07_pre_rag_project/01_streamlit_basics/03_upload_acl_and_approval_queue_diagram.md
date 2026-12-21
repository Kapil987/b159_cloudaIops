# 03: Upload + approval queue

Diagrams for `03_upload_acl_and_approval_queue.py`.

## Problem we are solving

HR uploads a policy document, and nobody has decided who may read it or whether a manager has approved it. Without access tags and a review step, a salary file could be visible to everyone, or sit unreviewed.
In this exercise you tag each upload with an access list (such as `public` or `role:hr`), add it to a pending list in `st.session_state`, and approve or reject it from a queue of cards. Each button gets a unique key and calls `st.rerun()`.
Done when: an uploaded file appears under Pending approvals with its tags, and Approve or Reject moves it to Decided documents right away.

## Upload -> pending -> approve/reject -> decided

```mermaid
flowchart LR
    U["Upload: file + acl tags\n(e.g. ['public', 'role:hr'])"] --> P["Append dict to\nsession_state.pending_docs\nstatus=pending"]
    P --> Q[Pending approvals queue]
    Q -->|Approve| A1[doc.status = approved]
    Q -->|Reject| A2[doc.status = rejected]
    A1 --> RR[st.rerun forces a repaint]
    A2 --> RR
    RR --> D[Card moves from Pending to Decided]
```

`st.rerun()` matters because Streamlit only redraws when a rerun happens. The status flips instantly in memory, but the already-drawn card on screen doesn't know that until the next rerun.

## The security gap: hiding a button isn't the same as checking a role

```mermaid
flowchart TB
    subgraph UIOnly["Hide the button in the UI"]
        E1[Non-manager loads the page] --> E2[Approve/Reject buttons hidden]
        E3["Attacker calls the backend directly\n(curl, Postman, a script)"] --> E4["No button to hide --\nrequest still goes through"]
    end

    subgraph BackendCheck["Backend also checks the role"]
        F1["Any caller, UI or curl"] --> F2["api.py re-checks role server-side"]
        F2 -->|not manager| F3[403 Forbidden]
        F2 -->|is manager| F4[Approve/Reject succeeds]
    end
```

Hiding a button only stops someone clicking through the UI politely. The backend has to re-check the role on the actual request, or the check does nothing against anyone who skips the UI.
