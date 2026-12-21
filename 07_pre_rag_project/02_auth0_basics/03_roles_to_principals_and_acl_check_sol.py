"""
Exercise 3 -- Turn roles into "principals" and use them for an ACL check.

No Auth0 network calls in this exercise -- this is pure logic, the same
logic app/auth.py's callers apply to whatever `roles` list came out of
exercise 2's id_token. It's worth practicing in isolation because it's
the piece that actually decides who can see what; the OAuth dance in
exercises 1-2 is just how you got a trustworthy `roles` list in the first
place.

app/auth.py's real shape:

    principals = ["public"] + [f"role:{r}" for r in user["roles"]]

...and app/retrieval/*.py filters retrieved chunks by checking whether a
chunk's `acl` list overlaps with the caller's `principals`.

Run:
    uv run python 03_roles_to_principals_and_acl_check_sol.py
"""
from dataclasses import dataclass, field


@dataclass
class Document:
    doc_id: str
    text: str
    acl: list  # e.g. ["public"] or ["role:hr", "role:manager"]


DOCUMENTS = [
    Document("d1", "The office is open Monday-Friday, 9am-6pm.", acl=["public"]),
    Document("d2", "Standard leave policy: 20 days per year.", acl=["role:employee"]),
    Document("d3", "Salary bands are confidential.", acl=["role:hr"]),
    Document("d4", "Manager escalation process for HR disputes.", acl=["role:hr", "role:manager"]),
]


def roles_to_principals(roles: list) -> list:
    """TODO: implement app/auth.py's exact rule --
    ["public"] + [f"role:{r}" for r in roles]"""
    return ["public"] + [f"role:{r}" for r in roles]


def filter_visible_documents(documents: list, principals: list) -> list:
    """TODO: return only the Documents whose `acl` list shares at least
    one entry with `principals`. Hint: set(doc.acl) & set(principals)
    being non-empty is the check -- this is the exact rule api.py's
    retrieval layer applies to every chunk before it ever reaches an
    LLM prompt."""
    return [doc for doc in documents if set(doc.acl) & set(principals)]


def can_upload(roles: list) -> bool:
    """TODO: mirror pages/1_Upload_Document.py's rule --
    only "hr" or "manager" roles may upload. Return True/False.
    Hint: bool({"hr", "manager"} & set(roles))"""
    return bool({"hr", "manager"} & set(roles))


def can_approve(roles: list) -> bool:
    """TODO: mirror pages/2_Pending_Approvals.py's rule --
    only "manager" may approve/reject (hr can only view their own
    pending uploads, read-only)."""
    return "manager" in roles


TEST_USERS = {
    "no_roles": [],
    "employee": ["employee"],
    "hr": ["employee", "hr"],
    "manager": ["employee", "manager"],
}


def main():
    for label, roles in TEST_USERS.items():
        principals = roles_to_principals(roles)
        visible = filter_visible_documents(DOCUMENTS, principals)
        print(f"\n=== {label} (roles={roles}) ===")
        print(f"principals = {principals}")
        print(f"can_upload  = {can_upload(roles)}")
        print(f"can_approve = {can_approve(roles)}")
        print("visible documents:")
        for doc in visible:
            print(f"  - [{doc.doc_id}] {doc.text}")


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------
# Reflection questions
#
# 1. "no_roles" still sees d1 in the output. Why -- what's guaranteeing
#    that a logged-in user with literally zero Auth0 roles always sees at
#    least the public documents?
#
# 2. `can_upload` and `can_approve` both check role membership, but with
#    different rules (hr-or-manager vs. manager-only). Why does this
#    project bother distinguishing "hr" from "manager" at all instead of
#    giving both the same permissions -- what real-world business rule
#    does that split encode (hint: re-read pages/2_Pending_Approvals.py's
#    docstring in 38_rag_selfhosted_stack)?
#
# 3. `filter_visible_documents` runs entirely in Python on data already
#    loaded into memory. In the real project, this same check happens
#    where retrieved chunks are already sitting in a list after a vector
#    search -- NOT as a WHERE clause in the original database query. What
#    could go wrong (performance-wise, or correctness-wise if someone
#    adds a new retrieval path later) if the ACL check isn't applied
#    consistently at every place documents get returned to a user?
# ---------------------------------------------------------------------------
#
# Answers
#
# 1. roles_to_principals always puts "public" first, whatever the roles
#    are. So even an empty roles list gives ["public"], and d1's acl
#    ["public"] always matches.
#
# 2. It's maker-checker: the person who uploads (hr) must not be the person
#    who approves (manager). If hr could approve their own uploads, one
#    person could put anything into the knowledge base with no second check.
#
# 3. If one retrieval path forgets the check, users get documents they
#    shouldn't see through that path. Filtering after the search can also
#    leave too few results (the top 5 might all be hidden). The safer design
#    is one shared function every path must go through, or filtering inside
#    the vector search itself.
# ---------------------------------------------------------------------------
