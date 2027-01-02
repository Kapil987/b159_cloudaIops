# Progress checklist

Tick as you go. A step counts as done only when its self-check prints `Step NN OK`.

- [ ] **01** skill scoring: `_normalize_skill`, `calc_match_percent`, `classify`, `prepare_scored_lists`
- [ ] **02** pdf to text: `extract_pdf_text`, `extract_pdf_file`, `looks_scanned`
- [ ] **03** LLM JSON: `_parse_json_or_fail`, `build_user_prompt`, `extract_json`; live run printed a JD and a resume
- [ ] **04** payload: `normalize_skills`, `build_payload`; `payload.json` created with `--live`
- [ ] **05** job API: create, status, result, `run_job`; tried it in `/docs`
- [ ] **06** slots and emails: date, slot allocation, `build_email`, dry-run send
- [ ] **07** agent: both tools, the loop; live run sent exactly one email to the outbox
- [ ] **08** one-shot and HITL: 4 endpoints; refuses while a decision is missing
- [ ] **09** UI: stage 1 upload and polling, stage 2 buttons, ran with `api_glue.py`; wrote 2 Dockerfiles + compose
- [ ] **10** integrations: Brevo, Zoom, tracing; one real email sent to yourself (optional)

## Read the real project and tick what you can now explain
- [ ] `agent/step2_score.py` (step 01)
- [ ] `agent/step1_read_pdf.py`: `pdf_to_text`, `read_document` (steps 02, 03)
- [ ] `agent/main.py`: `screen` (steps 04, 05) and `contact` (steps 06, 08)
- [ ] `agent/step4_hr_agent.py` (step 07)
- [ ] `app.py` and `Dockerfile` (steps 08, 09)
- [ ] `agent/step3_zoom_and_email.py` and `agent/settings.py` (step 10)
- [ ] `deploy.py` (new: how the agent gets to AgentCore)
- [ ] `README.md`: can you redraw the system diagram from memory?

## Stretch ideas
- [ ] Swap Groq for Bedrock in step 03 (`ChatBedrockConverse`)
- [ ] Add a `reason` field to `classify` explaining the decision
- [ ] Persist `HITL_RUNS` in a file or SQLite so a restart does not lose reviews
