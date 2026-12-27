"""Upload, approve and reject documents. Nothing here is slow: the worker does the slow part."""
from pathlib import Path

from app.access import CAN_READ
from app.store import database


def upload(path: str, access: str, role: str) -> str:
    if role not in ("staff", "manager"):
        return "Only staff and managers can upload."
    if access not in CAN_READ:
        return f"Access must be one of {list(CAN_READ)}."
    name, text = Path(path).name, Path(path).read_text(encoding="utf-8")
    with database() as db:
        last = db.execute(
            "SELECT * FROM documents WHERE name = ? AND status NOT IN ('rejected', 'failed') ORDER BY version DESC", (name,)
        ).fetchone()
        if last and last["text"] == text:
            return f"{name} was already uploaded as document {last['id']} ({last['status']})."
        version = db.execute("SELECT COALESCE(MAX(version), 0) + 1 FROM documents WHERE name = ?", (name,)).fetchone()[0]
        status = "approved" if role == "manager" else "pending"
        new_id = db.execute(
            "INSERT INTO documents (name, version, access, text, uploaded_by, status) VALUES (?, ?, ?, ?, ?, ?)",
            (name, version, access, text, role, status),
        ).lastrowid
        if status == "approved":
            db.execute("INSERT INTO jobs (document_id) VALUES (?)", (new_id,))
    waiting = "waiting for the worker" if status == "approved" else "waiting for a manager"
    return f"Document {new_id}: {name} version {version}, {waiting}."


def decide(document_id: int, role: str, approve: bool) -> str:
    if role != "manager":
        return "Only managers can do this."
    with database() as db:
        changed = db.execute(
            "UPDATE documents SET status = ? WHERE id = ? AND status = 'pending'",
            ("approved" if approve else "rejected", document_id),
        ).rowcount
        if not changed:
            return f"Document {document_id} is not waiting for approval."
        if approve:
            db.execute("INSERT INTO jobs (document_id) VALUES (?)", (document_id,))
    return f"Document {document_id} approved, waiting for the worker." if approve else f"Document {document_id} rejected."
