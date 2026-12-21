"""
Exercise 3 -- ACL-tagged upload + an approve/reject queue.

Mirrors two real pages at once, scaled down and merged into one file:
  - pages/1_Upload_Document.py: st.file_uploader + st.multiselect to tag
    who can access an uploaded document.
  - pages/2_Pending_Approvals.py: st.container(border=True) cards with a
    st.columns(2) pair of Approve/Reject buttons.

There's no FastAPI backend here -- everything lives in
st.session_state["pending_docs"], a plain in-memory list, standing in for
what would normally be a POST to /upload and a GET to /documents/pending.
The Streamlit-specific skills are identical either way.

Run:
    streamlit run 03_upload_acl_and_approval_queue.py

PREDICT FIRST: nothing in this file checks WHO is clicking Approve or
Reject -- there's no login at all yet, so anyone running the app can
decide any document's fate. Exercise 4 brings logins and roles back into
the picture (for READING documents, via the acl tags you're about to
build here) -- but it does NOT add role checks to an approve/reject flow
like this one. Keep that gap in mind for reflection question 1 below: if
you added a login gate here and simply hid the buttons for non-managers,
would that actually be enough? What's really missing?
"""
import streamlit as st

ACL_OPTIONS = ["public", "role:employee", "role:hr", "role:manager"]

st.title("Exercise 3: Upload + approval queue")

if "pending_docs" not in st.session_state:
    st.session_state["pending_docs"] = []

st.header("Upload a document")

# ---------------------------------------------------------------------------
# WHAT'S THE FLOW HERE? (read this before TODO 1)
#
# This mirrors two real pages, merged into one file:
#   - pages/1_Upload_Document.py: someone picks a file and tags WHO is
#     allowed to see it (its "ACL" -- Access Control List) before it's even
#     uploaded.
#   - pages/2_Pending_Approvals.py: a separate queue where each uploaded
#     doc sits until a manager clicks Approve or Reject.
#
# `acl` here is just a plain list of strings like ["public", "role:hr"] --
# no real permissions engine, just tags you'll later compare against a
# user's roles (that comparison is what Exercise 4 does). "public" means
# anyone can see it; "role:hr" means only users with the hr role can.
#
# There's no backend in this exercise -- `st.session_state["pending_docs"]`
# is a plain in-memory list standing in for a database table. Uploading
# appends a dict to it with status "pending"; approving/rejecting flips
# that dict's "status" field. Nothing is persisted -- refresh the browser
# tab and it's gone, exactly like any other session_state value.
#
# This is the same tool exercise 2 used to survive the rerun that clicking
# "Submit feedback" caused -- there it held ONE dict (the last feedback);
# here it holds a growing LIST of dicts (every uploaded doc). Same reason
# either way: a plain local variable would be recreated empty on every
# rerun, so anything that needs to persist across clicks has to live in
# session_state instead.
#
# Why does the Approve/Reject queue need st.rerun() after every click?
# Streamlit only redraws the screen when a script rerun happens. Mutating
# doc["status"] in the dict is instant and correct in memory, but the
# ALREADY-RENDERED card on screen doesn't know that -- it was drawn by a
# previous rerun and won't repaint itself until the NEXT rerun starts.
# Calling st.rerun() forces that next rerun immediately instead of waiting
# for you to click something else.
# ---------------------------------------------------------------------------

# TODO 1: Build the upload form fields (no st.form needed here -- the real
# upload page doesn't use one either, since file_uploader already only
# fires on a real file pick, not on every keystroke).
#   - uploaded_file = st.file_uploader("Choose a file", type=["txt", "md"])
#   - acl = st.multiselect("Who can access this document?", ACL_OPTIONS,
#                           default=["public"])
uploaded_file = st.file_uploader("Choose a file", type=["txt", "md"])
acl = st.multiselect(
    "Who can access this document?", ACL_OPTIONS, default=["public"]
)

# TODO 2: st.button("Upload"), disabled when uploaded_file is None or acl
# is empty (mirror the real page's `disabled=uploaded_file is None or not acl`).
# On click, append a dict to st.session_state["pending_docs"]:
#   {"filename": uploaded_file.name, "acl": acl, "status": "pending"}
if st.button("Upload", disabled=uploaded_file is None or not acl):
    st.session_state["pending_docs"].append(
        {"filename": uploaded_file.name, "acl": acl, "status": "pending"}
    )
    st.rerun()

st.divider()
st.header("Pending approvals")

if not st.session_state["pending_docs"]:
    st.info("Nothing pending approval.")

# TODO 3: Loop over st.session_state["pending_docs"]. For each doc still
# "pending", render a st.container(border=True) card showing the filename
# and its acl list, with a col_approve, col_reject = st.columns(2) pair of
# buttons. Approve sets doc["status"] = "approved"; reject sets
# doc["status"] = "rejected". Both must call st.rerun() afterward so the
# card disappears from "pending" immediately.
#
# Watch out: iterate with enumerate() and use a unique `key=` per button
# (e.g. key=f"approve-{i}") -- Streamlit needs unique widget keys when you
# render the same button label in a loop, exactly like doc['doc_id'] does
# in the real pending-approvals page.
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

st.divider()
st.header("Decided documents")
for doc in st.session_state["pending_docs"]:
    if doc["status"] == "pending":
        continue
    st.write(f"{doc['filename']} -- **{doc['status']}** (acl={doc['acl']})")


# ---------------------------------------------------------------------------
# Reflection questions
#
# 1. The real pending-approvals page hides the Approve/Reject buttons
#    entirely for non-manager roles (`if not is_manager: continue`), but
#    still shows the card itself to hr users. What's the security
#    difference between "hide the buttons in the UI" and "the backend
#    also refuses the approve/reject request for non-managers"? Which one
#    actually protects anything if someone skips the UI and calls the API
#    directly? Exercise 4's ACL check (reflection question 3 there) makes
#    the same "UI-only isn't enough" point for READING documents -- the
#    same argument applies here to APPROVING them, even though exercise 4
#    doesn't build that part.
#
# 2. Why does the multiselect default to ["public"] instead of an empty
#    list? What would an hr user most likely forget to do if the default
#    were empty, and who would be affected by that mistake?
#
# 3. If you skipped st.rerun() after approve/reject, the doc's status
#    dict WOULD still update correctly in st.session_state -- try it. So
#    what exactly goes stale on screen, and why does clicking a totally
#    unrelated button elsewhere on the page make the stale card correct
#    itself?
# ---------------------------------------------------------------------------
#
# Answers
#
# 1. Hiding the buttons only stops an honest user who clicks through the
#    UI. Anyone can skip the UI and send the approve request straight to
#    the backend (curl, Postman, a script). Only a backend check protects
#    anything: the real project's api.py re-checks the caller's role on
#    /documents/{id}/approve, not just streamlit_app.py hiding the button.
#    Hidden is not protected.
#
# 2. With ["public"] as the default, every upload is visible to everyone
#    unless the uploader deliberately narrows it. If the default were
#    empty, an hr user in a hurry would forget to pick anything, the
#    Upload button would stay disabled, and they'd be stuck, or they'd tick
#    the first option without thinking. A sensible default means the
#    common case needs no extra click. (The trade-off: for sensitive files
#    the uploader must remember to remove "public".)
#
# 3. The card on screen goes stale: the dict already says "approved", but
#    the page was drawn by the previous rerun, so the card still sits under
#    "Pending approvals" with its buttons. Clicking any other button starts
#    a new rerun, the loop reads the updated status, skips the doc, and the
#    card moves to "Decided documents". st.rerun() just forces that rerun
#    straight away.
# ---------------------------------------------------------------------------
