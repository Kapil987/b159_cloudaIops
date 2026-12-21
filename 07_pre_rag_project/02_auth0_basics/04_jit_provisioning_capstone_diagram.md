# 04: JIT provisioning capstone

Diagrams for `04_jit_provisioning_capstone.py`.

## Problem we are solving

Auth0 knows who users are, but the app's own database needs a row for each person, for example so `documents.uploaded_by` has something to point at. A signup form would duplicate Auth0, and a plain INSERT would crash when the same person logs in a second time.
In this exercise you exchange a code for the user, then create the local row on first login and update the email on later logins (a dict stands in for the Postgres table). Then you compute the principals.
Done when: the first run prints "inserted", a second login as the same account prints "updated", and the table still holds one row for that `auth0_sub`.

## Login to provisioned user

```mermaid
sequenceDiagram
    participant You
    participant Script
    participant Auth0
    participant Table as FAKE_USERS_TABLE

    You->>Script: paste fresh code
    Script->>Auth0: fetch_token, then decode id_token
    Auth0-->>Script: sub, email, roles
    Script->>Table: provision_user(user)
    Table-->>Script: "inserted" or "updated"
    Script->>Script: roles_to_principals(roles)
    Script-->>You: outcome, table contents, principals
```

Everything runs once per login. The roles are used for principals and are not saved in the table.

## Insert or update

```mermaid
flowchart TB
    A["provision_user(user)"] --> B{"auth0_sub already a key?"}
    B -- no --> C["store email, return inserted"]
    B -- yes --> D["overwrite email, return updated"]
```

This is the dict version of `INSERT ... ON CONFLICT (auth0_sub) DO UPDATE SET email`. It is safe to call on every login.
