# 05: Real Auth0 login in a Streamlit app

Diagrams for `05_streamlit_login_capstone.py`.

## Problem we are solving

In exercises 1 to 4 you had to copy the `code` out of a dead browser tab and paste it into a terminal. A real app cannot ask users to do that. It must send them to Auth0, receive the redirect, and keep them logged in by itself.
In this exercise you put the real Auth0 URL building and code exchange inside a Streamlit login gate. The gate reads `code` from `st.query_params`, stores the user in `st.session_state`, and shows the roles and principals.
Done when: clicking "Log in with Auth0" returns you to the app already logged in, the sidebar shows your email, `auth0_sub` and roles, and principals read `["public"]` until you assign a role.

## The login gate

```mermaid
flowchart TB
    A["Script reruns"] --> B{"user in session_state?"}
    B -- yes --> H["Show sidebar, principals"]
    B -- no --> C{"code in query_params?"}
    C -- yes --> D["exchange_code_for_user(code)"]
    D --> E["store user, clear query params"]
    E --> F["st.rerun()"]
    F --> A
    C -- no --> G["link_button 'Log in with Auth0', then st.stop()"]
```

Before login the app only shows the login button. After the redirect brings `?code=...`, the code is exchanged once, the user is saved in session state, and the URL is cleaned up.

## End to end

```mermaid
sequenceDiagram
    participant Browser
    participant App as Streamlit app (8501)
    participant Auth0

    Browser->>App: open app
    App-->>Browser: Log in with Auth0 button (get_login_url)
    Browser->>Auth0: login page
    Auth0-->>Browser: redirect to localhost:8501/?code=...
    Browser->>App: request with code
    App->>Auth0: fetch_token(code)
    Auth0-->>App: id_token
    App->>App: decode claims, session_state user, principals
    App-->>Browser: logged in view
```

Log out only deletes the user from `st.session_state`. It does not call Auth0's logout endpoint.
