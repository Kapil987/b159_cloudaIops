# Step 10 - Real Brevo, Zoom and tracing

**Builds toward** (in `10_hr_agent_agentcore`): agent/step3_zoom_and_email.py and agent/settings.py
**Needs:** Optional keys: Brevo, Zoom Server-to-Server OAuth, LangSmith. Ask your trainer for the page "Setup C", which explains how to get them.

## Problem to solve
Until now emails were dry runs and Zoom links were fake. The real system must send real mail and create real meetings, but a missing key or a provider outage must not break a whole batch.

- **In:** a candidate, a subject, a body, and (optionally) real Brevo and Zoom credentials
- **Out:** a real email and a real Zoom link when keys exist. A labelled dry-run or mock when they do not.
- **Trap:** one bad email address among 20. The function must return `sent: false` with a reason, not raise and stop the other 19.

## TODO
Open `10_real_integrations.py`, search for `TODO`, fill each one in order.

- [ ] Read `pick_receiver` (ready-made). It decides who gets the email
- [ ] `send_email_dynamic`: dry run without a receiver, real Brevo call with one, never raise
- [ ] `get_zoom_token_dynamic` and `create_zoom_meeting_dynamic` with a mock fallback
- [ ] `enable_langsmith_defaults`: tracing only when a key exists
- [ ] Send ONE real email to yourself with `--live --to you@mail.com`
- [ ] Final: open the real project and tick off every file you can now explain (checklist in the root README)

## Run
```bash
cd 10_real_integrations
uv run python 10_real_integrations.py
uv run python 10_real_integrations.py --live --to you@mail.com
```

The file ends with a self-check. Step is done when it prints `Step 10 OK`.

## How it works
```mermaid
flowchart TD
    A["send_email_dynamic"] --> B{"pick_receiver"}
    B -- "no key, or both settings empty" --> C["dry_run result"]
    B -- "DEMO_EMAIL set: only that address" --> D["POST api.brevo.com"]
    B -- "SEND_TO_CANDIDATES=true: the candidate" --> D
    D -->|2xx| E["sent: true"]
    D -->|error / exception| F["sent: false + reason"]
    G["create_zoom_meeting_dynamic"] --> H{"Zoom credentials?"}
    H -- no --> I["mock link, source: mock"]
    H -- yes --> J["token -> POST /users/me/meetings"] --> K["real join_url"]
```
`SEND_TO_CANDIDATES` is a switch, not a list of addresses. A Brevo key alone sends nothing, so nobody gets a real email by accident.

Every integration returns a dict with `sent` or `source`, so the rest of the system (and the UI table) can show what really happened. A mock result is labelled as a mock, not hidden.

## Think about
1. One bad email address must not stop a batch of 20. Where in this step is that guaranteed?
2. Why should the UI show `dry_run: true` instead of just 'sent'?

Stuck? The reference code is in `../solutions/10_real_integrations.py`. Try for 15 minutes first.
