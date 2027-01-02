"""
Step 07 - A tool-calling agent for ONE candidate.

Maps to: 10_hr_agent_agentcore/agent/step4_hr_agent.py -> contact_candidate()

The LLM does not send emails. It asks us to call tools, we run them, we feed the result back,
and repeat until the LLM stops asking. This is the loop you will use everywhere in agent work.

The AI chooses a tool and writes friendly words. Our code owns the facts: the address, the time, the link.

Run:
    uv run python 07_tool_calling_agent.py          # offline, scripted fake LLM
    uv run python 07_tool_calling_agent.py --live   # real Groq (needs GROQ_API_KEY)
"""
import sys
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

OUTBOX: list[dict] = []  # what our mock "email provider" received


def make_tools(candidate: dict, slot_start: str, slot_end: str, job_spec: dict, log: dict) -> list:
    """log remembers what really happened: log["zoom"] and log["email"]."""
    selected = candidate["final_decision"] == "selected"

    @tool
    def create_zoom_meeting() -> dict:
        """Create the Zoom interview for this candidate. Call this before send_candidate_email."""
        # TODO 1: make a fake meeting: {"join_url": "https://zoom.example/j/<something>", "slot_start_ist": ..., "slot_end_ist": ...}
        #         Save it in log["zoom"] and return {"status": "created"}. The AI does not need the link.
        # >>> SOLUTION
        log["zoom"] = {"join_url": f"https://zoom.example/j/{candidate['candidate_id']}",
                       "slot_start_ist": slot_start, "slot_end_ist": slot_end}
        return {"status": "created"}
        # <<< SOLUTION

    @tool
    def send_candidate_email(message: str) -> dict:
        """Send the email to this candidate. message is the text only, without address, time or link."""
        # TODO 2: a) if "email" is already in log, return {"error": "Already sent. Do not send again."}
        #         b) if selected and "zoom" is not in log, return {"error": "Call create_zoom_meeting first."}
        #         c) body = message. For a selected candidate add the slot and log["zoom"]["join_url"].
        #         d) append {"to": ..., "decision": ..., "body": body} to OUTBOX. Take the address and the
        #            decision from candidate, never from the AI.
        #         e) save and return log["email"] = {"candidate_id": ..., "email": ..., "final_decision": ...,
        #            "send_status": {"sent": False, "dry_run": True}}
        # >>> SOLUTION
        if "email" in log:
            return {"error": "Already sent. Do not send again."}
        if selected and "zoom" not in log:
            return {"error": "Call create_zoom_meeting first."}
        body = message
        if selected:
            body += f"\n\nInterview: {slot_start} to {slot_end} IST\nZoom link: {log['zoom']['join_url']}"
        OUTBOX.append({"to": candidate["email"], "decision": candidate["final_decision"], "body": body})
        log["email"] = {"candidate_id": candidate["candidate_id"], "email": candidate["email"],
                        "final_decision": candidate["final_decision"],
                        "send_status": {"sent": False, "dry_run": True}}
        return log["email"]
        # <<< SOLUTION

    # A rejected candidate's agent does not even HAVE the Zoom tool.
    return [create_zoom_meeting, send_candidate_email] if selected else [send_candidate_email]


def _run_candidate_with_tools(llm: Any, candidate: dict, slot_start: str, slot_end: str, job_spec: dict) -> tuple[str, dict | None]:
    """-> (agent_summary_text, log["email"] or None if no email was sent)"""
    log: dict = {}  # what really happened, written by our tools and not by the AI
    tools = make_tools(candidate, slot_start, slot_end, job_spec, log)
    tool_map = {t.name: t for t in tools}
    llm_tools = llm.bind_tools(tools)
    prompt = (
        "You are an HR automation assistant. Use tools to do the work.\n"
        "Call send_candidate_email exactly once. Call create_zoom_meeting first, only when the decision is selected.\n"
        "Write a short, kind message. \"selected\" means invited to an interview, it is not a job offer.\n"
        "Do not write an address, a time or a link. The system adds them.\n"
        f"Job: {job_spec.get('title', 'the role')}\nName: {candidate['name']}\nDecision: {candidate['final_decision']}\n"
        "After the tool calls reply with a one-line summary."
    )
    messages: list[Any] = [SystemMessage(content="Execute tools carefully and return a concise status."),
                           HumanMessage(content=prompt)]

    # TODO 3: loop at most 4 times:
    #   ai = llm_tools.invoke(messages); append it to messages
    #   if ai.tool_calls is empty: return (str(ai.content), log.get("email"))
    #   for each tool call (has "name", "args", "id"): look it up in tool_map, run tool.invoke(args),
    #     catch exceptions and turn them into {"error": ...}, and append ToolMessage(content=str(result), tool_call_id=call["id"]).
    # After the loop return ("Tool loop reached max iterations.", log.get("email"))
    # >>> SOLUTION
    for _ in range(4):
        ai = llm_tools.invoke(messages)
        messages.append(ai)
        calls = getattr(ai, "tool_calls", None) or []
        if not calls:
            return str(ai.content), log.get("email")
        for call in calls:
            t = tool_map.get(call["name"])
            if t is None:
                result = {"error": f"Unknown tool: {call['name']}"}
            else:
                try:
                    result = t.invoke(call.get("args") or {})
                except Exception as exc:
                    result = {"error": f"{type(exc).__name__}: {exc}"}
            messages.append(ToolMessage(content=str(result), tool_call_id=call["id"]))
    return "Tool loop reached max iterations.", log.get("email")
    # <<< SOLUTION


