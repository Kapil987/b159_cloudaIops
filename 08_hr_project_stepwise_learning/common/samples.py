"""Sample files shared by all steps (ready-made, nothing to fill in)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# The same invented people as in the real project. Never use its "samples" folder, it has real addresses.
PDF_DIR = ROOT.parent / "10_hr_agent_agentcore" / "samples_practice"
JD_PDF = PDF_DIR / "job_description.pdf"
RESUME_PDFS = sorted(PDF_DIR.glob("resume_*.pdf"))


def load_sample_payload() -> dict:
    """The JSON that step 04 produces: {"job_spec": {...}, "candidates_input": [...]}."""
    return json.loads((Path(__file__).parent / "sample_payload.json").read_text(encoding="utf-8"))
