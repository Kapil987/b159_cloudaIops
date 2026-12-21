"""
Exercise 5 (cross-folder capstone) -- REAL Auth0 login inside a REAL
Streamlit app, end to end. This is the one exercise in this course that
combines 01_streamlit_basics and 02_auth0_basics into a single running
app, instead of faking one side of the login flow.

Exercises 1-4 in this folder are plain CLI scripts using input() to paste
a `code` by hand -- fine for learning the OAuth mechanics in isolation,
but streamlit_app.py never does that. It reads `code` automatically from
the browser's own redirect via st.query_params, exactly like
01_streamlit_basics/01_login_flow_query_params.py practiced -- but THAT
exercise faked the "exchange" step with a hardcoded dict, since it came
before you'd built real Auth0 code exchange in this folder's exercise 2.

This file has no fake step left: real Auth0 tenant, real browser
redirect, real code exchange, real roles claim, running as an actual
Streamlit server on the exact port (8501) your Auth0 app's Allowed
Callback URLs must already list from exercise 1.

streamlit_app.py's real shape (login gate + role display), for
reference:

    query_params = st.query_params
    if "user" not in st.session_state:
        if "code" in query_params:
            code = query_params["code"]
            st.session_state["user"] = exchange_code_for_user(code)
            st.query_params.clear()
            st.rerun()
        else:
            st.link_button("Log in with Auth0", get_login_url())
            st.stop()
    user = st.session_state["user"]
    st.write(f"Logged in as {user['email']}")
    st.write(f"Roles: {user['roles']}")

Run:
    uv sync   # first time only, shared env from the parent folder
    uv run streamlit run 05_streamlit_login_capstone_sol.py

Your Auth0 app's Allowed Callback URLs must include
"http://localhost:8501" (same value exercises 1-4 already used as
REDIRECT_URI) -- if you only ever tested with the CLI scripts, that URL
should already be there from exercise 1's setup.

PREDICT FIRST: exercises 1-4 needed you to manually copy a `code` out of
a dead browser tab's address bar. What does Streamlit's `st.query_params`
give you that makes that manual copy-paste step disappear entirely?
"""
import os

import jwt
import streamlit as st
from authlib.integrations.requests_client import OAuth2Session
from dotenv import load_dotenv

load_dotenv()

AUTH0_DOMAIN = os.environ["AUTH0_DOMAIN"]
AUTH0_CLIENT_ID = os.environ["AUTH0_CLIENT_ID"]
AUTH0_CLIENT_SECRET = os.environ["AUTH0_CLIENT_SECRET"]
REDIRECT_URI = "http://localhost:8501"

AUTHORIZE_URL = f"https://{AUTH0_DOMAIN}/authorize"
TOKEN_URL = f"https://{AUTH0_DOMAIN}/oauth/token"
ROLES_CLAIM = "https://rag-learning-app/roles"


def get_login_url() -> str:
    # TODO: same as exercise 1's build_login_url() -- construct an
    # OAuth2Session(AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET,
    # redirect_uri=REDIRECT_URI, scope="openid profile email"), call
    # session.create_authorization_url(AUTHORIZE_URL), return the url.
    session = OAuth2Session(
        AUTH0_CLIENT_ID,
        AUTH0_CLIENT_SECRET,
        redirect_uri=REDIRECT_URI,
        scope="openid profile email",
    )
    url, _state = session.create_authorization_url(AUTHORIZE_URL)
    return url


def exchange_code_for_user(code: str) -> dict:
    # TODO: same as exercise 2's exchange_code_for_user() -- build a
    # fresh OAuth2Session, call session.fetch_token(TOKEN_URL, code=code,
    # grant_type="authorization_code"), decode token["id_token"]
    # (jwt.decode(..., options={"verify_signature": False}) -- fine here,
    # same trusted-client-boundary reasoning as exercise 2), and return
    # {"auth0_sub": claims["sub"], "email": claims["email"],
    #  "roles": claims.get(ROLES_CLAIM, [])}.
    session = OAuth2Session(AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET, redirect_uri=REDIRECT_URI)
    token = session.fetch_token(TOKEN_URL, code=code, grant_type="authorization_code")
    claims = jwt.decode(token["id_token"], options={"verify_signature": False})
    return {
        "auth0_sub": claims["sub"],
        "email": claims.get("email"),
        "roles": claims.get(ROLES_CLAIM, []),
    }


