# 02: Exchange the code for tokens and read the claims

Diagrams for `02_code_exchange_and_claims.py`.

## Problem we are solving

The `code` in the redirect URL is not a user. It carries no email and no roles, and it works only once for a couple of minutes. The app still has to find out who logged in and what they are allowed to do.
In this exercise you send the code to Auth0's token endpoint, get an `id_token` back, decode it, and pick out the three fields the app keeps: `sub`, `email` and the roles claim.
Done when: the script prints all claims and a `user` dict with the sub, email and roles (roles is `[]` until you add the Auth0 Action from the README).

## Code to user dict

```mermaid
sequenceDiagram
    participant You
    participant Script as exchange_code_for_claims
    participant Auth0 as Auth0 /oauth/token

    You->>Script: paste code from exercise 1
    Script->>Auth0: fetch_token(code, grant_type=authorization_code)
    Auth0-->>Script: token dict with id_token
    Script->>Script: jwt.decode(id_token, verify_signature=False)
    Script-->>You: claims dict
    You->>You: user = sub, email, claims.get(ROLES_CLAIM, [])
```

The exchange is a direct HTTPS call from the script to Auth0, using the client secret. The id_token is decoded without checking the signature, which is acceptable here only because it just came straight from Auth0.

## Why it can fail

```mermaid
flowchart TB
    A[Paste code] --> B{"Code fresh and unused?"}
    B -- no --> C["invalid_grant error: redo exercise 1"]
    B -- yes --> D["Claims decoded"]
    D --> E{"Roles Action added in Auth0?"}
    E -- yes --> F["roles list filled"]
    E -- no --> G["roles = empty list"]
```

An old or reused code gives `invalid_grant`. A missing Action does not break anything, you just get no roles.
