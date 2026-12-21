# 01: Sign up and build the Auth0 login URL

Diagrams for `01_signup_and_login_url.py`.

## Problem we are solving

Your app should never ask for passwords. But to send users to Auth0, it needs an exact login URL with your client ID, callback address and scopes. One wrong value and Auth0 refuses the request.
In this exercise you set up a free Auth0 tenant, then build that URL with `OAuth2Session.create_authorization_url()` and open it in a browser.
Done when: the printed URL opens the Auth0 login page, and after you log in the browser lands on `http://localhost:8501/?code=...&state=...` (a connection error there is expected).

## Building the login URL

```mermaid
flowchart LR
    A[".env: domain, client id, secret"] --> B["OAuth2Session with redirect_uri and scope 'openid profile email'"]
    B --> C["create_authorization_url(https://DOMAIN/authorize)"]
    C --> D["(url, state) tuple"]
    D --> E["Return url, state is discarded"]
    E --> F["main() prints the url"]
```

The script reads the tenant settings from `.env`, builds a session and asks authlib for the `/authorize` URL. Only the URL is kept. `state` is thrown away in this toy exercise.

## What happens when you open it

```mermaid
sequenceDiagram
    participant You as You (browser)
    participant Script as Script
    participant Auth0 as Auth0

    Script-->>You: print login URL
    You->>Auth0: open /authorize?client_id=...&redirect_uri=...
    Auth0->>Auth0: check redirect_uri is in Allowed Callback URLs
    Auth0-->>You: login or sign up page
    You->>Auth0: enter credentials (app never sees them)
    Auth0-->>You: redirect to localhost:8501/?code=...&state=...
    Note over You: nothing listens on 8501, but the code is in the address bar
```

The password goes to Auth0 only. The redirect puts a short-lived `code` in the address bar, and you copy it into exercise 2.
