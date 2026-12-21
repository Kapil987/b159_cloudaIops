"""
Exercise 2 -- A mini feedback form that survives a rerun with st.session_state.

The real project's streamlit_app.py stores the last Q&A turn in
st.session_state["last_turn"] specifically so the thumbs-up/down buttons
below the answer keep working: clicking either button triggers a rerun
(every Streamlit button click does), and without something durable holding
onto "the last question, answer, and sources," that whole block of the
screen would vanish the instant you clicked feedback on it.

This exercise builds the same pattern with a form instead of a chat
answer: submit feedback, have it survive the rerun that the submit itself
causes, and render a persistent "last submission" card.

Run:
    streamlit run 02_feedback_form_session_state.py

PREDICT FIRST: after you submit the form once, its text input clears (that's
because we create the form with clear_on_submit=True -- it resets
widget values on submit). If
"last submission" ALSO disappeared at that exact moment, would that be a
form problem or a session_state problem?
"""
import streamlit as st

st.title("Exercise 2: Feedback form + session_state")

st.write("Submit feedback below, then click one of the rating buttons under it.")

# ---------------------------------------------------------------------------
# WHAT'S THE FLOW HERE? (read this before TODO 1)
#
# Walk through what actually happens, rerun by rerun:
#
#   Rerun A (you type in the box and click "Submit feedback"):
#     - `submitted` is True for this ONE rerun only.
#     - You write st.session_state["last_feedback"] = {...} -- this dict now
#       lives outside the normal top-to-bottom script variables, so it will
#       still exist on every future rerun.
#     - The form's text_area visually clears itself (clear_on_submit=True
#       resets the form's widgets after a submit) -- but that's just the INPUT box
#       resetting, not the feedback you already saved.
#
#   Rerun B (you click "Helpful" or "Not helpful" under the card):
#     - `submitted` is False this time -- the form wasn't touched, a
#       different button was. If the card's visibility depended on
#       `submitted`, it would vanish right here.
#     - But `st.session_state["last_feedback"]` is still there from Rerun
#       A, so the `if "last_feedback" in st.session_state:` guard still
#       renders the card, and you can then mutate
#       feedback["rating"] = "up"/"down" and rerun again.
#
# The key idea: `submitted` answers "was the form JUST submitted, this
# exact rerun?" -- it is worthless for deciding whether to keep SHOWING
# something across later, unrelated reruns. `session_state` is the only
# thing that answers "does this still exist, no matter what else got
# clicked since?"
# ---------------------------------------------------------------------------

# TODO 1: Build the form.
#   - with st.form("feedback_form", clear_on_submit=True):
#       comment = st.text_area("What did you think?")
#       submitted = st.form_submit_button("Submit feedback")
with st.form("feedback_form", clear_on_submit=True):
    comment = st.text_area("What did you think?")
    submitted = st.form_submit_button("Submit feedback")

if submitted and comment:
    # TODO 2: Stash this submission in st.session_state["last_feedback"] as
    # a dict with keys "comment" and "rating" (rating starts as None --
    # nothing has been rated yet). This is the ONLY place in the whole file
    # that should create/overwrite st.session_state["last_feedback"].
    st.session_state["last_feedback"] = {"comment": comment, "rating": None}


# TODO 3: Render the persistent card, but ONLY if a submission exists.
# Use `if "last_feedback" in st.session_state:` as the guard -- this is
# what makes it survive the rerun that clicking a rating button causes,
# even though `submitted` above will be False on that rerun (the form
# wasn't touched, the rating button was).
# if "last_feedback" in st.session_state:
if submitted:
    feedback = st.session_state["last_feedback"]

    with st.container(border=True):
        st.write(f"**Last submission:** {feedback['comment']}")

        # TODO 4: Two side-by-side buttons using st.columns(2), mirroring
        # the real thumbs-up/down pattern in streamlit_app.py. Clicking
        # either one should set feedback["rating"] to "up" or "down" and
        # call st.rerun() (the rerun isn't strictly required for the
        # rating to show below, but the real app always reruns after a
        # state-changing click -- do it here too and observe why it's
        # good practice).
        col_up, col_down = st.columns(2)
        if col_up.button("Helpful"):
            feedback["rating"] = "up"
            st.rerun()
        if col_down.button("Not helpful"):
            feedback["rating"] = "down"
            st.rerun()

        if feedback["rating"]:
            st.caption(f"You rated this: {feedback['rating']}")


# ---------------------------------------------------------------------------
# Reflection questions
#
# 1. `submitted` is a fresh local variable every single rerun -- it's True
#    for exactly one rerun (the one right after you click "Submit
#    feedback") and False every rerun after that, including the ones
#    triggered by the rating buttons. Given that, why does the persistent
#    card need its OWN `if "last_feedback" in st.session_state:` guard
#    instead of just reusing `if submitted:`?
#
# 2. Try deleting `st.session_state["last_feedback"] = ...` and replacing
#    it with a plain local variable `last_feedback = {...}`. Submit the
#    form, then click a rating button. What disappears, and exactly which
#    rerun does it disappear on?
#
# 3. The real app's version of this pattern (last_turn) holds an LLM
#    answer plus retrieved context plus a trace_id -- much more than this
#    toy comment/rating. Why does putting ALL of that in one
#    session_state dict (rather than several separate session_state keys)
#    make the rating buttons' logic simpler?
# ---------------------------------------------------------------------------
#
# Answers
#
# 1. `submitted` is True only on the rerun right after the form submit.
#    Clicking "Helpful" starts a new rerun where `submitted` is False, so
#    `if submitted:` would hide the card at the exact moment you try to rate
#    it. "last_feedback" in st.session_state stays True on every later
#    rerun, until something deletes it.
#
# 2. The card disappears on Rerun B, the rerun caused by clicking a rating
#    button. On Rerun A the local variable exists and the card shows. On
#    Rerun B the script starts again from the top, `submitted` is False, so
#    the local `last_feedback` is never created and there is nothing to show.
#
# 3. One dict means one key to check and one object to change. The rating
#    buttons only do `feedback["rating"] = ...` on the dict they already
#    have, and the comment, rating (and in the real app, answer, sources,
#    trace_id) are always saved and replaced together. With separate keys
#    you could end up with a rating from an old question attached to a new
#    answer.
# ---------------------------------------------------------------------------
