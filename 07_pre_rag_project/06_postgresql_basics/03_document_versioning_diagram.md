# 03: Document versioning with family and version number

Diagrams for `03_document_versioning.py`.

## Problem we are solving

HR uploads an updated Employee Handbook. If you overwrite the old row, you lose history, and an old answer that cited v1 can no longer be explained. If you keep both rows, a search may show the old version too.
In this exercise you keep every version as its own row, tied together by `doc_family_id` and `version_number`, and write a query that returns only the highest version of each family.
Done when: you get exactly 2 rows, `handbook_v3.pdf` and `travel_v2.pdf`, while the older versions stay in the table untouched.

## Data layout

```mermaid
erDiagram
    documents_ex3 {
        int doc_id PK
        int doc_family_id
        int version_number
        text title
        text filename
    }
```

Family 1 (Employee Handbook) has versions 1 to 3. Family 2 (Travel Policy) has versions 1 and 2.

## Picking the latest per family

```mermaid
flowchart TB
    R["All 5 rows"] --> G["Group by doc_family_id"]
    G --> F1["Family 1: v1, v2, v3"]
    G --> F2["Family 2: v1, v2"]
    F1 -->|"highest version_number"| L1["handbook_v3.pdf"]
    F2 -->|"highest version_number"| L2["travel_v2.pdf"]
```

Either `DISTINCT ON (doc_family_id)` with `ORDER BY doc_family_id, version_number DESC`, or a `MAX(version_number)` subquery gives this result.
