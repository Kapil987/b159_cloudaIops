# 01: ACL arrays and the overlap operator

Diagrams for `01_acl_arrays.py`.

## Problem we are solving

A company keeps HR, finance and public documents in one table. If a search returns everything, an ordinary employee can read salary bands.
In this exercise you give each document a list of allowed roles (`acl TEXT[]`), and write one query using `acl && %s` that returns only documents sharing at least one role with the user.
Done when: a `public` user sees 2 documents, a `public` + `role:hr` user sees 4, and a `role:finance` user sees 2 (Finance Audit Report and the HR + Finance Joint Policy, not Q3 Salary Bands).

## Table and the data

```mermaid
erDiagram
    documents_ex1 {
        int doc_id PK
        text title
        text_array acl
    }
```

Five rows. Examples: `Q3 Salary Bands` has `{role:hr}`, `HR + Finance Joint Policy` has `{role:hr, role:finance}`.

## How the query filters

```mermaid
flowchart LR
    U["User principals, e.g. public and role:hr"] --> Q["WHERE acl && principals"]
    T["documents_ex1 rows"] --> Q
    Q -->|"at least one shared role"| Keep["row returned"]
    Q -->|"no shared role"| Drop["row hidden"]
    Keep --> O["ORDER BY doc_id"]
```

`&&` is true if the two arrays share at least one element, so a document with two roles shows up for a user holding either one. The Python list is passed as one parameter and psycopg turns it into a Postgres array.
