# Solutions -- Streamlit Basics

## 01_login_flow_query_params.py

```python
def fake_exchange_code_for_user(code: str) -> dict:
    return {"email": f"{code}@example.com", "roles": ["employee"]}
```

```python
if "user" not in st.session_state:
    if "code" in query_params:
        code = query_params["code"]
        st.session_state["user"] = fake_exchange_code_for_user(code)
        st.query_params.clear()
        st.rerun()
    else:
        st.write("Not logged in.")
        st.link_button("Simulate login redirect", "?code=demo-123")
        st.stop()
```

```python
with st.sidebar:
    ...
    if st.button("Log out"):
        del st.session_state["user"]
        st.query_params.clear()
        st.rerun()
```

Without clearing `query_params` before storing the user, a second rerun
(e.g. clicking any other widget) would see `"code" in query_params` still
`True` and re-run the exchange again -- harmless with the fake exchange
here, but a real Auth0 `code` is single-use and the second exchange would
fail with an error from Auth0's token endpoint.

## 02_feedback_form_session_state.py

```python
with st.form("feedback_form", clear_on_submit=True):
    comment = st.text_area("What did you think?")
    submitted = st.form_submit_button("Submit feedback")

if submitted and comment:
    st.session_state["last_feedback"] = {"comment": comment, "rating": None}
```

```python
if "last_feedback" in st.session_state:
    feedback = st.session_state["last_feedback"]
    with st.container(border=True):
        st.write(f"**Last submission:** {feedback['comment']}")
        col_up, col_down = st.columns(2)
        if col_up.button("Helpful"):
            feedback["rating"] = "up"
            st.rerun()
        if col_down.button("Not helpful"):
            feedback["rating"] = "down"
            st.rerun()
        if feedback["rating"]:
            st.caption(f"You rated this: {feedback['rating']}")
```

`submitted` is only `True` on the rerun immediately following the form
submit -- every later rerun (including the ones the rating buttons
themselves trigger) has `submitted == False`. The card needs its own
`"last_feedback" in st.session_state` guard because that's the only thing
that stays `True` across all those later reruns.

## 03_upload_acl_and_approval_queue.py

```python
uploaded_file = st.file_uploader("Choose a file", type=["txt", "md"])
acl = st.multiselect("Who can access this document?", ACL_OPTIONS, default=["public"])

if st.button("Upload", disabled=uploaded_file is None or not acl):
    st.session_state["pending_docs"].append(
        {"filename": uploaded_file.name, "acl": acl, "status": "pending"}
    )
    st.rerun()
```

```python
for i, doc in enumerate(st.session_state["pending_docs"]):
    if doc["status"] != "pending":
        continue
    with st.container(border=True):
        st.write(f"**{doc['filename']}**")
        st.caption(f"acl={doc['acl']}")
        col_approve, col_reject = st.columns(2)
        if col_approve.button("Approve", key=f"approve-{i}"):
            doc["status"] = "approved"
            st.rerun()
        if col_reject.button("Reject", key=f"reject-{i}"):
            doc["status"] = "rejected"
            st.rerun()
```

UI-only button hiding stops an honest user clicking through the UI, but
does nothing against someone who calls the backend endpoint directly
(curl, Postman, a script) -- that's why the real project's `api.py` also
re-checks roles server-side on `/documents/{id}/approve`, not just
`streamlit_app.py` hiding the button.

## 04_mini_acl_chat_capstone.py

```python
if "user" not in st.session_state:
    if "code" in query_params:
        code = query_params["code"]
        st.session_state["user"] = fake_exchange_code_for_user(code)
        st.query_params.clear()
        st.rerun()
    else:
        st.write("Not logged in.")
        st.link_button("Log in as employee", "?code=demo-employee")
        st.link_button("Log in as hr", "?code=demo-hr")
        st.stop()
```

```python
principals = ["public"] + [f"role:{r}" for r in user["roles"]]
```

```python
if submitted and query:
    visible_docs = [
        doc for doc in KNOWLEDGE_BASE if set(doc["acl"]) & set(principals)
    ]
    st.session_state["last_turn"] = {"query": query, "visible_docs": visible_docs}
```

```python
if "last_turn" in st.session_state:
    turn = st.session_state["last_turn"]
    st.markdown(f"### You asked: {turn['query']}")
    with st.expander("Retrieved context"):
        if turn["visible_docs"]:
            for doc in turn["visible_docs"]:
                st.write(doc["text"])
        else:
            st.info("No documents visible to your role for this query.")
```

**Good practice: clear `last_turn` on Log out too.** The sidebar's Log out
button (already in the exercise file) deletes `user` but not `last_turn`.
In this app that can't leak anything: the login buttons are
`st.link_button`s, which open a new tab, and a new tab is a new session
with an empty `session_state`. But if a login ever happened inside the same
session, the next user would see the previous user's saved answer. So
forget it on logout:

```python
if st.button("Log out"):
    del st.session_state["user"]
    st.session_state.pop("last_turn", None)  # forget the previous user's answer
    st.query_params.clear()
    st.rerun()
```

Logout must clear everything that belonged to the previous user, not just
the `user` key.

The hr user's `principals` includes `role:hr`, so the salary-bands
document (`acl: ["role:hr"]`) shows up in their expander; the
employee-only user's `principals` never includes `role:hr`, so that same
document never appears for them, regardless of the question text --
the filtering runs on `principals`, not on what was asked.
