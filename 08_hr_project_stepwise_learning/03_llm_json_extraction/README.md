# Step 03 - Ask an LLM for strict JSON and survive messy replies

**Builds toward** (in `10_hr_agent_agentcore`): agent/step1_read_pdf.py -> read_document
**Needs:** Free `GROQ_API_KEY` in `.env` for the live part. The parser tests are offline.

## Problem to solve
The PDF text is messy prose. The scoring code from step 01 needs structured data (`name`, `email`, `skills`...). We ask an LLM to convert one into the other.

- **In:** resume text such as "Aarav Kapoor, aarav@example.com, 5 years, Python, Docker..."
- **Out:** `{"name": "Aarav Kapoor", "email": "aarav@example.com", "skills": [...], ...}`
- **Trap:** the model replies "Sure! Here is the JSON: ```json {...} ```". `json.loads` crashes on that, so the parser must cope.

## TODO
Open `03_llm_json_extraction.py`, search for `TODO`, fill each one in order.

- [ ] `_parse_json_or_fail`: three fallbacks (plain, fenced, first `{` to last `}`)
- [ ] `build_user_prompt`: schema + text
- [ ] `extract_json`: one LLM call, then parse
- [ ] Run live and read the JSON it gives for the JD and one resume

## Run
```bash
cd 03_llm_json_extraction
uv run python 03_llm_json_extraction.py
```

The file ends with a self-check. Step is done when it prints `Step 03 OK`.

## How it works
```mermaid
sequenceDiagram
    participant Code
    participant LLM
    Code->>Code: build_user_prompt(schema, pdf_text)
    Code->>LLM: system + user message
    LLM-->>Code: text (maybe with ```json fences or chatty words)
    Code->>Code: _parse_json_or_fail(text)
    alt plain JSON
        Code->>Code: json.loads
    else fenced block
        Code->>Code: regex the fenced part
    else extra words around it
        Code->>Code: slice first "{" to last "}"
    end
    Code-->>Code: dict (or ValueError)
```
The real project uses Amazon Bedrock and `with_structured_output(Resume)`. That one line sends the schema and parses the answer, which is what you write by hand here. Groq is just an easier key to get.

## Think about
1. The parser raises instead of returning `{}` when nothing parses. Why is failing loudly better in a pipeline?
2. What does `temperature=0` change, and what does it not guarantee?

Stuck? The reference code is in `../solutions/03_llm_json_extraction.py`. Try for 15 minutes first.