st.title("Exercise 5: real Auth0 login, in Streamlit")

query_params = st.query_params

# TODO 1: the login gate. If "user" not in st.session_state:
#   - if "code" in query_params: exchange it (store result in
#     st.session_state["user"]), then st.query_params.clear() and
#     st.rerun() -- same pattern as 01_streamlit_basics exercise 1, just
#     with a REAL exchange_code_for_user() now instead of a fake dict
#     lookup.
#   - else: st.link_button("Log in with Auth0", get_login_url()) and
#     st.stop().
if "user" not in st.session_state:
    if "code" in query_params:
        code = query_params["code"]
        st.session_state["user"] = exchange_code_for_user(code)
        st.query_params.clear()
        st.rerun()
    else:
        st.link_button("Log in with Auth0", get_login_url())
        st.stop()

user = st.session_state["user"]

with st.sidebar:
    st.write(f"Logged in as **{user['email']}**")
    st.write(f"auth0_sub: `{user['auth0_sub']}`")
    st.write(f"Roles: {user['roles'] or '(none assigned)'}")
    if st.button("Log out"):
        del st.session_state["user"]
        st.rerun()

st.success("You're in. This is a REAL Auth0 session, not a hardcoded FAKE_USERS dict.")

# TODO 2: build `principals` the same way as 02_auth0_basics exercise 3
# and 01_streamlit_basics exercise 4: ["public"] + [f"role:{r}" for r in
# user["roles"]]. Since your Auth0 tenant probably has no roles assigned
# to your test account yet, principals should print as just ["public"] --
# that's expected, not a bug. Go add a "hr" or "employee" role to your
# account in the Auth0 dashboard (Login Action from exercise 2/README)
# and log out/in again to see it change here.
principals = ["public"] + [f"role:{r}" for r in user["roles"]]
st.caption(f"Your principals: {principals}")


# ---------------------------------------------------------------------------
# Reflection questions
#
# 1. This app calls exchange_code_for_user() the moment "code" shows up
#    in query_params -- with no check that this browser tab is the one
#    that originally requested THIS specific login (the `state` value
#    exercise 1 told you to ignore). In a real multi-user deployment,
#    what's the actual risk of skipping that check here, given the
#    request still has to have come from Auth0 with a real, one-time-use
#    code?
#
# 2. You clicked "Log out," which deletes st.session_state["user"] and
#    reruns -- but never calls Auth0's own /v2/logout endpoint (what
#    streamlit_app.py's real get_logout_url() does). What's still true
#    about your Auth0 session in the browser after this app's "log out"
#    that would surprise a user who assumes they're fully signed out?
#
# 3. You just wired together everything from both folders: browser
#    redirect handling (Streamlit) + OAuth code exchange (Auth0) +
#    session_state persistence (Streamlit) + roles-to-principals
#    (Auth0/ACL). Which ONE of those four pieces, if you removed it,
#    would break the login flow itself (not just the ACL filtering) --
#    i.e. which is load-bearing for "stay logged in across reruns" and
#    which is only about "see the right documents"?
# ---------------------------------------------------------------------------
#
# Answers
#
# 1. Login CSRF. An attacker can send you a link to our app containing a
#    code from THEIR own login. Our app exchanges it and you are now inside
#    the attacker's account without noticing. Anything you upload or type
#    goes into their account. Checking state would reject that code, because
#    our app never started that login.
#
# 2. Auth0's own session cookie is still in the browser. Clicking "Log in
#    with Auth0" again logs you straight back in without asking for a
#    password. On a shared computer, the next person would get your account.
#    A full logout also sends the browser to Auth0's /v2/logout.
#
# 3. st.session_state and the code exchange are needed for the login itself.
#    Without session_state, every rerun would forget the user and show the
#    login button again. Principals and roles only decide WHAT you see, not
#    WHETHER you are logged in.
# ---------------------------------------------------------------------------
