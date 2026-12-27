"""
Exercise 3 — document versioning via family_id + version_number.

Scenario: someone uploads "Employee Handbook v1", then later re-uploads
an updated "Employee Handbook v2". The capstone NEVER overwrites or
deletes the old row — instead, both versions get the same
`doc_family_id` (a shared UUID identifying "this logical document,
across all its versions") and different `version_number`s. This
preserves history (old answers that cited v1 stay explainable/auditable)
while still letting queries easily find "the current version" of each
family.

This exercise: insert 2-3 versions each of 2 different document
families, then write a query that returns ONLY the latest version per
family — the exact shape you'd need for "what's the current handbook,"
ignoring superseded versions.

Run:
    uv run python 03_document_versioning.py
"""
from db import get_connection

_SETUP_SQL = """
DROP TABLE IF EXISTS documents_ex3;

CREATE TABLE documents_ex3 (
    doc_id          SERIAL PRIMARY KEY,
    doc_family_id   INT NOT NULL,
    version_number  INT NOT NULL,
    title           TEXT NOT NULL,
    filename        TEXT NOT NULL
);

-- Family 1: Employee Handbook, 3 versions.
INSERT INTO documents_ex3 (doc_family_id, version_number, title, filename) VALUES
    (1, 1, 'Employee Handbook', 'handbook_v1.pdf'),
    (1, 2, 'Employee Handbook', 'handbook_v2.pdf'),
    (1, 3, 'Employee Handbook', 'handbook_v3.pdf');

-- Family 2: Travel Policy, 2 versions.
INSERT INTO documents_ex3 (doc_family_id, version_number, title, filename) VALUES
    (2, 1, 'Travel Policy', 'travel_v1.pdf'),
    (2, 2, 'Travel Policy', 'travel_v2.pdf');
"""


def setup() -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(_SETUP_SQL)
        conn.commit()


def latest_versions() -> list[tuple[int, int, int, str, str]]:
    """Returns (doc_id, doc_family_id, version_number, title, filename)
    for ONLY the highest version_number in each doc_family_id.

    TODO: write this query. Two common approaches — pick one:

    Approach A (DISTINCT ON, Postgres-specific, concise):
        SELECT DISTINCT ON (doc_family_id) doc_id, doc_family_id, version_number, title, filename
        FROM documents_ex3
        ORDER BY doc_family_id, version_number DESC

    Approach B (subquery/window function, more portable across DBs):
        SELECT doc_id, doc_family_id, version_number, title, filename
        FROM documents_ex3 d
        WHERE version_number = (
            SELECT MAX(version_number) FROM documents_ex3 WHERE doc_family_id = d.doc_family_id
        )
        ORDER BY doc_family_id
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            # TODO: cur.execute(...) then return cur.fetchall()
            raise NotImplementedError("fill in the query above")


if __name__ == "__main__":
    setup()

    print("--- Latest version per document family ---")
    for row in latest_versions():
        print(row)

    # Expected: exactly 2 rows — (Employee Handbook, version_number=3,
    # handbook_v3.pdf) and (Travel Policy, version_number=2,
    # travel_v2.pdf). handbook_v1.pdf and handbook_v2.pdf, and
    # travel_v1.pdf, should NOT appear — they're superseded but still sit
    # in the table, untouched.


# --- Reflection ---------------------------------------------------------
# 1. This design never overwrites or deletes an old version's row. What
#    would you lose if, instead, you just UPDATEd the same row in place
#    every time a new version was uploaded (e.g. for an audit trail, or
#    for an answer that cited an old version and needs to explain which
#    exact version it read)?
# 2. The capstone also has a separate `superseded_at` timestamp and an
#    `approval_status` field, independent of `version_number`. Why might
#    "this is the latest version_number in its family" NOT be the same
#    question as "this is the version currently approved for active use"?
#    (hint: what if the newest version was just uploaded and hasn't been
#    approved yet?)
# 3. If a chunk (in the `chunks` table) is generated from a specific
#    document version and that version later gets superseded, should the
#    old chunks be deleted, kept but excluded from search, or something
#    else? What does your answer imply about whether `chunks.status`
#    needs to track version-supersession too?
