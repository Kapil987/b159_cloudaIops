# 03: Roles to principals and the ACL check

Diagrams for `03_roles_to_principals_and_acl_check.py`.

## Problem we are solving

Auth0 tells you a user's roles, but a document list does not understand roles. If the app skips a consistent check, an employee may see salary bands, or an HR user may approve uploads that only a manager should approve.
In this exercise you turn roles into principals (`public` plus `role:<name>`), keep only documents whose `acl` overlaps with those principals, and write `can_upload` and `can_approve` rules. There are no network calls.
Done when: for the four test users the output shows the right principals, `no_roles` still sees only the public document, only hr and manager can upload, and only manager can approve.

## From roles to visible documents

```mermaid
flowchart LR
    A["roles, e.g. employee, hr"] --> B["roles_to_principals"]
    B --> C["principals: public, role:employee, role:hr"]
    D["DOCUMENTS with acl lists"] --> E["filter_visible_documents"]
    C --> E
    E --> F["documents where set(acl) and set(principals) overlap"]
```

`public` is always added, so a logged-in user with no roles still sees public documents. A document is visible if at least one of its acl entries is in the user's principals.

## Permission rules

```mermaid
flowchart TB
    R[roles] --> U{"hr or manager in roles?"}
    U -- yes --> U1["can_upload = True"]
    U -- no --> U2["can_upload = False"]
    R --> M{"manager in roles?"}
    M -- yes --> M1["can_approve = True"]
    M -- no --> M2["can_approve = False"]
```

Upload is open to hr and manager, approval to manager only. The main loop runs these checks for each test user and prints the results.
