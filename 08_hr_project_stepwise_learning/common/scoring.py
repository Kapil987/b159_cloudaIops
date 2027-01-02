"""Ready-made copy of the step 01 solution, used by step 08. Swap in your own if you like."""

import re
from typing import Any

SKILL_ALIASES = {
    "k8s": "kubernetes",
    "retrieval-augmented generation": "rag",
    "retrieval augmented generation": "rag",
}


def _normalize_skill(skill: Any) -> str:
    """'  Amazon SageMaker (ML) ' -> 'amazon sagemaker'"""
    s = str(skill).strip().lower()
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"[^a-z0-9+#.\-/\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return SKILL_ALIASES.get(s, s)


def _skills_match(required: str, have: str) -> bool:
    """Ready-made. Compares whole words, so 'java' does not match 'javascript'."""
    need = set(re.findall(r"[a-z0-9+#]+", required))
    need = need - {"amazon", "aws"} or need  # "amazon bedrock" = "aws bedrock" = "bedrock"
    return bool(need) and need <= set(re.findall(r"[a-z0-9+#]+", have))


def calc_match_percent(job_spec: dict, candidate: dict) -> int:
    """Percent of the job's required skills that the candidate has (0-100, int)."""
    required = {_normalize_skill(s) for s in job_spec.get("required_skills", [])} - {""}
    have = {_normalize_skill(s) for s in candidate.get("skills", [])} - {""}
    if not required:
        return 0
    matched = sum(1 for r in required if any(_skills_match(r, h) for h in have))
    return round(100 * matched / len(required))


def thresholds(job_spec: dict) -> tuple[int, int]:
    """Ready-made. (shortlist_min, reject_max), defaults 80 and 50."""
    m = job_spec.get("match_thresholds") or {}
    return int(m.get("shortlist_min_percent", 80)), int(m.get("reject_max_percent", 50))


def classify(job_spec: dict, candidate: dict) -> dict:
    """-> {"decision": "selected" | "manual_review" | "rejected", "match_percent": int}"""
    shortlist_min, reject_max = thresholds(job_spec)
    match = calc_match_percent(job_spec, candidate)
    if not job_spec.get("required_skills"):
        decision = "manual_review"  # nothing to compare with, so a person must look
    elif match >= shortlist_min:
        decision = "selected"
    elif match <= reject_max:
        decision = "rejected"
    else:
        decision = "manual_review"
    return {"decision": decision, "match_percent": match}


def prepare_scored_lists(data: dict) -> tuple[dict, list, list, list]:
    """data = {"job_spec": {...}, "candidates_input": [...]} -> (job_spec, selected, rejected, manual)"""
    job_spec = data.get("job_spec") or {}
    selected, rejected, manual = [], [], []
    for c in data.get("candidates_input") or []:
        row = {**c, **classify(job_spec, c)}
        {"selected": selected, "rejected": rejected, "manual_review": manual}[row["decision"]].append(row)
    return job_spec, selected, rejected, manual
