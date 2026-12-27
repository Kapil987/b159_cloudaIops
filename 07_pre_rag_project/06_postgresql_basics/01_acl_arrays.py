"""
Exercise 1 — ACL arrays and the `&&` overlap operator.

Scenario: you have a table of documents, each tagged with the roles
allowed to see it (e.g. {public}, {role:hr}, {role:hr,role:finance}).
A "user" logging in has their OWN list of role-tags (their "principals" —
e.g. ["public", "role:hr"]). You need one query that returns only the
documents whose ACL overlaps with that user's principals — exactly what
`app/retrieval/search.py` / `keyword_search.py` do in the capstone via
`WHERE c.acl && %s`.

Run:
    uv run python 01_acl_arrays.py
"""
from db import get_connection

_SETUP_SQL = """
DROP TABLE IF EXISTS documents_ex1;

CREATE TABLE documents_ex1 (
    doc_id   SERIAL PRIMARY KEY,
    title    TEXT NOT NULL,
    acl      TEXT[] NOT NULL
);

INSERT INTO documents_ex1 (title, acl) VALUES
    ('Company Holiday Calendar', ARRAY['public']),
    ('Q3 Salary Bands',          ARRAY['role:hr']),
    ('Finance Audit Report',     ARRAY['role:finance']),
    ('HR + Finance Joint Policy', ARRAY['role:hr', 'role:finance']),
    ('All-Hands Slides',         ARRAY['public']);
"""


def setup() -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(_SETUP_SQL)
        conn.commit()


def visible_documents(principals: list[str]) -> list[tuple[int, str, list[str]]]:
    """Returns (doc_id, title, acl) for every document whose acl
    overlaps with `principals`.

    TODO: write the query. You need:
      - SELECT doc_id, title, acl FROM documents_ex1
      - WHERE acl && %s   <- the array-overlap operator: true if the two
        arrays share at least one element. %s should be bound to
        `principals` (psycopg will adapt a Python list to a Postgres
        array automatically — pass it as one element of your params
        tuple/list, e.g. cur.execute(sql, [principals])).
      - ORDER BY doc_id (for stable/comparable output)

    Return the fetched rows as a list of tuples.
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            # TODO: cur.execute(...) then return cur.fetchall()
            raise NotImplementedError("fill in the query above")


if __name__ == "__main__":
    setup()

    print("--- A user with only 'public' access sees: ---")
    for row in visible_documents(["public"]):
        print(row)

    print("\n--- A user with 'public' + 'role:hr' sees: ---")
    for row in visible_documents(["public", "role:hr"]):
        print(row)

    print("\n--- A user with 'role:finance' only sees: ---")
    for row in visible_documents(["role:finance"]):
        print(row)

    # Expected: the 'public' user sees 2 rows (Holiday Calendar, All-Hands
    # Slides). The 'public'+'role:hr' user sees those 2 PLUS Q3 Salary
    # Bands AND the HR+Finance Joint Policy (its acl overlaps on
    # 'role:hr' even though the user has no 'role:finance'). The
    # 'role:finance'-only user sees Finance Audit Report AND the
    # HR+Finance Joint Policy, but NOT Q3 Salary Bands.


# --- Reflection ---------------------------------------------------------
# 1. The HR+Finance Joint Policy document is visible to a user with
#    EITHER role:hr OR role:finance (not both). Is that the ACL semantics
#    you'd actually want in a real system, or would some documents need
#    "must have ALL of these roles" instead? Does `&&` alone give you
#    that, or would you need a different query?
# 2. Why store ACLs as a Postgres array column with `&&` instead of a
#    separate join table with one row per (document, role)? What do you
#    gain (schema simplicity, one column, no join) and what do you lose
#    (e.g. can you easily list "every document role:hr can see" with an
#    index-friendly query at scale? Can you enforce that a role tag is
#    spelled consistently everywhere?) compared to a normalized join table?
# 3. This exercise checks ACLs in application-level SQL, run explicitly by
#    your own query. What would happen to someone's data if a developer
#    forgot to add the `&&` filter to a new query on this table? Is there
#    anything Postgres itself (not your application code) could do to make
#    that mistake harder, like Row-Level Security?
