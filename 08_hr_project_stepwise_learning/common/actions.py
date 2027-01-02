"""Ready-made dry-run stand-in for the step 07 agent, used by step 08 so the API needs no LLM.

In the real project this is contact() in 10_hr_agent_agentcore/agent/main.py.
"""


def act_on_candidates(rows: list[dict], slot_start: str, slot_end: str, job_spec: dict) -> list[dict]:
    results = []
    for r in rows:
        results.append(
            {
                "candidate_id": r.get("candidate_id", ""),
                "email": r.get("email", ""),
                "final_decision": r.get("final_decision", "rejected"),
                "send_status": {"sent": False, "dry_run": True},
            }
        )
    return results
