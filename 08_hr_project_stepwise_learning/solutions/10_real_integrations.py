"""
Step 10 - Swap the dry-run pieces for the real Brevo (email) and Zoom calls, and add tracing.

Maps to: 10_hr_agent_agentcore/agent/step3_zoom_and_email.py and agent/settings.py
Setup help for the keys: ask your trainer for the page "Setup C" (Zoom, Brevo, LangSmith)

Run:
    uv run python 10_real_integrations.py                           # offline: proves the fallbacks work
    uv run python 10_real_integrations.py --live --to you@mail.com  # sends ONE real email to yourself
"""
import base64
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import llm as _load_env  # noqa: F401  (loads .env)


def pick_receiver(candidate_email: str) -> str | None:
    """Who gets the email? None means dry run. Ready-made, the same rules as in the real project."""
    if not os.getenv("BREVO_API_KEY"):
        return None
    if os.getenv("DEMO_EMAIL"):
        return os.environ["DEMO_EMAIL"]  # testing: every email goes here
    if os.getenv("SEND_TO_CANDIDATES", "").lower() == "true":
        return candidate_email  # real use, switched on by hand
    return None


def send_email_dynamic(to_email: str, subject: str, body: str) -> dict:
    """Same return shape as step 06: sent / dry_run / to / provider / reason."""
    receiver = pick_receiver(to_email)
    # TODO 1: no receiver -> return the dry-run dict (sent False, dry_run True, to to_email, reason "Sending is switched off.").
    #         Otherwise POST https://api.brevo.com/v3/smtp/email with header {"api-key": key} and JSON
    #         {"sender": {"name", "email"} from BREVO_SENDER_NAME / BREVO_SENDER_EMAIL,
    #          "to": [{"email": receiver}], "subject", "textContent": body}. Return "to": receiver.
    #         2xx -> sent True. Anything else, or an exception -> sent False with a short "reason".
    #         Never let an exception escape: one bad email must not stop a batch.
    # >>> SOLUTION
    if receiver is None:
        return {"sent": False, "dry_run": True, "to": to_email, "reason": "Sending is switched off."}
    payload = {
        "sender": {"name": os.getenv("BREVO_SENDER_NAME", "HR Team"),
                   "email": os.getenv("BREVO_SENDER_EMAIL", "noreply@example.com")},
        "to": [{"email": receiver}], "subject": subject, "textContent": body,
    }
    try:
        r = requests.post("https://api.brevo.com/v3/smtp/email", json=payload,
                          headers={"api-key": os.environ["BREVO_API_KEY"], "Content-Type": "application/json"}, timeout=30)
        if 200 <= r.status_code < 300:
            return {"sent": True, "dry_run": False, "to": receiver, "provider": "brevo"}
        return {"sent": False, "dry_run": False, "to": receiver, "provider": "brevo",
                "reason": f"Brevo error {r.status_code}: {r.text[:300]}"}
    except Exception as exc:
        return {"sent": False, "dry_run": False, "to": receiver, "provider": "brevo", "reason": str(exc)}
    # <<< SOLUTION


def get_zoom_token_dynamic() -> str | None:
    """Server-to-Server OAuth. None when credentials are missing."""
    # TODO 2: read ZOOM_ACCOUNT_ID, ZOOM_CLIENT_ID, ZOOM_CLIENT_SECRET; if any is missing return None.
    #         POST https://zoom.us/oauth/token?grant_type=account_credentials&account_id=<ZOOM_ACCOUNT_ID>
    #         with header Authorization: Basic base64("client_id:client_secret"). Return access_token.
    # >>> SOLUTION
    acc, cid, secret = (os.getenv(k) for k in ("ZOOM_ACCOUNT_ID", "ZOOM_CLIENT_ID", "ZOOM_CLIENT_SECRET"))
    if not all([acc, cid, secret]):
        return None
    auth = base64.b64encode(f"{cid}:{secret}".encode()).decode()
    r = requests.post(f"https://zoom.us/oauth/token?grant_type=account_credentials&account_id={acc}",
                      headers={"Authorization": f"Basic {auth}"}, timeout=30)
    r.raise_for_status()
    return r.json().get("access_token")
    # <<< SOLUTION


