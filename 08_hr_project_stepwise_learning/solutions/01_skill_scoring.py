"""
Step 01 - Score a candidate against a job. Pure Python, no LLM, no keys.

Maps to: 10_hr_agent_agentcore/agent/step2_score.py

Run:
    uv run python 01_skill_scoring.py
"""
import re
from typing import Any

SKILL_ALIASES = {
    "k8s": "kubernetes",
    "retrieval-augmented generation": "rag",
    "retrieval augmented generation": "rag",
}


def _normalize_skill(skill: Any) -> str:
    """'  Amazon SageMaker (ML) ' -> 'amazon sagemaker'"""
    # TODO 1: lowercase + strip, remove anything in (...), replace every character that is
    #         not a-z 0-9 + # . - / or space with a space, collapse repeated spaces,
    #         then map the result through SKILL_ALIASES (keep it as is if not an alias).
    # >>> SOLUTION
    s = str(skill).strip().lower()
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"[^a-z0-9+#.\-/\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return SKILL_ALIASES.get(s, s)
    # <<< SOLUTION


def _skills_match(required: str, have: str) -> bool:
    """Ready-made. Compares whole words, so 'java' does not match 'javascript'."""
    need = set(re.findall(r"[a-z0-9+#]+", required))
    need = need - {"amazon", "aws"} or need  # "amazon bedrock" = "aws bedrock" = "bedrock"
    return bool(need) and need <= set(re.findall(r"[a-z0-9+#]+", have))


def calc_match_percent(job_spec: dict, candidate: dict) -> int:
    """Percent of the job's required skills that the candidate has (0-100, int)."""
    # TODO 2: normalize both skill lists into sets (drop empty strings). If the job has no
    #         required skills return 0. Count required skills that match ANY candidate skill
    #         (use _skills_match) and return round(100 * matched / total).
    # >>> SOLUTION
    required = {_normalize_skill(s) for s in job_spec.get("required_skills", [])} - {""}
    have = {_normalize_skill(s) for s in candidate.get("skills", [])} - {""}
    if not required:
        return 0
    matched = sum(1 for r in required if any(_skills_match(r, h) for h in have))
    return round(100 * matched / len(required))
    # <<< SOLUTION


def thresholds(job_spec: dict) -> tuple[int, int]:
    """Ready-made. (shortlist_min, reject_max), defaults 80 and 50."""
    m = job_spec.get("match_thresholds") or {}
    return int(m.get("shortlist_min_percent", 80)), int(m.get("reject_max_percent", 50))


def classify(job_spec: dict, candidate: dict) -> dict:
    """-> {"decision": "selected" | "manual_review" | "rejected", "match_percent": int}"""
    # TODO 3: >= shortlist_min -> selected, <= reject_max -> rejected, anything between -> manual_review.
    #         No required skills means nothing to compare with, so that is manual_review too.
    # >>> SOLUTION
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
    # <<< SOLUTION


def prepare_scored_lists(data: dict) -> tuple[dict, list, list, list]:
    """data = {"job_spec": {...}, "candidates_input": [...]} -> (job_spec, selected, rejected, manual)"""
    # TODO 4: classify every candidate, copy the result (decision, match_percent) into a COPY of the
    #         candidate dict (do not mutate the input), and put it in the right bucket list.
    # >>> SOLUTION
    job_spec = data.get("job_spec") or {}
    selected, rejected, manual = [], [], []
    for c in data.get("candidates_input") or []:
        row = {**c, **classify(job_spec, c)}
        {"selected": selected, "rejected": rejected, "manual_review": manual}[row["decision"]].append(row)
    return job_spec, selected, rejected, manual
    # <<< SOLUTION


# ---- self-check (leave as is) ----
if __name__ == "__main__":
    from pathlib import Path
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from common.samples import load_sample_payload

    assert _normalize_skill("  Amazon SageMaker (ML) ") == "amazon sagemaker"
    assert _normalize_skill("Retrieval-Augmented Generation") == "rag"
    assert _normalize_skill("") == ""

    assert _skills_match("amazon bedrock", "aws bedrock")
    assert _skills_match("aws", "aws lambda")
    assert not _skills_match("java", "javascript")
    assert classify({"required_skills": []}, {"skills": ["python"]})["decision"] == "manual_review"

    data = load_sample_payload()
    job, selected, rejected, manual = prepare_scored_lists(data)
    assert "match_percent" not in data["candidates_input"][0], "do not mutate the input"

    for label, rows in [("selected", selected), ("manual_review", manual), ("rejected", rejected)]:
        for r in rows:
            print(f"{label:14} {r['candidate_id']} {r['name']:14} {r['match_percent']}%")

    assert [r["candidate_id"] for r in selected] == ["CAND-101", "CAND-104"]
    assert [r["candidate_id"] for r in manual] == ["CAND-102"]
    assert [r["candidate_id"] for r in rejected] == ["CAND-103"]
    print("\nStep 01 OK")
