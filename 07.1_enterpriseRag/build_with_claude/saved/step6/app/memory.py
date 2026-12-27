"""Remember the last messages of each user."""
from app.store import database


def recall(user: str, last: int = 5) -> str:
    with database() as db:
        rows = db.execute("SELECT * FROM messages WHERE user = ? ORDER BY id DESC LIMIT ?", (user, last)).fetchall()
    return "\n".join(f"User: {r['question']}\nAssistant: {r['answer']}" for r in reversed(rows))


def save(user: str, question: str, answer: str) -> None:
    with database() as db:
        db.execute("INSERT INTO messages (user, question, answer) VALUES (?, ?, ?)", (user, question, answer))
