# Auth0 Basics

## What it is

[Auth0](https://auth0.com/) is a hosted identity provider: it runs the
login page, stores (hashed) passwords, issues tokens after a successful
login, and lets you attach custom data (like app-specific "roles") to a
user via its dashboard or a small serverless "Action." Your app never
sees a password -- it only ever sees a `code` (from a browser redirect)
and, after exchanging that code, a signed token describing who logged in.

**This folder legitimately needs a real, free Auth0 tenant.** Every other
folder in this course avoids needing paid/real external accounts where
possible -- this one can't, because the entire point is practicing the
real OAuth2/OIDC redirect dance against a real identity provider. There
is no meaningful way to fake "sign up for Auth0, configure an
application, log in through Auth0's actual hosted login page" -- see the
setup steps below, they take about 10 minutes and cost nothing.

## Why this project uses it (vs. the alternatives)

**Why not roll your own login system?** Password storage, hashing,
reset-password email flows, brute-force lockouts, MFA, session/token
expiry, and social-login integrations are all security-critical code that
is extremely easy to get subtly wrong -- and "subtly wrong" here doesn't
mean a bug report, it means a leaked password database. Auth0's entire
business is getting these things right and keeping them patched; a
learning/capstone project rebuilding all of that from scratch would spend
most of its time on plumbing that has nothing to do with RAG.

**Why not skip auth entirely (make the app public)?**
`38_rag_selfhosted_stack` exists specifically to demonstrate
**ACL-filtered retrieval** -- some documents (salary bands, HR policy)
should only be visible to certain roles. Without knowing WHO is asking,
there is no way to decide WHAT they're allowed to see. Skipping auth
doesn't just remove a login screen, it removes the entire reason the
project's retrieval layer checks `acl` against `principals` at all.

**The trade-off this project explicitly accepts**: `app/auth.py` decodes
the `id_token` JWT *without verifying its signature*
(`jwt.decode(id_token, options={"verify_signature": False})`). That's
only safe because the token arrived through a direct, trusted HTTPS call
this same code made to Auth0's token endpoint moments earlier -- nothing
untrusted handed it the token. This is a deliberate "trusted client
boundary" design choice, not an oversight; exercise 2's reflection
questions dig into exactly why that's an acceptable trade-off here and
would NOT be in a different architecture (e.g. a public API accepting
someone else's token).

## Skills these exercises build

- Building an OAuth2 authorization-code login URL with Authlib's
  `OAuth2Session`
- Completing a real login against a real identity provider and reading a
  callback `code` out of a redirect
- Exchanging a `code` for tokens, and decoding an `id_token` JWT to read
  standard (`sub`, `email`) and custom namespaced claims
- Turning roles into "principals" and using them for ACL-style
  access-control logic
- Understanding JIT (just-in-time) user provisioning and why it fits an
  externally-managed-identity design

## Auth0 tenant setup (required, ~10 minutes, free tier)

1. Sign up at [auth0.com/signup](https://auth0.com/signup) (free tier,
   no credit card).
2. In the dashboard, go to **Applications -> Applications -> Create
   Application**. Name it anything (e.g. "rag-learning-app"), choose
   **Regular Web Application**, click Create.
3. Open the new application's **Settings** tab. Note down:
   - **Domain** (e.g. `dev-abc123.us.auth0.com`) -> `AUTH0_DOMAIN`
   - **Client ID** -> `AUTH0_CLIENT_ID`
   - **Client Secret** -> `AUTH0_CLIENT_SECRET`
4. Still in Settings, scroll to **Application URIs** and set
   **Allowed Callback URLs** to `http://localhost:8501` (exactly what
   these exercises use as `REDIRECT_URI`). Save changes.
5. Create a `.env` file in this folder (see `.env.example`) with those
   three values.
6. **Add a custom roles claim** (needed for exercises 2-4's roles to show
   up at all): go to **Actions -> Library -> Build Custom**, name it
   e.g. "add-roles-claim," trigger = **Login / Post Login**. Paste:

   ```js
   exports.onExecutePostLogin = async (event, api) => {
     const namespace = "https://rag-learning-app";
     const roles = event.authorization?.roles || [];
     api.idToken.setCustomClaim(`${namespace}/roles`, roles);
   };
   ```

   Save, then go to **Actions -> Flows -> Login**, drag your new Action
   into the flow (between the start and the end), and click **Apply**.
7. Assign yourself a role so exercises 2-4 have something to see: go to
   **User Management -> Roles -> Create Role** (e.g. "hr"), then
   **User Management -> Users -> (your test user) -> Roles -> Assign
   Roles**. You'll need to log in at least once first (exercise 1) to
   create that user in Auth0.

## Exercises

Work through them in order.

1. **`01_signup_and_login_url.py`** -- build a login URL with
   `OAuth2Session`, open it, log in for real, capture the redirect URL's
   `code`.
2. **`02_code_exchange_and_claims.py`** -- exchange that `code` for
   tokens, decode the `id_token`, inspect every claim including your
   custom roles claim.
3. **`03_roles_to_principals_and_acl_check.py`** -- pure logic, no
   network calls: turn a `roles` list into `principals` and filter a
   fake document set by ACL, matching `app/auth.py`'s exact rule.
4. **`04_jit_provisioning_capstone.py`** -- combine everything: real
   login, claims, JIT-provision a fake "database" row, derive principals.
   Run it twice as the same user to see insert-vs-update in action.
5. **`05_streamlit_login_capstone.py`** -- cross-folder capstone. Same
   login/exchange/principals logic as exercises 1-4, but running inside
   a REAL Streamlit app instead of a CLI script with a copy-pasted
   `code` -- the browser redirect lands directly on your running app via
   `st.query_params`, no manual copy-paste step left at all. This is
   `streamlit_app.py`'s actual login flow, for real, combining
   everything from this folder with `01_streamlit_basics`.

Solutions are in `SOLUTIONS.md`.

## Where to go next

After exercise 5, open `38_rag_selfhosted_stack/app/auth.py` and
`streamlit_app.py` side by side with what you built. `app/auth.py`'s
functions should now read as "exactly what I just wrote, plus a real
Postgres connection instead of a dict," and `streamlit_app.py`'s login
gate should read as "exactly exercise 5, plus it calls the real
`app.auth` functions instead of ones defined in the same file."
