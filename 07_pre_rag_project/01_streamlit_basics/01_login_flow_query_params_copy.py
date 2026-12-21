"""
Exercise 1 -- Login-simulation flow with st.query_params + st.session_state.

The real project (38_rag_selfhosted_stack/streamlit_app.py and every page
under pages/) starts with the exact same six lines, three separate times:

    query_params = st.query_params
    if "user" not in st.session_state:
        if "code" in query_params:
            st.session_state["user"] = exchange_code_for_user(query_params["code"])
            st.query_params.clear()
            st.rerun()
        else:
            st.link_button("Log in with Auth0", get_login_url())
            st.stop()

There's no real Auth0 tenant needed to practice the MECHANICS of this --
that's what folder 02_auth0_basics is for. Here we fake the "redirect back
with a ?code=..." part by pointing a link_button at our OWN app's URL with
a `code` query param glued on. Clicking it is functionally identical, from
Streamlit's point of view, to a browser bouncing back from a real OAuth
provider.

Run:
    streamlit run 01_login_flow_query_params.py

PREDICT FIRST: after you click "Simulate login redirect" below, the app
reruns with `?code=...` in the URL. What happens if you then click the
"Log out" button and look at the URL bar? Will `?code=...` still be there?
Will clicking "Simulate login redirect" again work if it is?
"""
import streamlit as st

st.title("Exercise 1: Login-simulation flow")

query_params = st.query_params
print('query_params',query_params)

# ---------------------------------------------------------------------------
# WHAT IS `query_params`? (a dict-like object, not a plain dict)
#
# st.query_params is Streamlit's QueryParams object -- it behaves like a
# dict for everything you need here, even though it isn't literally one:
#
#   "code" in query_params      -> True/False, same as a dict
#   query_params["code"]        -> the value, ALWAYS a plain str
#   query_params.get("code")    -> same idea, but None instead of KeyError
#                                   if the key is missing
#   dict(query_params)          -> converts it to a real dict, handy for
#                                   st.write(dict(query_params)) if you want
#                                   to print/inspect everything in it
#   query_params.clear()        -> empties it (and removes ?... from the
#                                   URL bar)
#
# Where does it come from? Whatever is in the browser's URL bar after the
# "?" -- e.g. loading ".../?code=demo-123&foo=bar" makes
# query_params == {"code": "demo-123", "foo": "bar"} (conceptually; the
# real type is QueryParams, not dict). It's a snapshot taken once when this
# line runs, for THIS rerun -- it won't change again until the next rerun.
#
# Try it yourself: uncomment the next line, run the app, click the
# "Simulate login redirect" button below once it exists, and look at what
# gets printed.
#
#     st.write("query_params contents:", dict(query_params))
# ---------------------------------------------------------------------------


def fake_exchange_code_for_user(code: str) -> dict:
    """Stand-in for app/auth.py's exchange_code_for_user(). A real Auth0
    exchange trades `code` for tokens over HTTPS and decodes the id_token's
    claims. We don't have a real provider here, so just derive a fake user
    deterministically from the code string."""

    return {"email": f"{code}@example.com", "roles": ["employee"]}
    
    # raise NotImplementedError


# ---------------------------------------------------------------------------
# WHAT IS `code`, AND WHAT'S THE FLOW? (read this before TODO 1)
#
# In a real OAuth/Auth0 login, `code` is NOT the user's identity or a
# password -- it's a short-lived, SINGLE-USE authorization code. The full
# round trip looks like this:
#
#   1. Your app shows a "Log in" link/button pointing at Auth0's own login
#      page (a completely different domain than your app).
#   2. The user enters their credentials there, on Auth0's site -- your app
#      never sees the password.
#   3. Auth0 redirects the browser BACK to your app's URL, but glues a
#      query param onto it: https://yourapp.com/?code=abc123xyz
#   4. Your app reads that `code` out of the URL (that's what
#      `st.query_params` is for -- Streamlit has no other way to receive
#      data from an external redirect).
#   5. Your app's backend "exchanges" that code for the real user info
#      (email, roles) by calling Auth0's token endpoint with it. This
#      exchange only works ONCE -- Auth0 invalidates the code immediately
#      after.
#
# There's no real Auth0 tenant here, so this file fakes steps 1-3 with a
# button that redirects to *this app's own URL* with a made-up
# `?code=demo-123` attached (see the "Simulate login redirect" button
# below), and fakes step 5 with `fake_exchange_code_for_user` above instead
# of a real HTTPS call to Auth0.
#
# Because a real code is single-use, step 5 must happen at most once per
# code -- which is exactly why the gate below clears the query param
# (`st.query_params.clear()`) right after exchanging it, before storing the
# user or doing anything else. Skip that, and a real Auth0 code would fail
# on any later rerun that still sees the same `?code=...` sitting in the URL.
# ---------------------------------------------------------------------------

# TODO 1: Implement the login gate.
#
# If "user" is NOT in st.session_state:
#   - if "code" is in query_params: exchange it with
#     fake_exchange_code_for_user(), store the result in
#     st.session_state["user"], clear the query params (st.query_params.clear()),
#     and call st.rerun().
#   - otherwise: show st.write("Not logged in.") and a
#     st.link_button("Simulate login redirect", "?code=demo-123"), then
#     st.stop() so nothing below this point runs while logged out.
if "user" not in st.session_state:
    if "code" in query_params:
        st.session_state["user"] = fake_exchange_code_for_user("code")
        st.query_params.clear()
        st.rerun()
    else:
        st.write("Not logged in.")
        st.link_button("Simulate login redirect", "?code=demo-123")
        st.stop() 
    # raise NotImplementedError("Implement the login gate described above.")

user = st.session_state["user"]

with st.sidebar:
    st.write(f"Logged in as **{user['email']}**")
    st.write(f"Roles: {user['roles']}")
    # TODO 2: Add a "Log out" button. On click it must:
    #   - delete st.session_state["user"]
    #   - clear query params (in case a stale ?code= is still in the URL)
    #   - call st.rerun()
    if st.button("Log out"):
        del st.session_state["user"]
        st.query_params.clear()
        st.rerun()
        # raise NotImplementedError("Implement logout described above.")

st.success(f"Welcome, {user['email']}! You are logged in.")
st.caption(
    "Try refreshing the browser tab (not clicking anything in the app) -- "
    "does the login survive a real page reload, or only reruns triggered "
    "from inside Streamlit? Compare that to what happens if you close and "
    "reopen the tab entirely."
)


# ---------------------------------------------------------------------------
# Reflection questions
#
# 1. The real app calls st.query_params.clear() immediately after reading
#    `code`, before storing the user. Try commenting that line out (once
#    you've implemented it) -- click "Simulate login redirect", then click
#    any other button in the sidebar. What goes wrong on the SECOND rerun,
#    and why does clearing the query param up front prevent it?
#
# 2. `st.session_state["user"]` is what makes login "stick" across every
#    button click after the initial exchange. Streamlit reruns your ENTIRE
#    script top to bottom on every interaction -- what would `user` be on
#    the second rerun if you stored it in a plain local variable instead of
#    session_state? Try it and see the login "forget itself" immediately.
#
# 3. Why does the login link point at "?code=demo-123" instead of just
#    setting st.session_state["user"] directly with a button? (Hint: think
#    about what a REAL redirect from an external OAuth provider looks like
#    from the browser's point of view -- it's not a Streamlit button click
#    at all, it's a full page navigation with a new URL.)
# ---------------------------------------------------------------------------
