# Step 07 - A tool-calling agent for one candidate

**Builds toward** (in `10_hr_agent_agentcore`): agent/step4_hr_agent.py -> contact_candidate
**Needs:** Offline test uses a scripted fake model. `--live` needs the Groq key.

## Problem to solve
Someone has to actually create the meeting and send the email. We let an LLM decide which tool to call, but our code runs the tools and checks what happened.

- **In:** one candidate (`selected`, 100%) and a slot
- **Out:** the agent calls `create_zoom_meeting`, then `send_candidate_email` exactly once, then gives a one-line summary
- **Trap:** a lazy model says "Done!" without calling the email tool. The result must show the email was never sent.
- **Rule:** the AI writes only the message. Our code adds the address, the time and the link. A rejected candidate's agent does not get the Zoom tool at all.

## TODO
Open `07_tool_calling_agent.py`, search for `TODO`, fill each one in order.

- [ ] `create_zoom_meeting` tool (mock), saves the meeting in `log`
- [ ] `send_candidate_email` tool (writes to `OUTBOX`), refuses a second email and an invite without a meeting
- [ ] The loop: invoke, run requested tools, feed `ToolMessage` back, stop when no more tool calls
- [ ] Run `--live` and check the outbox has exactly one email

## Run
```bash
cd 07_tool_calling_agent
uv run python 07_tool_calling_agent.py          # scripted fake model
uv run python 07_tool_calling_agent.py --live   # real Groq
```

The file ends with a self-check. Step is done when it prints `Step 07 OK`.

## How it works
```mermaid
sequenceDiagram
    participant Loop as _run_candidate_with_tools
    participant LLM as LLM (bind_tools)
    participant T as Tools
    Loop->>LLM: system + candidate prompt
    LLM-->>Loop: tool_calls: create_zoom_meeting
    Loop->>T: invoke(args)
    T-->>Loop: created (the link stays in log)
    Loop->>LLM: ToolMessage(result)
    LLM-->>Loop: tool_calls: send_candidate_email
    Loop->>T: invoke(args)
    T-->>Loop: send status (also saved in log)
    Loop->>LLM: ToolMessage(result)
    LLM-->>Loop: plain text summary (no tool calls)
    Loop-->>Loop: return summary + log[email]
```
The model only asks. Your code runs the tools. The result comes from `log`, which only our tools write, not from what the model says it did. If `log` has no email, the real project reports "The email was not sent", so a lazy model cannot claim it was.

The real project uses LangGraph for this loop. You write it by hand here, so you know what LangGraph does for you.

## Think about
1. Why is the loop capped at 4 iterations?
2. Why does `send_candidate_email` have no input for the address?
3. The model calls a tool that does not exist. What does your loop do, and why must it not crash?

Stuck? The reference code is in `../solutions/07_tool_calling_agent.py`. Try for 15 minutes first.
