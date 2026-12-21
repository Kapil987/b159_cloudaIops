"""
Exercise 0 (start here) -- A fully working tour of the Streamlit
concepts every exercise in this folder leans on. Nothing to fill in here --
just run it, click things, and read the comments next to whatever you just
clicked.

Run:
    uv sync # first time only, installs the shared env from the parent folder
    uv run streamlit run 00_streamlit_essentials.py

Once this makes sense, move on to 01_login_flow_query_params.py, where the
same building blocks show up again but with the implementation blanked out
for you to write.
"""
import time
print(f"--- SCRIPT RERAN at {time.strftime('%H:%M:%S')} ---")

import streamlit as st

st.title("Exercise 0: Streamlit essentials (fully working, nothing to write)")

# Shared counter, incremented exactly once per script execution, used in
# sections 4 and 5 below to compare how many reruns each approach costs.
if "rerun_count" not in st.session_state:
    st.session_state["rerun_count"] = 0
st.session_state["rerun_count"] += 1

# ---------------------------------------------------------------------------
# 1. THE RERUN MODEL -- the one thing to internalize before anything else
#    about Streamlit makes sense.
#
# Every time you interact with a widget (click a button, type in a box,
# move a slider), Streamlit does NOT patch just that widget -- it re-runs
# THIS ENTIRE SCRIPT, top to bottom, from scratch. Plain local variables are
# recreated on every rerun and forget whatever they held before.
# ---------------------------------------------------------------------------
st.header("1. The rerun model")

plain_local_counter = 0  # recreated as 0 on EVERY rerun -- watch it never move
if st.button("Increment the (broken) local counter"):
    plain_local_counter += 1
st.write(f"Local counter (always resets to 0): {plain_local_counter}")

st.caption(
    "Click the button above a few times. The number never goes past 1 "
    "because `plain_local_counter = 0` runs again at the top of the script "
    "on every single rerun -- there is no memory between reruns unless you "
    "explicitly ask for it. That's what section 2 is for."
)

# ---------------------------------------------------------------------------
# 2. st.session_state -- a dict that SURVIVES reruns, scoped to one browser
#    tab/session. This is Streamlit's only memory across reruns.
# ---------------------------------------------------------------------------
st.header("2. st.session_state (state that survives reruns)")

if "real_counter" not in st.session_state:
    st.session_state["real_counter"] = 0  # only runs once, ever, per session

if st.button("Increment the (working) session_state counter"):
    st.session_state["real_counter"] += 1

st.write(f"Session counter (keeps counting): {st.session_state['real_counter']}")

st.caption(
    "Same rerun-every-click behavior as section 1, but this number keeps "
    "climbing -- because it's read from and written to "
    "st.session_state, which Streamlit does NOT reset on rerun. Every "
    "exercise in this folder (login state, form submissions, chat turns) "
    "is this exact pattern, just with a dict instead of an int."
)

# ---------------------------------------------------------------------------
# 3. st.query_params -- reads the URL's ?key=value query string. This is
#    how a real OAuth provider (or anything else) hands data back to your
#    app via a browser redirect, since there's no other way for an outside
#    page to "call into" a running Streamlit script.
# ---------------------------------------------------------------------------
st.header("3. st.query_params (reading the URL)")

query_params = st.query_params
st.write("Current query params:", dict(query_params))

st.link_button("Add ?greeting=hello to the URL", "?greeting=hello")
if "greeting" in query_params:
    st.success(f"Found greeting={query_params['greeting']!r} in the URL.")
    if st.button("Clear query params"):
        st.query_params.clear()
        st.rerun()

st.caption(
    "Click the link button -- it navigates to this same app with "
    "?greeting=hello glued on, which is functionally what happens when an "
    "OAuth provider redirects back to you with ?code=.... Exercise 1 reads "
    "a ?code= this exact way."
)

# ---------------------------------------------------------------------------
# 4. THE PROBLEM -- plain widgets with no st.form. text_input does NOT
#    rerun on every keystroke -- it commits (and reruns) on blur (click
#    away) or Enter. checkbox reruns immediately on click, since there's
#    no "still typing" state for it. The problem st.form actually solves:
#    each widget commits and reruns SEPARATELY. Type a name, click away
#    (+1 rerun), then toggle the checkbox (+1 more rerun) -- that's two
#    reruns for what feels like filling in one form.
# ---------------------------------------------------------------------------
st.header("4. The problem: no batching (each field reruns separately)")

name_unbatched = st.text_input("Your name (no form)")
excited_unbatched = st.checkbox("I'm excited to learn Streamlit (no form)")

st.write(f"Total reruns since this page loaded: {st.session_state['rerun_count']}")
st.write(f"Live values: name={name_unbatched!r}, excited={excited_unbatched}")

st.caption(
    "Type a name, then click somewhere else on the page (not the checkbox) "
    "-- 'Total reruns' jumps by one right there, because losing focus "
    "commits the text_input. Now toggle the checkbox -- it jumps again, "
    "separately. Two fields, two separate reruns. With more fields you get "
    "more separate reruns, one per field you interact with. Section 5 "
    "below has the exact same two inputs, batched into a single rerun "
    "that only fires on Submit."
)

# ---------------------------------------------------------------------------
# 5. THE FIX -- st.form batches multiple widgets into ONE submission.
#    Nothing inside the `with st.form(...)` block reruns the script on its
#    own commit anymore -- not text_input's blur, not checkbox's click.
#    Only the submit button triggers a rerun, and by then every widget's
#    value is collected and handed to you together, in that one rerun.
# ---------------------------------------------------------------------------
st.header("5. st.form (the fix: one rerun for the whole form, not one per field)")

with st.form("demo_form"):
    name = st.text_input("Your name")
    excited = st.checkbox("I'm excited to learn Streamlit")
    submitted = st.form_submit_button("Submit")

if submitted:
    st.session_state["last_submission"] = {"name": name, "excited": excited}

st.write(f"Total reruns since this page loaded: {st.session_state['rerun_count']}")

if "last_submission" in st.session_state:
    sub = st.session_state["last_submission"]
    with st.container(border=True):
        st.write(f"**Last submission:** {sub['name']} (excited={sub['excited']})")

st.caption(
    "Note the number above, then type a name, click away, and toggle the "
    "checkbox, same as you did in section 4. It doesn't move: no rerun "
    "happened, because nothing inside a form commits on its own. Now "
    "click Submit -- it jumps by exactly one, same shared counter from "
    "section 4, since it's really counting reruns of the whole script, "
    "not per-section. The 'Last submission' card is stashed in "
    "session_state (section 2) so it survives whatever you do next -- "
    "try clicking the counter buttons above after submitting and watch "
    "the card stay put."
)

# ---------------------------------------------------------------------------
# What's next
#
# Every exercise from here on (01-04) combines these four pieces:
#   - session_state to make something "stick" across reruns
#   - query_params to receive a fake OAuth redirect
#   - st.form to batch a submission
#   - st.rerun() to force an immediate rerun right after a state change,
#     instead of waiting for the next click
#
# Open 01_login_flow_query_params.py next -- the TODOs there ask you to
# write the login-gate version of sections 2 and 3 above from scratch.
# ---------------------------------------------------------------------------
