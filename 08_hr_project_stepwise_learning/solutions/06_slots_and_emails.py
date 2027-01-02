"""
Step 06 - Interview slots and email text. No LLM yet, no real email yet.

Maps to: 10_hr_agent_agentcore/agent/main.py -> contact() (the slots),
         agent/step4_hr_agent.py -> send_message() (the email text)

Run:
    uv run python 06_slots_and_emails.py
"""
import os
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
INTERVIEW_OFFSET_DAYS = 1  # 1 = tomorrow, 0 = today


def interview_date_ist(now: datetime | None = None) -> date:
    """Calendar date of the interview in IST."""
    # TODO 1: take "now" in IST (datetime.now(IST) when now is None) and add INTERVIEW_OFFSET_DAYS days.
    # >>> SOLUTION
    now = now or datetime.now(IST)
    return now.astimezone(IST).date() + timedelta(days=INTERVIEW_OFFSET_DAYS)
    # <<< SOLUTION


def allocate_slot_for_selected_candidate(window_start: str, window_end: str, index: int, minutes: int = 30) -> tuple[str, str]:
    """Give the index-th selected candidate their own slot inside the HR window ("14:00" to "18:00")."""
    # TODO 2: slot start = window_start + index * minutes, slot end = start + minutes.
    #         Raise RuntimeError if the slot would end after window_end. Return ("HH:MM", "HH:MM").
    #         (use datetime.strptime(x, "%H:%M") for the maths)
    # >>> SOLUTION
    fmt = "%H:%M"
    start = datetime.strptime(window_start, fmt) + timedelta(minutes=minutes * index)
    end = start + timedelta(minutes=minutes)
    if end > datetime.strptime(window_end, fmt):
        raise RuntimeError("Interview window is too short for the number of selected candidates.")
    return start.strftime(fmt), end.strftime(fmt)
    # <<< SOLUTION


def build_email(candidate: dict, job_spec: dict, slot_start: str, join_url: str = "") -> tuple[str, str]:
    """-> (subject, body). Selected candidates get an invite, everyone else a polite rejection."""
    name = candidate.get("name", "Candidate")
    title = job_spec.get("title", "the role")
    # TODO 3: if candidate["final_decision"] == "selected": subject "Interview Invitation - <title>",
    #         body must contain the name, the date (interview_date_ist()), slot_start, "IST" and join_url.
    #         Otherwise: subject "Application Update - <title>", body must contain the name and the
    #         word "regret". Sign off with "HR Team".
    # >>> SOLUTION
    if candidate.get("final_decision") == "selected":
        subject = f"Interview Invitation - {title}"
        body = (
            f"Hello {name},\n\n"
            f"You have been selected for the next stage for the {title} position.\n"
            f"Date and time: {interview_date_ist():%A, %d %B %Y} at {slot_start} IST (UTC+05:30)\n"
            f"Zoom link: {join_url}\n\nBest regards,\nHR Team"
        )
    else:
        subject = f"Application Update - {title}"
        body = (
            f"Dear {name},\n\nThank you for applying for the {title} position. After careful "
            "consideration we regret to inform you that we will not move forward.\n\nBest regards,\nHR Team"
        )
    return subject, body
    # <<< SOLUTION


def send_email_dynamic(to_email: str, subject: str, body: str) -> dict:
    """Dry run unless BREVO_API_KEY is set. Step 10 adds the real call."""
    # TODO 4: if BREVO_API_KEY is not set return
    #         {"sent": False, "dry_run": True, "to": to_email, "reason": "BREVO_API_KEY is not configured."}
    #         (for now you can also return a similar dict when it IS set, step 10 replaces that part)
    # >>> SOLUTION
    if not os.getenv("BREVO_API_KEY"):
        return {"sent": False, "dry_run": True, "to": to_email, "reason": "BREVO_API_KEY is not configured."}
    return {"sent": False, "dry_run": True, "to": to_email, "reason": "real sending is added in step 10"}
    # <<< SOLUTION


# ---- self-check (leave as is) ----
if __name__ == "__main__":
    os.environ.pop("BREVO_API_KEY", None)

    fixed = datetime(2026, 12, 12, 23, 30, tzinfo=ZoneInfo("UTC"))  # 05:00 on 13 Dec in IST
    assert interview_date_ist(fixed) == date(2026, 12, 14), interview_date_ist(fixed)

    assert allocate_slot_for_selected_candidate("14:00", "18:00", 0) == ("14:00", "14:30")
    assert allocate_slot_for_selected_candidate("14:00", "18:00", 7) == ("17:30", "18:00")
    try:
        allocate_slot_for_selected_candidate("14:00", "18:00", 8)
    except RuntimeError:
        pass
    else:
        raise AssertionError("slot 8 should not fit")

    job = {"title": "MLOps Engineer"}
    subj, body = build_email({"name": "Aarav", "final_decision": "selected"}, job, "14:30", "https://zoom.example/j/1")
    assert "Interview" in subj and "Aarav" in body and "14:30" in body and "https://zoom.example/j/1" in body
    subj, body = build_email({"name": "Rohan", "final_decision": "rejected"}, job, "")
    assert "Update" in subj and "Rohan" in body and "regret" in body

    res = send_email_dynamic("a@example.com", subj, body)
    assert res["dry_run"] is True and res["sent"] is False
    print(subj, "\n", body, "\n", res)
    print("\nStep 06 OK")
