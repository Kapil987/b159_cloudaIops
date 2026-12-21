"""
Exercise 4 (capstone) -- End-to-end: real login -> claims -> JIT-provisioned
user -> principals -> ACL check, in one script.

app/auth.py's _provision_user() writes a shadow row to Postgres the first
time a given `auth0_sub` logs in:

    def _provision_user(user):
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (auth0_sub, email) VALUES (%s, %s) "
                    "ON CONFLICT (auth0_sub) DO UPDATE SET email = EXCLUDED.email",
                    (user["auth0_sub"], user["email"]),
                )
            conn.commit()

Why JIT ("just-in-time") provisioning at all: Auth0 is the source of
truth for WHO a user is and WHAT roles they have -- this project never
maintains its own signup form or password table. But `documents.uploaded_by`
still needs a foreign key to point at, so a minimal local row gets created
(or updated) automatically on first login, with no separate "register an
account" step a user ever sees.

This exercise fakes the database with a plain Python dict, but exercises
the real decision points: what to store, when to insert vs. update, and
why "insert-or-update" (not just "insert") is the right shape.

Run:
    uv sync   # first time only, shared env from the parent folder
    uv run python 04_jit_provisioning_capstone_sol.py
    (paste a fresh code from a NEW exercise-1 login URL -- codes expire fast)
"""
import os

from authlib.integrations.requests_client import OAuth2Session
import jwt
from dotenv import load_dotenv

load_dotenv()

AUTH0_DOMAIN = os.environ["AUTH0_DOMAIN"]
AUTH0_CLIENT_ID = os.environ["AUTH0_CLIENT_ID"]
AUTH0_CLIENT_SECRET = os.environ["AUTH0_CLIENT_SECRET"]
REDIRECT_URI = "http://localhost:8501"

TOKEN_URL = f"https://{AUTH0_DOMAIN}/oauth/token"
ROLES_CLAIM = "https://rag-learning-app/roles"

# Stand-in for the real `users` Postgres table -- keyed by auth0_sub,
# exactly like the real table's primary key / ON CONFLICT target.
FAKE_USERS_TABLE: dict = {}


def exchange_code_for_user(code: str) -> dict:
    """TODO: same as exercise 2 -- fetch_token, decode id_token, return
    {"auth0_sub": ..., "email": ..., "roles": [...]}."""
    session = OAuth2Session(AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET, redirect_uri=REDIRECT_URI)
    token = session.fetch_token(TOKEN_URL, code=code, grant_type="authorization_code")
    claims = jwt.decode(token["id_token"], options={"verify_signature": False})
    return {
        "auth0_sub": claims["sub"],
        "email": claims.get("email"),
        "roles": claims.get(ROLES_CLAIM, []),
    }


def provision_user(user: dict) -> str:
    """TODO: implement JIT provisioning against FAKE_USERS_TABLE.
      - If user["auth0_sub"] is NOT already a key in FAKE_USERS_TABLE:
        insert it with the user's email, and return "inserted".
      - If it IS already a key: update the stored email to the current
        one (mirrors ON CONFLICT DO UPDATE SET email = ...), and return
        "updated".
    This function must be safe to call every single login, not just the
    first one -- that's the whole point of ON CONFLICT DO UPDATE instead
    of a plain INSERT that would crash on a returning user.
    """
    sub = user["auth0_sub"]
    if sub not in FAKE_USERS_TABLE:
        FAKE_USERS_TABLE[sub] = {"email": user["email"]}
        return "inserted"
    FAKE_USERS_TABLE[sub]["email"] = user["email"]
    return "updated"


def roles_to_principals(roles: list) -> list:
    """TODO: same rule as exercise 3."""
    return ["public"] + [f"role:{r}" for r in roles]


def main():
    code = input("Paste a FRESH `code` from a new exercise-1 login URL: ").strip()

    user = exchange_code_for_user(code)
    print(f"\nDecoded user: {user}")

    outcome = provision_user(user)
    print(f"Provisioning outcome: {outcome}")
    print(f"FAKE_USERS_TABLE now contains: {FAKE_USERS_TABLE}")

    # Log in again with the SAME account (rerun this script, paste a new
    # code from a fresh login as the same person) and confirm the second
    # run prints "updated", not "inserted" -- and that FAKE_USERS_TABLE
    # still has exactly one row for that auth0_sub, not two.

    principals = roles_to_principals(user["roles"])
    print(f"principals = {principals}")


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------
# Reflection questions
#
# 1. Why is "insert if new, update if existing" (JIT provisioning) a
#    better fit here than a traditional signup form where the user picks
#    a username/password before ever touching the app? What would this
#    project have to build and maintain if it rolled its own signup
#    instead of delegating identity to Auth0 entirely?
#
# 2. The provisioned row stores `auth0_sub` and `email` -- notably NOT
#    `roles`. Roles are re-read from the id_token on every single login
#    instead of being cached in the local table. What would go stale, and
#    for how long, if roles WERE cached locally and an admin changed
#    someone's role in the Auth0 dashboard?
#
# 3. You just built a full login -> claims -> provisioning -> principals
#    pipeline yourself. Now imagine skipping Auth0 entirely and hand-
#    rolling password storage, hashing, reset-email flows, and a
#    "roles" admin UI for this project. Name two specific things Auth0
#    gave you for free in this exercise that you'd have had to build,
#    test, and keep secure yourself.
# ---------------------------------------------------------------------------
#
# Answers
#
# 1. The user already proved who they are at Auth0, so asking them to sign
#    up again in our app would be pointless. JIT creates the local row
#    quietly on first login. With our own signup we would need a signup
#    form, password hashing and storage, email verification, password reset,
#    and protection against brute-force attacks.
#
# 2. If roles were cached, a role change in Auth0 would not reach our app
#    until something refreshed the cache, possibly never. For example, a
#    person moved out of hr would keep seeing salary documents. Reading
#    roles from the token on every login makes changes live at the next
#    login.
#
# 3. Two examples: secure password storage and checking (we never saw a
#    password at all), and the roles admin UI plus putting roles into the
#    token (the dashboard and the Login Action). Also: the login page,
#    password reset emails and two-factor login.
#
# Note: FAKE_USERS_TABLE is an in-memory dict, so it starts empty on every
# run. Running the script twice will print "inserted" both times. To see
# "updated", call provision_user(user) twice within the same run.
# ---------------------------------------------------------------------------
