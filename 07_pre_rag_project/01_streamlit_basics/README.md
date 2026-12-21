# Streamlit Basics

## What it is

[Streamlit](https://docs.streamlit.io/) turns a plain Python script into a
web UI -- widgets like `st.text_input`, `st.file_uploader`, and
`st.button` render as real browser controls, and the *entire script
re-runs top to bottom* every time the user interacts with one of them.
That rerun model is the one thing you have to internalize before anything
else about Streamlit makes sense.

## Why this project uses it (vs. the alternatives)

**Why not just print to console / use a CLI?** `38_rag_selfhosted_stack`
has real end users who need to log in with their own identity, see only
documents their role is allowed to see, and click approve/reject on
uploads -- none of that is reasonable to ask someone to do over a
terminal. A UI is not optional here; the question is which one.

**Why not a full React/Next.js frontend?** That's the "grown-up" answer
for a product with a dedicated frontend team and a long roadmap. For a
project where the UI's entire job is "collect a question, show an answer,
show a file picker, show approve/reject buttons" -- Streamlit gets there
in a few hundred lines of pure Python, with no separate build step, no
API-client-generation layer, and no JavaScript. The real trade-off:
Streamlit's full-script-rerun model does not scale to complex,
highly-interactive UIs (fine-grained partial updates, drag-and-drop,
animation) the way a real frontend framework does -- `38_` accepts that
limit because its UI genuinely never needs those things. `streamlit_app.py`
and `pages/*.py` are explicitly kept as "thin HTTP clients" of `api.py` for
exactly this reason: all the real logic lives in a real backend, so
outgrowing Streamlit later would mean rewriting the UI layer only, not the
system.

**Why not skip a UI framework and hand-roll HTML/Flask?** You'd be
rebuilding widget state management, form handling, and file uploads from
scratch -- Streamlit gives you all three for free, at the cost of the
rerun-model quirks these exercises exist to teach you.

## Skills these exercises build

- Reading a browser redirect's `?code=...` via `st.query_params`, and
  clearing it immediately so a rerun doesn't re-process it
- Making state (login, a form submission, a chat turn) survive
  Streamlit's full-script rerun using `st.session_state`
- `st.form` / `st.form_submit_button` to batch multiple inputs into one
  submission instead of rerunning on every keystroke
- `st.file_uploader` + `st.multiselect` for a real upload-with-metadata flow
- `st.columns` for side-by-side action buttons (approve/reject,
  thumbs-up/down)
- `st.expander` / `st.container(border=True)` for collapsible or
  card-style content
- Calling `st.rerun()` deliberately after a state-changing action, and
  understanding what breaks if you don't

## Setup

```bash
uv sync   # shared environment, see ../README.md
```

No backend, no database, no AWS/Bedrock credentials needed -- everything
in this folder runs standalone with `st.session_state` acting as a fake
database.

## Exercises

Work through them in order -- each builds on the last. Each is a
standalone Streamlit app; run one at a time.

0. **`00_streamlit_essentials.py`** -- fully working, nothing to fill in.
   A guided tour of the rerun model, `st.session_state`, `st.query_params`,
   and `st.form`, so you see all four working correctly before writing any
   of them yourself in the exercises below.
1. **`01_login_flow_query_params.py`** -- a login-simulation flow using
   `st.query_params` to read a fake OAuth redirect's `?code=`, and
   `st.session_state["user"]` to persist login across every rerun.
2. **`02_feedback_form_session_state.py`** -- a form + rating buttons
   where the submitted feedback must survive the rerun that clicking a
   rating button itself causes.
3. **`03_upload_acl_and_approval_queue.py`** -- `st.file_uploader` +
   `st.multiselect` to tag a document's ACL, then an approve/reject queue
   using `st.container(border=True)` cards and `st.columns(2)`.
4. **`04_mini_acl_chat_capstone.py`** -- combines all three patterns into
   one mini chat app: log in as one of two fake users with different
   roles, turn their roles into "principals," and watch a fake knowledge
   base get filtered differently per role inside an `st.expander`.

Solutions are in `SOLUTIONS.md`.

## Where to go next

After exercise 4, open `38_rag_selfhosted_stack/streamlit_app.py`,
`pages/1_Upload_Document.py`, and `pages/2_Pending_Approvals.py` side by
side with what you just built. The login gate at the top of all three
real files should now read as "obviously the same six lines" you wrote in
exercise 1 -- annotate, line by line, which lines map to which exercise.