class ScriptedLLM:
    """Plays the role of the model: replies with a fixed script, so the loop can be tested offline."""

    def __init__(self, script: list[AIMessage]):
        self.script = list(script)

    def bind_tools(self, tools):
        self.tools = tools
        return self

    def invoke(self, messages):
        return self.script.pop(0)


# ---- self-check (leave as is) ----
if __name__ == "__main__":
    job = {"title": "MLOps Engineer"}
    cand = {"candidate_id": "CAND-101", "name": "Aarav", "email": "aarav@example.com",
            "final_decision": "selected", "match_percent": 100}

    fake = ScriptedLLM([
        AIMessage(content="", tool_calls=[{"name": "create_zoom_meeting", "args": {}, "id": "1"}]),
        AIMessage(content="", tool_calls=[{"name": "send_candidate_email", "id": "2",
                                           "args": {"message": "We would like to meet you."}}]),
        AIMessage(content="Zoom created and invite sent."),
    ])
    text, verified = _run_candidate_with_tools(fake, cand, "14:00", "14:30", job)
    assert text == "Zoom created and invite sent."
    assert verified and verified["final_decision"] == "selected"
    assert len(OUTBOX) == 1 and OUTBOX[0]["to"] == "aarav@example.com" and OUTBOX[0]["decision"] == "selected"
    assert "14:00" in OUTBOX[0]["body"] and "https://zoom.example/j/" in OUTBOX[0]["body"]

    # the AI can only write the message. It cannot choose the address
    assert [t.name for t in fake.tools] == ["create_zoom_meeting", "send_candidate_email"]
    assert list(fake.tools[1].args) == ["message"]

    def email_call(call_id):
        return AIMessage(content="", tool_calls=[{"name": "send_candidate_email", "args": {"message": "Hi"}, "id": call_id}])

    # no meeting yet means no invite, and a second email is refused
    OUTBOX.clear()
    _, verified = _run_candidate_with_tools(ScriptedLLM([email_call("3"), AIMessage(content="Done")]), cand, "14:00", "14:30", job)
    assert verified is None and OUTBOX == []
    rejected = {**cand, "final_decision": "rejected"}
    twice = ScriptedLLM([email_call("4"), email_call("5"), AIMessage(content="Done")])
    _, verified = _run_candidate_with_tools(twice, rejected, "", "", job)
    assert verified and len(OUTBOX) == 1 and "zoom" not in OUTBOX[0]["body"]

    # a rejected candidate's agent has no Zoom tool at all
    assert [t.name for t in twice.tools] == ["send_candidate_email"]

    # a model that never calls the email tool must be detectable
    lazy = ScriptedLLM([AIMessage(content="All done!")])
    _, verified = _run_candidate_with_tools(lazy, cand, "14:00", "14:30", job)
    assert verified is None

    # a model that calls a tool that does not exist must not crash the loop
    wrong = ScriptedLLM([AIMessage(content="", tool_calls=[{"name": "delete_everything", "args": {}, "id": "9"}]),
                         AIMessage(content="ok")])
    _run_candidate_with_tools(wrong, cand, "14:00", "14:30", job)
    print("Offline test OK")

    if "--live" in sys.argv:
        from common.llm import get_llm

        OUTBOX.clear()
        text, verified = _run_candidate_with_tools(get_llm(), cand, "14:00", "14:30", job)
        print("Agent said:", text)
        print("Outbox:", OUTBOX)
        assert verified is not None, "the model never called send_candidate_email"
        assert len(OUTBOX) == 1, "the email tool must run exactly once"
    print("\nStep 07 OK")
