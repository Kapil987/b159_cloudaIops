# 04: Mini ACL-filtered chat (capstone)

Diagrams for `04_mini_acl_chat_capstone.py`. Combines exercise 1's login, exercise 2's persistence pattern, and exercise 3's ACL tags.

## Problem we are solving

An employee and an HR person ask the same question in a company chat. If the app searches every document, the employee can read salary bands. The answer must only use documents the logged-in user is allowed to see.
In this exercise you combine the login gate, the saved last turn, and the access tags. You turn the user's roles into principals (`public` plus `role:<name>`), keep only the documents whose tags overlap, and save the result in `st.session_state["last_turn"]`.
Done when: the employee sees two documents in "Retrieved context", the HR user sees three, and the answer stays on screen after other clicks.

## Login -> principals -> filter -> persist -> render

```mermaid
flowchart TB
    L["Login as demo-employee or demo-hr\n(exercise 1's query_params -> session_state gate)"] --> R[user.roles]
    R --> P["principals = ['public'] + ['role:' + r for r in roles]"]
    P --> F["Filter KNOWLEDGE_BASE:\nvisible if set(doc.acl) & set(principals)"]
    F --> T["Stash query + visible_docs in\nsession_state.last_turn\n(exercise 2's pattern)"]
    T --> Ex["st.expander renders turn.visible_docs,\nsurvives any rerun from interacting with the expander"]
```

## Same question, different principals, different results

```mermaid
flowchart LR
    subgraph Employee["demo-employee, roles=[employee]"]
        PE["principals = [public, role:employee]"]
        PE --> D1["Office hours (acl: public)"]
        PE --> D2["Leave policy (acl: role:employee)"]
        PE -.not visible.-> D3["Salary bands (acl: role:hr)"]
    end

    subgraph HR["demo-hr, roles=[employee, hr]"]
        PH["principals = [public, role:employee, role:hr]"]
        PH --> D4["Office hours"]
        PH --> D5["Leave policy"]
        PH --> D6["Salary bands (acl: role:hr)"]
    end
```

The filter runs on `principals`, never on the question text. Asking "what's my salary band" as an employee still returns nothing, because `role:hr` was never in their principals to begin with.

Same UI-vs-backend caveat as exercise 3 applies here: this filtering happens inside the Streamlit script itself. In the real project, the identical set-intersection check runs inside `api.py`, not `streamlit_app.py`, because the Streamlit layer is just a thin HTTP client and can't be the only thing enforcing access.
