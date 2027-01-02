# Step 04 - Clean the skills and build the payload

**Builds toward** (in `10_hr_agent_agentcore`): agent/main.py -> screen
**Needs:** Nothing for the offline test. `--live` needs the Groq key.

## Problem to solve
Step 03 gives one JSON per document, but the model's skills list is untidy and 50 resumes one by one is slow. We need one clean payload for the whole job.

- **In:** JD text and a list of resume texts
- **Out:** `{"job_spec": {...}, "candidates_input": [...]}` with clean skills, in the same order as the resumes
- **Trap:** the model returns headings as skills, for example `"Cloud Platforms (AWS): Amazon SageMaker, AWS Lambda"` or `"MLOps & DevOps"`. These must become `amazon sagemaker`, `aws lambda`, and the heading must disappear.

## TODO
Open `04_pdf_to_payload.py`, search for `TODO`, fill each one in order.

- [ ] `normalize_skills`: turn messy lines like `Cloud Platforms (AWS): Amazon SageMaker, AWS Lambda` into atomic skills
- [ ] `build_payload`: JD once, resumes in parallel (max 5), keep order
- [ ] Run with `--live` and open the generated `payload.json`

## Run
```bash
cd 04_pdf_to_payload
uv run python 04_pdf_to_payload.py          # offline
uv run python 04_pdf_to_payload.py --live   # real PDFs + Groq
```

The file ends with a self-check. Step is done when it prints `Step 04 OK`.

## How it works
```mermaid
flowchart TD
    JD["JD text"] --> L1["ask_llm('jd', text)"]
    L1 --> JS["job_spec"]
    R["resume texts"] --> SEM{"Semaphore(5)<br/>max 5 at a time"}
    SEM --> L2["ask_llm('resume', text)"]
    L2 --> N["normalize_skills(skills)"]
    N --> C["candidates_input (same order)"]
    JS --> P["payload"]
    C --> P
```
`ask_llm` is passed in, so the test uses a fake function and the live run passes `extract_with_groq`. The real project also reads at most 5 resumes at the same time, with a thread pool (`max_workers=5`). It has no `normalize_skills`, because its form asks the model for one skill per item. `asyncio.to_thread` is needed because the LLM client is blocking and would otherwise freeze the event loop.

## Think about
1. Why do skills need cleaning when the prompt already says 'atomic skills only'?
2. What happens to the total time if the semaphore is 1? If it is 50?

Stuck? The reference code is in `../solutions/04_pdf_to_payload.py`. Try for 15 minutes first.
