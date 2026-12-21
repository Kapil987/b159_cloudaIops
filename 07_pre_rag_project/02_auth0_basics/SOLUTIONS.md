# Solutions -- Auth0 Basics

## 01_signup_and_login_url.py

```python
def build_login_url() -> str:
    session = OAuth2Session(
        AUTH0_CLIENT_ID,
        AUTH0_CLIENT_SECRET,
        redirect_uri=REDIRECT_URI,
        scope="openid profile email",
    )
    url, _ = session.create_authorization_url(AUTHORIZE_URL)
    return url
```

The browser lands on `http://localhost:8501/?code=...&state=...` and
shows a connection-refused error (nothing listens on that port here) --
but the URL bar itself still shows the full URL, including `code`, since
the browser navigated there before failing to connect. That's all you
need for exercise 2.

## 02_code_exchange_and_claims.py

```python
def exchange_code_for_claims(code: str) -> dict:
    session = OAuth2Session(
        AUTH0_CLIENT_ID,
        AUTH0_CLIENT_SECRET,
        redirect_uri=REDIRECT_URI,
    )
    token = session.fetch_token(TOKEN_URL, code=code, grant_type="authorization_code")
    id_token = token["id_token"]
    claims = jwt.decode(id_token, options={"verify_signature": False})
    return claims
```

```python
user = {
    "auth0_sub": claims["sub"],
    "email": claims.get("email"),
    "roles": claims.get(ROLES_CLAIM, []),
}
```

Decoding without verifying the signature means this code trusts the
token's contents blindly -- if the token had come from anywhere other
than a direct HTTPS call to Auth0's own token endpoint (e.g. handed to
you by an untrusted client), you'd have no way to know if `sub` or the
roles claim had been tampered with. It's acceptable here specifically
because this script itself just fetched the token straight from Auth0
over TLS -- nothing untrusted touched it in between.

## 03_roles_to_principals_and_acl_check.py

```python
def roles_to_principals(roles: list) -> list:
    return ["public"] + [f"role:{r}" for r in roles]


def filter_visible_documents(documents: list, principals: list) -> list:
    return [doc for doc in documents if set(doc.acl) & set(principals)]


def can_upload(roles: list) -> bool:
    return bool({"hr", "manager"} & set(roles))


def can_approve(roles: list) -> bool:
    return "manager" in roles
```

Expected output shape:

- `no_roles`: principals=`["public"]`, sees only d1, can't upload, can't approve.
- `employee`: principals=`["public", "role:employee"]`, sees d1+d2.
- `hr`: principals=`["public", "role:employee", "role:hr"]`, sees d1+d2+d3+d4, can upload, can't approve.
- `manager`: principals=`["public", "role:employee", "role:manager"]`, sees d1+d2+d4 (d2 through `role:employee`, d4 through `role:manager`; not d3, which is hr-only), can upload, can approve.

`hr` and `manager` split reflects `2_Pending_Approvals.py`'s real rule:
hr can submit uploads and see their own pending queue, but only a
manager can actually approve/reject -- a two-person-integrity pattern so
uploaders can't self-approve their own submissions.

## 04_jit_provisioning_capstone.py

```python
def exchange_code_for_user(code: str) -> dict:
    session = OAuth2Session(AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET, redirect_uri=REDIRECT_URI)
    token = session.fetch_token(TOKEN_URL, code=code, grant_type="authorization_code")
    claims = jwt.decode(token["id_token"], options={"verify_signature": False})
    return {
        "auth0_sub": claims["sub"],
        "email": claims.get("email"),
        "roles": claims.get(ROLES_CLAIM, []),
    }


def provision_user(user: dict) -> str:
    sub = user["auth0_sub"]
    if sub not in FAKE_USERS_TABLE:
        FAKE_USERS_TABLE[sub] = {"email": user["email"]}
        return "inserted"
    FAKE_USERS_TABLE[sub]["email"] = user["email"]
    return "updated"


def roles_to_principals(roles: list) -> list:
    return ["public"] + [f"role:{r}" for r in roles]
```

Running this twice as the same Auth0 account should print `"inserted"`
the first time and `"updated"` the second, with `FAKE_USERS_TABLE` still
holding exactly one entry keyed by that `auth0_sub` -- matching
`INSERT ... ON CONFLICT (auth0_sub) DO UPDATE SET email = ...` in the
real `app/auth.py`, which is safe to call unconditionally on every login
rather than needing a separate "is this a new user?" check beforehand.

If roles were cached locally instead of re-read from the token every
login, a role change made in the Auth0 dashboard wouldn't take effect
until whatever process refreshes that local cache runs -- potentially
never, if nothing does. Re-deriving `roles`/`principals` from the
id_token on every single login means a role change is live the very next
time that user logs in, with zero extra code.

## 05_streamlit_login_capstone.py

```python
def get_login_url() -> str:
    session = OAuth2Session(
        AUTH0_CLIENT_ID,
        AUTH0_CLIENT_SECRET,
        redirect_uri=REDIRECT_URI,
        scope="openid profile email",
    )
    url, _ = session.create_authorization_url(AUTHORIZE_URL)
    return url


def exchange_code_for_user(code: str) -> dict:
    session = OAuth2Session(AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET, redirect_uri=REDIRECT_URI)
    token = session.fetch_token(TOKEN_URL, code=code, grant_type="authorization_code")
    claims = jwt.decode(token["id_token"], options={"verify_signature": False})
    return {
        "auth0_sub": claims["sub"],
        "email": claims.get("email"),
        "roles": claims.get(ROLES_CLAIM, []),
    }
```

```python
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
```

```python
principals = ["public"] + [f"role:{r}" for r in user["roles"]]
```

The whole point of `st.query_params` here: Streamlit's server is already
listening on `localhost:8501` when Auth0 redirects the browser back --
unlike exercises 1-4, there's no dead tab to copy a URL out of by hand.
The `code` just shows up in `st.query_params` on the very next Streamlit
rerun, automatically, because the redirect IS a real HTTP request to your
running app.

`state` verification: since a real Auth0-issued `code` is single-use and
tied to your specific `client_id`, an attacker would need to intercept
your actual browser's redirect to exploit its absence here (a CSRF-style
attack where an attacker tricks your browser into completing THEIR login
flow) -- a real risk in production, low stakes in a solo local exercise
where you're both the only user and the only attacker.

"Log out" here only clears local state -- Auth0 itself still considers
you logged in (its own session cookie is untouched), so visiting the
login URL again would silently re-authenticate you with no password
prompt, until you also hit Auth0's `/v2/logout` endpoint (what
`get_logout_url()` does in the real project).

Load-bearing for the login flow itself: `st.session_state` (without it,
every rerun would see `"user" not in st.session_state` again and bounce
back to the login link) and the OAuth code exchange. `principals`/roles
only affect WHAT a logged-in user sees, not WHETHER they're logged in --
you could delete that logic entirely and the login flow would still
work, just with no ACL filtering.
