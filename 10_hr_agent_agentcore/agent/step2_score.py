"""STEP 2: score each resume. Plain Python, no AI.

Same resume in, same score out, every time. And we can explain every score.
"""
import re

SELECT_FROM = 80  # 80% or more  -> selected
REJECT_TO = 50    # 50% or less  -> rejected, in between -> review

SHORT_NAMES = {"retrieval augmented generation": "rag", "k8s": "kubernetes"}


def skill_words(skill: str) -> set[str]:
    """'Amazon Bedrock' -> {'amazon', 'bedrock'}"""
    text = " ".join(re.findall(r"[a-z0-9+#]+", skill.lower()))
    text = SHORT_NAMES.get(text, text)
    return set(text.split())


def has_skill(required: str, resume_skills: list[str]) -> bool:
    """Compare whole words, so 'Java' does not match 'JavaScript'."""
    need = skill_words(required)
    need = need - {"amazon", "aws"} or need  # "Amazon Bedrock" = "AWS Bedrock" = "Bedrock"
    return any(need <= skill_words(skill) for skill in resume_skills)


def decide(percent: int, select_from: int = SELECT_FROM, reject_to: int = REJECT_TO) -> str:
    if percent >= select_from:
        return "selected"
    if percent <= reject_to:
        return "rejected"
    return "review"


def score(required_skills: list[str], resume_skills: list[str]) -> dict:
    matched = [s for s in required_skills if has_skill(s, resume_skills)]
    missing = [s for s in required_skills if s not in matched]
    percent = round(100 * len(matched) / len(required_skills)) if required_skills else 0

    # No required skills = nothing to compare with, so a person must look.
    decision = decide(percent) if required_skills else "review"
    return {"match_percent": percent, "matched": matched, "missing": missing, "decision": decision}


if __name__ == "__main__":
    job = ["Python", "Docker", "Kubernetes", "MLflow", "Amazon Bedrock"]
    print("Aarav", score(job, ["Python", "Docker", "Kubernetes", "MLflow", "AWS Bedrock"]))
    print("Neha ", score(job, ["Python", "Docker", "MLflow", "Tableau"]))
    print("Rohan", score(job, ["Python", "Excel", "SQL"]))
