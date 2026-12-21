# 01: Login flow with query_params + session_state

Diagrams for `01_login_flow_query_params.py`.

## Problem we are solving

After a user logs in on Auth0's site, the browser comes back to your app with `?code=...` in the URL. Streamlit has no other way to receive this. If the app does not read it, store the user, and clear the URL, the user is either never logged in or the single-use code is reused on the next rerun and fails.
In this exercise you build the login gate: read `code` from `st.query_params`, turn it into a user, keep it in `st.session_state`, clear the URL, and add a log out button. The redirect is faked with a link to your own app.
Done when: clicking "Simulate login redirect" shows you as logged in, `?code=` disappears from the URL, and Log out brings back the login button.

## The real OAuth flow (what this exercise fakes)

This exercise simulates everything from "app receives `?code=...`" onward. Here's the full real picture, including the parts before that -- the actual redirect to Auth0, the login page, and the server-to-server code exchange.

```mermaid
sequenceDiagram
    participant Browser
    participant App as Your app (backend)
    participant Auth0

    Browser->>App: visit the app, not logged in
    App-->>Browser: redirect to Auth0's login page (includes your client_id + redirect_uri)
    Browser->>Auth0: GET https://YOUR_TENANT.auth0.com/authorize?...

    Auth0-->>Browser: show Auth0's own login page
    Browser->>Auth0: enter username + password (on auth0.com -- your app never sees this)
    Auth0->>Auth0: verify credentials (or federate to enterprise AD/SAML)
    Auth0-->>Browser: redirect back to redirect_uri?code=abc123xyz

    Browser->>App: GET yourapp.com/callback?code=abc123xyz
    Note over App: code is single-use, short-lived,<br/>scoped to this user + this client_id

    App->>Auth0: POST /oauth/token<br/>(code, client_id, client_secret, redirect_uri)
    Auth0->>Auth0: validate code: expired? already used?<br/>issued to this client_id? secret matches?
    Auth0-->>App: id_token + access_token (signed JWT, this user's claims)

    App->>App: (optionally) verify id_token signature via Auth0's JWKS
    App-->>Browser: set session / render "Welcome, user"
```

The `?code=demo-123` link this exercise's "Simulate login redirect" button points at is standing in for everything up through "redirect back to `redirect_uri?code=abc123xyz`" above. `fake_exchange_code_for_user()` stands in for the `POST /oauth/token` call and everything Auth0 does to validate the code.

## The happy path

```mermaid
sequenceDiagram
    participant Browser
    participant App as Streamlit script
    participant QP as st.query_params
    participant State as st.session_state

    Note over Browser,App: Not logged in
    App-->>Browser: show "Simulate login redirect" link (?code=demo-123)
    Browser->>App: click link, URL becomes ?code=demo-123
    App->>QP: read code = "demo-123"
    App->>App: fake_exchange_code_for_user(code)
    App->>State: user = {email, roles}
    App->>QP: clear()
    App->>App: st.rerun()

    Note over App,State: Next rerun, "user" already in session_state
    App->>State: read user
    App-->>Browser: "Welcome, ..." (no exchange happens again)

    Browser->>App: click "Log out"
    App->>State: delete user
    App->>QP: clear()
    App->>App: st.rerun()
```

## The bug this prevents: forgetting to clear query_params

```mermaid
flowchart LR
    A["?code=demo-123 in URL"] --> B[Rerun 1: exchange succeeds, user stored]
    B --> C{query_params cleared?}
    C -- No --> D[Any later rerun, e.g. an unrelated click]
    D --> E["code still in the URL"]
    E --> F[Exchange runs again -- harmless here, fails against a real Auth0 code]
    C -- Yes --> G[Later rerun: code is gone]
    G --> H[Exchange never re-fires]
```

A real Auth0 `code` is single-use. Clear it right after the exchange, before storing the user, or a later rerun sees the same code still sitting in the URL and tries to exchange it again.

## What `clear()` actually clears

`st.query_params.clear()` (the `App->>QP: clear()` step above) does two things at once:

1. Empties Streamlit's in-memory `query_params` object.
2. Strips the query string off the actual URL in the browser's address bar -- `yourapp.com/?code=demo-123` becomes plain `yourapp.com`.

Without it, the browser's URL still has `?code=demo-123` sitting in it. Every rerun re-reads the *current* URL, so any later rerun (clicking "Log out," or any other button) would see `"code" in query_params == True` again and re-run the exchange -- harmless with the fake exchange here, but a real Auth0 `code` is single-use, so a second real exchange attempt fails with an error from Auth0's token endpoint. Clearing it right after the exchange is what prevents that.
