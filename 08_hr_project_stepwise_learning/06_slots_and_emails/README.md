# Step 06 - Interview slots and email text

**Builds toward** (in `10_hr_agent_agentcore`): agent/main.py -> contact (the slots) and agent/step4_hr_agent.py -> send_message (the email text)
**Needs:** Nothing. Emails are a dry run.

## Problem to solve
Selected candidates need an interview time and a message. If all of them get "14:00" they clash. Rejected ones still deserve a polite email.

- **In:** window `14:00 to 18:00`, 3 selected candidates
- **Out:** slots `14:00-14:30`, `14:30-15:00`, `15:00-15:30`, an invite email for each, a rejection email for the rest
- **Trap:** a 9th selected candidate does not fit in a 4-hour window. That must be an error, not an invented slot after 18:00.

## TODO
Open `06_slots_and_emails.py`, search for `TODO`, fill each one in order.

- [ ] `interview_date_ist`: today (IST) plus the offset
- [ ] `allocate_slot_for_selected_candidate`: one 30-minute slot per selected candidate inside the HR window
- [ ] `build_email`: invite for selected, polite rejection for the rest
- [ ] `send_email_dynamic`: dry run when `BREVO_API_KEY` is missing

## Run
```bash
cd 06_slots_and_emails
uv run python 06_slots_and_emails.py
```

The file ends with a self-check. Step is done when it prints `Step 06 OK`.

## How it works
```mermaid
flowchart TD
    W["HR window 14:00 to 18:00"] --> A["allocate_slot_for_selected_candidate(index)"]
    A -->|"index 0"| S0["14:00 to 14:30"]
    A -->|"index 1"| S1["14:30 to 15:00"]
    A -->|"index 8"| ERR["RuntimeError: window too short"]
    S0 --> B["build_email(candidate, job_spec, slot)"]
    B --> C{"final_decision"}
    C -- selected --> I["Interview Invitation + date + Zoom link"]
    C -- other --> J["Application Update (regret)"]
    I --> D["send_email_dynamic"]
    J --> D
    D --> K{"BREVO_API_KEY set?"}
    K -- no --> L["dry_run result"]
    K -- yes --> M["real send (step 10)"]
```
Only selected candidates use up a slot, and the index counts selected candidates only. Rejected candidates never shift anyone's time.

## Think about
1. The date is computed in IST on the server. What goes wrong if you use the server's local timezone?
2. Why is a dry-run fallback better than raising an error when the key is missing?

Stuck? The reference code is in `../solutions/06_slots_and_emails.py`. Try for 15 minutes first.