def create_zoom_meeting_dynamic(topic: str, start_time_utc_iso: str, duration_minutes: int) -> dict:
    """Real meeting when a token is available, otherwise a clearly labelled mock link."""
    # TODO 3: token = get_zoom_token_dynamic(). No token -> {"join_url": "https://zoom.example/mock", "source": "mock"}.
    #         Else POST https://api.zoom.us/v2/users/me/meetings with Bearer token and JSON
    #         {"topic", "type": 2, "start_time", "duration", "timezone": "Asia/Kolkata"}; return
    #         {"join_url": ..., "meeting_id": str(id), "source": "zoom"}.
    # >>> SOLUTION
    token = get_zoom_token_dynamic()
    if not token:
        return {"join_url": "https://zoom.example/mock", "source": "mock"}
    r = requests.post("https://api.zoom.us/v2/users/me/meetings",
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                      json={"topic": topic, "type": 2, "start_time": start_time_utc_iso,
                            "duration": duration_minutes, "timezone": "Asia/Kolkata"}, timeout=30)
    r.raise_for_status()
    m = r.json()
    return {"join_url": m.get("join_url", ""), "meeting_id": str(m.get("id", "")), "source": "zoom"}
    # <<< SOLUTION


def enable_langsmith_defaults() -> bool:
    """Turn LangSmith tracing on only when a key exists (so local runs stay quiet)."""
    # TODO 4: if LANGSMITH_API_KEY is set: os.environ.setdefault("LANGCHAIN_TRACING_V2", "true") and a
    #         LANGCHAIN_PROJECT, return True. Otherwise force LANGCHAIN_TRACING_V2 to "false" and return False.
    # >>> SOLUTION
    if os.getenv("LANGSMITH_API_KEY"):
        os.environ.setdefault("LANGCHAIN_TRACING_V2", "true")
        os.environ.setdefault("LANGCHAIN_PROJECT", "hr-stepwise")
        return True
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    return False
    # <<< SOLUTION


# ---- self-check (leave as is) ----
if __name__ == "__main__":
    live = "--live" in sys.argv
    if not live:
        for k in ("BREVO_API_KEY", "DEMO_EMAIL", "SEND_TO_CANDIDATES", "ZOOM_ACCOUNT_ID", "ZOOM_CLIENT_ID",
                  "ZOOM_CLIENT_SECRET", "LANGSMITH_API_KEY"):
            os.environ.pop(k, None)

        r = send_email_dynamic("a@example.com", "hi", "body")
        assert r["sent"] is False and r["dry_run"] is True
        os.environ["BREVO_API_KEY"] = "test"  # a key alone must not send anything
        assert pick_receiver("a@example.com") is None
        assert send_email_dynamic("a@example.com", "hi", "body")["dry_run"] is True
        os.environ["SEND_TO_CANDIDATES"] = "true"
        assert pick_receiver("a@example.com") == "a@example.com"
        os.environ["DEMO_EMAIL"] = "me@example.com"  # the demo address wins
        assert pick_receiver("a@example.com") == "me@example.com"
        os.environ.pop("BREVO_API_KEY")
        assert get_zoom_token_dynamic() is None
        assert create_zoom_meeting_dynamic("t", "2026-12-14T08:30:00Z", 30)["source"] == "mock"
        assert enable_langsmith_defaults() is False and os.environ["LANGCHAIN_TRACING_V2"] == "false"

        os.environ["LANGSMITH_API_KEY"] = "x"
        assert enable_langsmith_defaults() is True
        print("Offline test OK (use --live to try the real services)")
    else:
        to = sys.argv[sys.argv.index("--to") + 1]
        os.environ["DEMO_EMAIL"] = to  # only this address can get the email
        print(send_email_dynamic(to, "Step 10 test", "If you can read this, Brevo works."))
        print(create_zoom_meeting_dynamic("Step 10 test", "2026-12-14T08:30:00Z", 30))
    print("\nStep 10 OK")
