"""
Exercise 1 -- Sign up for a real Auth0 tenant and build a login URL.

You need an actual (free) Auth0 account for this whole folder -- there is
no way to fake this one, unlike the Streamlit folder. See README.md's
"Auth0 tenant setup" section before running this file: you need a tenant,
a "Regular Web Application," a client ID/secret, and a callback URL added
to that application's Allowed Callback URLs.

app/auth.py's get_login_url() does this in production:

    def get_login_url(redirect_uri=None):
        session = OAuth2Session(
            settings.AUTH0_CLIENT_ID,
            settings.AUTH0_CLIENT_SECRET,
            redirect_uri=redirect_uri or settings.AUTH0_CALLBACK_URL,
            scope="openid profile email",
        )
        url, _ = session.create_authorization_url(_AUTHORIZE_URL)
        return url

This exercise builds the same thing against YOUR tenant, then actually
opens the URL in a browser and completes a real login.

Run:
    uv sync   # first time only, shared env from the parent folder
    uv run python 01_signup_and_login_url.py

PREDICT FIRST: after you open the printed URL and log in, your browser
gets redirected to a URL that doesn't exist yet (nothing is listening on
that port). What do you expect to see in the browser's address bar --
and is the information you need still there, or does the page fail before
you can read it?
"""
import os

from authlib.integrations.requests_client import OAuth2Session
from dotenv import load_dotenv

load_dotenv()

AUTH0_DOMAIN = os.environ["AUTH0_DOMAIN"]  # e.g. "dev-abc123.us.auth0.com" -- NOT a URL, no https://
AUTH0_CLIENT_ID = os.environ["AUTH0_CLIENT_ID"]
AUTH0_CLIENT_SECRET = os.environ["AUTH0_CLIENT_SECRET"]
# Must be EXACTLY one of the URLs listed in your Auth0 app's "Allowed
# Callback URLs" -- Auth0 rejects the request otherwise. Doesn't need to
# be a real running server for THIS exercise (see exercise 2 for that).
REDIRECT_URI = "http://localhost:8501"

AUTHORIZE_URL = f"https://{AUTH0_DOMAIN}/authorize"


def build_login_url() -> str:
    # TODO: construct an OAuth2Session(AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET,
    # redirect_uri=REDIRECT_URI, scope="openid profile email"), then call
    # session.create_authorization_url(AUTHORIZE_URL) -- it returns a
    # (url, state) tuple. Return just the url.
    raise NotImplementedError


def main():
    url = build_login_url()
    print("Open this URL in a browser and log in (or sign up) with any account:\n")
    print(url)
    print(
        "\nAfter logging in, your browser will be redirected to a "
        f"{REDIRECT_URI}/?code=...&state=... URL. Nothing is running on "
        "that port yet, so the page itself will show a connection error --"
        " that's expected. Copy the FULL URL from your browser's address "
        "bar (including the ?code=... part) and paste it into exercise 2."
    )


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------
# Reflection questions
#
# 1. `scope="openid profile email"` was passed explicitly. What do you
#    think each of those three scopes actually controls about what ends
#    up in your id_token later (exercise 2)? Guess now, verify in
#    exercise 2 once you can print the real claims.
#
# 2. `create_authorization_url()` also returns a `state` value you
#    discarded here. Real production code is supposed to store `state`
#    and verify it matches on the callback. What specific attack does
#    checking `state` protect against, and why does skipping it in this
#    toy exercise (but never in a real deployment) make sense?
#
# 3. redirect_uri had to exactly match an entry in your Auth0 app's
#    Allowed Callback URLs, or Auth0 would have refused the request
#    outright. Why does Auth0 enforce an ALLOWLIST here instead of just
#    trusting whatever redirect_uri the client sends?
# ---------------------------------------------------------------------------
