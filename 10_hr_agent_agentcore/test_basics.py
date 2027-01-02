"""Quick checks without AWS, Zoom or Brevo:   uv run test_basics.py"""
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "agent"))

import step3_zoom_and_email as services
from main import invoke
from step1_read_pdf import is_suspicious, pdf_to_text
from step2_score import decide, has_skill, score

# scoring
job = ["Python", "Docker", "Kubernetes", "MLflow", "Amazon Bedrock"]
assert score(job, ["python", "docker", "k8s", "mlflow", "AWS Bedrock"])["decision"] == "selected"
assert score(job, ["Python", "Docker", "MLflow"])["decision"] == "review"
assert score(job, ["Python"])["decision"] == "rejected"
assert score([], ["Python"])["decision"] == "review"
assert decide(70) == "review"
assert decide(70, select_from=70) == "selected"
assert decide(70, reject_to=70) == "rejected"
assert not has_skill("Java", ["JavaScript"])
assert not has_skill("AWS", ["Python"])
assert has_skill("AWS", ["AWS Lambda"])

# hidden text in a resume
samples = Path(__file__).parent / "samples_practice"
assert is_suspicious(pdf_to_text((samples / "resume_vikram.pdf").read_bytes()))
assert not is_suspicious(pdf_to_text((samples / "resume_aarav.pdf").read_bytes()))

# who receives emails
for key in ("BREVO_API_KEY", "DEMO_EMAIL", "SEND_TO_CANDIDATES", "ZOOM_ACCOUNT_ID"):
    os.environ.pop(key, None)
assert services.pick_receiver("a@example.com") is None                 # no key
os.environ["BREVO_API_KEY"] = "test"
assert services.pick_receiver("a@example.com") is None                 # key, but nobody allowed sending
os.environ["SEND_TO_CANDIDATES"] = "true"
assert services.pick_receiver("a@example.com") == "a@example.com"
os.environ["DEMO_EMAIL"] = "me@example.com"
assert services.pick_receiver("a@example.com") == "me@example.com"     # demo address wins

# bad requests stop before any email goes out
start = datetime(2030, 1, 15, 14, 0)
def request(decision, email="a@example.com", minutes=30):
    return {"action": "contact", "job_title": "X", "first_slot": start.isoformat(),
            "last_slot_end": (start + timedelta(minutes=minutes)).isoformat(),
            "candidates": [{"name": "A", "email": email, "matched": [], "decision": decision}]}
def last(payload):
    return list(invoke(payload))[-1]
assert "in review" in last(request("review"))["error"]
assert "no email" in last(request("selected", email=""))["error"]
assert "slots" in last(request("selected", minutes=10))["error"]

print("All basic checks OK")
