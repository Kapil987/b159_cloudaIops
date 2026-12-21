"""
Exercise 4 (capstone for this folder) -- Mini ACL-filtered chat, combining
everything from exercises 1-3 into one flow that mirrors streamlit_app.py
end to end.

Pieces you've already built, now working together:
  - Exercise 1's login gate (query_params + session_state["user"])
  - Exercise 2's "stash the last turn so post-answer buttons still work"
    pattern (session_state["last_turn"])
  - Exercise 3's ACL tags on documents

New here: turning a logged-in user's roles into "principals" and using
them to filter a fake knowledge base -- the exact ACL-check shape
app/auth.py and api.py use for real:

    principals = ["public"] + [f"role:{r}" for r in user["roles"]]
    visible = [doc for doc in knowledge_base if set(doc["acl"]) & set(principals)]

Plus st.expander for collapsible retrieved-context cards, matching the
"Retrieved context" expander in the real chat page.

Run:
    streamlit run 04_mini_acl_chat_capstone.py

PREDICT FIRST: two fake users are provided below with different roles.
Log in as each one (via the two buttons) and ask the same question. Will
they see the same retrieved documents in the expander? Why or why not?
"""
import streamlit as st

FAKE_USERS = {
    "demo-employee": {"email": "alex@example.com", "roles": ["employee"]},
    "demo-hr": {"email": "priya@example.com", "roles": ["employee", "hr"]},
}

KNOWLEDGE_BASE = [
    {"text": "The office is open Monday-Friday, 9am-6pm.", "acl": ["public"]},
    {"text": "Standard leave policy: 20 days per year for all employees.", "acl": ["role:employee"]},
    {"text": "Salary bands are confidential and reviewed annually.", "acl": ["role:hr"]},
]

st.title("Exercise 4: Mini ACL-filtered chat")

query_params = st.query_params


def fake_exchange_code_for_user(code: str) -> dict:
    """code is one of FAKE_USERS's keys here, standing in for a real
    Auth0 `sub`/roles-claim lookup."""
    return FAKE_USERS[code]


# ---------------------------------------------------------------------------
# WHAT'S THE FLOW HERE? (read this before TODO 1)
#
# This wires exercises 1-3 together into one end-to-end flow:
#
#   1. LOGIN (exercise 1's pattern): same query_params -> session_state
#      gate, but now there are two fake login links instead of one, so you
#      can test both roles without restarting the app. `code` here is one
#      of FAKE_USERS's keys ("demo-employee" or "demo-hr") instead of an
#      arbitrary string -- fake_exchange_code_for_user just looks it up.
#
#   2. PRINCIPALS: a logged-in user's `roles` list (e.g. ["employee", "hr"])
#      gets turned into a `principals` list: ["public"] plus "role:X" for
#      every role they hold. This is the exact shape app/auth.py uses for
#      real. "public" is always included so that public documents are
#      visible to literally everyone, logged in or not.
#
#   3. FILTERING: each doc in KNOWLEDGE_BASE has its own `acl` list (same
#      idea as exercise 3's upload tags). A doc is visible to a user only
#      if their `principals` and the doc's `acl` share at least one string
#      -- that's what `set(doc["acl"]) & set(principals)` checks. Note this
#      filter runs on the LOGGED-IN USER's roles, not on the question text
#      -- asking "what's my salary band" as an employee still returns
#      nothing, because the check never looks at what was asked.
#
#   4. PERSISTING THE TURN (exercise 2's pattern): the question + the
#      filtered doc list get stashed in session_state["last_turn"] so the
#      st.expander below survives any rerun caused by interacting with the
#      expander itself.
# ---------------------------------------------------------------------------

# TODO 1: same login gate shape as exercise 1, but with TWO login links
# (one per FAKE_USERS key) so you can test both roles without restarting
# the app:
#   st.link_button("Log in as employee", "?code=demo-employee")
#   st.link_button("Log in as hr", "?code=demo-hr")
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

user = st.session_state["user"]

