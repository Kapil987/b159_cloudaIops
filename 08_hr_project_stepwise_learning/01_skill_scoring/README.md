# Step 01 - Score a candidate against a job

**Builds toward** (in `10_hr_agent_agentcore`): agent/step2_score.py
**Needs:** None. Pure Python, no keys.

## Problem to solve
HR gets 50 resumes and cannot read them all. We need a number: how much of the job's required skills does each candidate have, and which group do they fall in?

- **In:** `required_skills = [python, docker, kubernetes, mlflow, amazon bedrock]` and a candidate with `[Python, Docker, AWS Bedrock (GenAI)]`
- **Out:** `match_percent = 60`, decision `manual_review`
- **Trap:** the job says "amazon bedrock", the resume says "AWS Bedrock (GenAI)". A plain string compare misses it, so skills must be normalized first and then compared word by word.

## TODO
Open `01_skill_scoring.py`, search for `TODO`, fill each one in order.

- [ ] `_normalize_skill`: clean one skill string and apply aliases
- [ ] `calc_match_percent`: share of required skills the candidate has
- [ ] `classify`: selected / manual_review / rejected using the two thresholds
- [ ] `prepare_scored_lists`: split all candidates into three buckets without touching the input

## Run
```bash
cd 01_skill_scoring
uv run python 01_skill_scoring.py
```

The file ends with a self-check. Step is done when it prints `Step 01 OK`.

## How it works
```mermaid
flowchart TD
    A["data: job_spec + candidates_input"] --> B["for each candidate"]
    B --> C["_normalize_skill on required and candidate skills"]
    C --> D["calc_match_percent<br/>matched required / total required"]
    D --> E{"classify"}
    E -- ">= shortlist_min (80)" --> S["selected"]
    E -- "<= reject_max (50)" --> X["rejected"]
    E -- "in between" --> M["manual_review"]
```
The LLM is not involved here on purpose. Scoring is plain code, so it is cheap, repeatable and testable. Only the fuzzy parts (reading PDFs, writing emails) are left to a model later.

## Think about
1. `_skills_match` compares whole words. What would go wrong with a simple `required in have` check when the job needs `java` and the resume says `javascript`?
2. The job says `amazon web services`, the resume says `aws`. Is it a match today? How would you fix it?
3. Why is the 50 to 80 band sent to a human instead of being decided by code?

Stuck? The reference code is in `../solutions/01_skill_scoring.py`. Try for 15 minutes first.
