"""STEP 3: the two outside services, Zoom and Brevo. Plain functions, no AI.

Without keys nothing real happens: Zoom gives a fake link and email is a dry run.
"""
import os
from datetime import datetime

import requests

import settings  # noqa: F401  (loads the keys)


def create_zoom_meeting(topic: str, start: datetime, minutes: int = 30) -> dict:
    account_id = os.getenv("ZOOM_ACCOUNT_ID")
    if not account_id:
        return {"join_url": "https://zoom.example.com/fake-meeting", "status": "fake link"}

    # 1. Swap our app keys for a token (valid for 1 hour)
    response = requests.post(
        "https://zoom.us/oauth/token",
        params={"grant_type": "account_credentials", "account_id": account_id},
        auth=(os.environ["ZOOM_CLIENT_ID"], os.environ["ZOOM_CLIENT_SECRET"]),
        timeout=30,
    )
    response.raise_for_status()
    token = response.json()["access_token"]

    # 2. Create the meeting (type 2 = scheduled meeting)
    response = requests.post(
        "https://api.zoom.us/v2/users/me/meetings",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "topic": topic,
            "type": 2,
            "start_time": start.strftime("%Y-%m-%dT%H:%M:%S"),
            "duration": minutes,
            "timezone": "Asia/Kolkata",
        },
        timeout=30,
    )
    response.raise_for_status()
    return {"join_url": response.json()["join_url"], "status": "created"}


def pick_receiver(candidate_email: str) -> str | None:
    """Who gets the email? None means dry run."""
    if not os.getenv("BREVO_API_KEY"):
        return None
    if os.getenv("DEMO_EMAIL"):
        return os.environ["DEMO_EMAIL"]
    if os.getenv("SEND_TO_CANDIDATES", "").lower() == "true":
        return candidate_email
    return None


def send_email(candidate_email: str, subject: str, body: str) -> dict:
    receiver = pick_receiver(candidate_email)
    if receiver is None:
        return {"status": "dry run", "to": candidate_email}

    response = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={"api-key": os.environ["BREVO_API_KEY"]},
        json={
            "sender": {
                "name": os.getenv("BREVO_SENDER_NAME") or "HR Team",
                "email": os.environ["BREVO_SENDER_EMAIL"],
            },
            "to": [{"email": receiver}],
            "subject": subject,
            "textContent": body,
        },
        timeout=30,
    )
    if not response.ok:
        raise RuntimeError(f"Brevo error {response.status_code}: {response.text[:200]}")
    return {"status": "sent", "to": receiver}


if __name__ == "__main__":
    print(create_zoom_meeting("Interview: Test", datetime(2030, 1, 15, 14, 0)))
    print(send_email("test@example.com", "Hello", "This is a test."))
