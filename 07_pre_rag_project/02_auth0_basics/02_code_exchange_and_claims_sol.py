"""
Exercise 2 -- Exchange the callback `code` for tokens, decode the id_token.

app/auth.py's exchange_code_for_user() does exactly this in production:

    def exchange_code_for_user(code, redirect_uri=None):
        session = OAuth2Session(
            settings.AUTH0_CLIENT_ID,
            settings.AUTH0_CLIENT_SECRET,
            redirect_uri=redirect_uri or settings.AUTH0_CALLBACK_URL,
        )
        token = session.fetch_token(_TOKEN_URL, code=code, grant_type="authorization_code")
        id_token = token["id_token"]
        claims = jwt.decode(id_token, options={"verify_signature": False})
        user = {
            "auth0_sub": claims["sub"],
            "email": claims.get("email"),
            "roles": claims.get("https://rag-learning-app/roles", []),
        }
        return user

Two things to notice before you start:

1. `code` from exercise 1 is SINGLE-USE and expires quickly (a couple of
   minutes). If this exercise fails with an "invalid_grant" error, go
   back to exercise 1, get a fresh URL, log in again, and paste the NEW
   code immediately.

2. The custom roles claim (`https://rag-learning-app/roles`) will NOT
   show up in your id_token unless you added an Auth0 Action that injects
   it -- see README.md's "Add a custom roles claim" section. If you
   haven't done that yet, this exercise still works; `claims.get(...)`
   just returns an empty list, which is worth seeing once before you add
   the Action.

Run:
    uv sync   # first time only, shared env from the parent folder
    uv run python 02_code_exchange_and_claims_sol.py
    (paste the code from exercise 1's printed URL when prompted)

PREDICT FIRST: `jwt.decode(id_token, options={"verify_signature": False})`
skips signature verification entirely. If someone tampered with the
id_token's payload before you decoded it (e.g. changed `sub` to someone
else's id), would this line of code catch that?
"""
import os

from authlib.integrations.requests_client import OAuth2Session
import jwt
from dotenv import load_dotenv

load_dotenv()

AUTH0_DOMAIN = os.environ["AUTH0_DOMAIN"]
AUTH0_CLIENT_ID = os.environ["AUTH0_CLIENT_ID"]
AUTH0_CLIENT_SECRET = os.environ["AUTH0_CLIENT_SECRET"]
REDIRECT_URI = "http://localhost:8501"  # must match exercise 1 exactly

TOKEN_URL = f"https://{AUTH0_DOMAIN}/oauth/token"
ROLES_CLAIM = "https://rag-learning-app/roles"


def exchange_code_for_claims(code: str) -> dict:
    # TODO: build an OAuth2Session(AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET,
    # redirect_uri=REDIRECT_URI), call session.fetch_token(TOKEN_URL,
    # code=code, grant_type="authorization_code") to get a token dict,
    # pull out token["id_token"], decode it with
    # jwt.decode(id_token, options={"verify_signature": False}), and
    # return the resulting claims dict.
    session = OAuth2Session(AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET, redirect_uri=REDIRECT_URI)
    token = session.fetch_token(TOKEN_URL, code=code, grant_type="authorization_code")
    id_token = token["id_token"]
    claims = jwt.decode(id_token, options={"verify_signature": False})
    return claims


def main():
    code = input("Paste the `code` value from exercise 1's redirect URL: ").strip()

    claims = exchange_code_for_claims(code)

    print("\nFull decoded id_token claims:")
    for key, value in claims.items():
        print(f"  {key}: {value}")

    # TODO: pull out the three fields app/auth.py actually keeps --
    # sub, email, and the roles custom claim (ROLES_CLAIM, default []) --
    # into a `user` dict, and print it.
    user = {
        "auth0_sub": claims["sub"],
        "email": claims.get("email"),
        "roles": claims.get(ROLES_CLAIM, []),
    }
    print(f"\nExtracted user dict: {user}")


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------
# Reflection questions
#
# 1. What's the disadvantage of decoding the JWT without verifying its
#    signature here? Why might this project accept that tradeoff anyway
#    (hint: the id_token just arrived over a direct HTTPS call this same
#    script made to Auth0's own token endpoint -- who else touched it in
#    between)?
#
# 2. The roles claim lives at a namespaced URL
#    (`https://rag-learning-app/roles`) instead of a plain key like
#    `"roles"`. This URL is never actually fetched by anything -- it's
#    just a string. Why do OIDC/JWT conventions require custom claims to
#    look like a URL instead of a plain word?
#
# 3. If a user has zero roles assigned in Auth0, `claims.get(ROLES_CLAIM, [])`
#    returns an empty list rather than raising an error. Trace forward:
#    what would that user's `principals` look like (see folder
#    01_streamlit_basics, exercise 4), and what would they be able to see
#    in a real RAG app as a result? Is "logged in but zero roles" the
#    same as "not logged in" from an ACL point of view?
# ---------------------------------------------------------------------------
#
# Answers
#
# 1. Without the signature check, nothing proves the token is genuine. A
#    changed sub or roles claim would be accepted. That's acceptable here
#    because this script fetched the token itself, straight from Auth0 over
#    HTTPS, using our client secret. Nobody else touched it. It is never OK
#    for a token that arrives from a browser or another caller. Note: with
#    verify_signature off, PyJWT also skips the exp and aud checks.
#
# 2. Plain names like "roles" could clash with standard claims or with
#    claims from another system. A URL you control (your own namespace) is
#    unique, so nobody else's "roles" can collide with yours. Auth0 also
#    requires custom claims to be namespaced like this.
#
# 3. Their principals are just ["public"], so they see only public
#    documents. That is NOT the same as "not logged in": they still passed
#    the login gate and have a known identity (sub), which matters for
#    things like audit logs and "uploaded_by". They just get no extra access.
# ---------------------------------------------------------------------------