with st.sidebar:
    st.write(f"Logged in as **{user['email']}**")
    st.write(f"Roles: {user['roles']}")
    if st.button("Log out"):
        del st.session_state["user"]
        # GOOD PRACTICE (not in the original exercise): also forget the last
        # answer. Here it can't leak, because the login link_buttons open a
        # new tab (= a new session with empty session_state). But if a login
        # ever happened in the same session, the next user would see this
        # user's saved answer. Logout should clear everything that belonged
        # to the user, not just "user".
        st.session_state.pop("last_turn", None)
        st.query_params.clear()
        st.rerun()

# TODO 2: build `principals` from user["roles"], matching app/auth.py's
# `["public"] + [f"role:{r}" for r in user["roles"]]` exactly.
principals = ["public"] + [f"role:{r}" for r in user["roles"]]

st.caption(f"Your principals: {principals}")

with st.form("ask_form"):
    query = st.text_input("Ask a question (any text -- this demo doesn't do real retrieval)")
    submitted = st.form_submit_button("Ask")

if submitted and query:
    # TODO 3: filter KNOWLEDGE_BASE down to only docs whose acl overlaps
    # with `principals` (set(doc["acl"]) & set(principals)) -- this is the
    # ACL check itself, done in plain Python, no database needed.
    visible_docs = [
        doc for doc in KNOWLEDGE_BASE if set(doc["acl"]) & set(principals)
    ]

    # TODO 4: stash query + visible_docs into
    # st.session_state["last_turn"] as a dict, same reasoning as exercise 2
    # -- so the expander below survives whatever rerun clicking inside it
    # might cause.
    st.session_state["last_turn"] = {"query": query, "visible_docs": visible_docs}

if "last_turn" in st.session_state:
    turn = st.session_state["last_turn"]
    st.markdown(f"### You asked: {turn['query']}")

    # TODO 5: st.expander("Retrieved context") containing one st.write per
    # visible doc's text -- if visible_docs is empty, show
    # st.info("No documents visible to your role for this query.") instead.
    with st.expander("Retrieved context"):
        if turn["visible_docs"]:
            for doc in turn["visible_docs"]:
                st.write(doc["text"])
        else:
            st.info("No documents visible to your role for this query.")


# ---------------------------------------------------------------------------
# Reflection questions
#
# 1. Log in as "demo-employee", ask a question, note what's in the
#    expander. Log out, log back in as "demo-hr", ask the SAME question.
#    What's different, and which line of code is responsible for that
#    difference -- the question text, or something about `principals`?
#
# 2. `principals` always includes "public" even for a user with zero
#    roles. What would break for every single user if that hardcoded
#    "public" entry were removed?
#
# 3. This exercise filters KNOWLEDGE_BASE in the Streamlit script itself.
#    The real project does this exact same set-intersection check inside
#    api.py (the FastAPI backend), not in streamlit_app.py. Given that
#    streamlit_app.py is "just a thin HTTP client," what would go wrong
#    security-wise if the ACL filtering logic you just wrote were the
#    ONLY place this check happened, in a real deployed app?
# ---------------------------------------------------------------------------
#
# Answers
#
# 1. employee sees 2 docs (office hours, leave policy); hr sees 3 (plus
#    salary bands), for the SAME question. The difference comes from the
#    `principals` line: hr's principals include "role:hr", which matches the
#    salary doc's acl. The question text is never looked at by the filter.
#
# 2. Every user would lose the public documents (office hours), because
#    "public" would no longer be in anyone's principals, so no acl of
#    ["public"] could ever match. A user with zero roles would see nothing.
#
# 3. The browser never touches the filter, but anyone could skip the UI and
#    call the backend directly. If the backend returned all chunks and only
#    the Streamlit page filtered them, a curl call would get every
#    document, salary bands included. The filter must run on the server.
#    And the server must work out the principals itself, from a VERIFIED
#    login token, not from a principals/roles list the caller sends;
#    otherwise the caller can just send ["role:hr"] and get the same result.
# ---------------------------------------------------------------------------
