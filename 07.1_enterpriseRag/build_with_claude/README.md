# Build the app with Claude, step by step

| Folder | What it is |
|---|---|
| `starter/` | The clean start: sample documents, `CLAUDE.md` and `app/models.py`. Never work in here |
| `live/` | Your class folder. You make it with `cp -r starter live` and open Claude Code in it |
| `saved/docs` | Ready thoughts, PRD, architecture and build plan |
| `saved/step1` to `saved/step9` | The code after each step. Copy it into `live/` to run it, because the documents and `app/models.py` come from `starter/`. Step 8 has no code, it only compares scores |

The prompts are in `../prompts.md`.

## Before class

```bash
cp -r starter live
```

The step code reads `07.1_enterpriseRag/.env`, so you don't need another copy. Docker is not needed.

From step 7 on, you also need a Bedrock guardrail. Create it once and put its ID in `BEDROCK_GUARDRAIL_ID` in that `.env`.

## If a step goes wrong in class

Run this in `live/`, with the number of the step:

```bash
cp -r ../saved/step3/. .
```

## What each step adds

| Step | New or changed files |
|---|---|
| 1 | `app/ingest.py`, `app/search.py`, `app/answer.py`, `ask.py` |
| 2 | `evaluate.py`, `evaluation/ground_truth.jsonl` |
| 3 | `app/search.py` |
| 4 | `app/access.py`, filter in `app/search.py` |
| 5 | `app/store.py`, `app/documents.py`, `docs.py`, `worker.py` |
| 6 | `app/memory.py`, `app/graph.py` |
| 7 | `app/guardrails.py` (Bedrock Guardrails), two checks in `app/graph.py` |
| 9 | `api.py`, `page.html` |

## From here to the full app

| Here | In `full_app` | Why change it |
|---|---|---|
| `app/models.py` | Bifrost gateway | One place for models, limits and keys |
| Qdrant in memory | Qdrant server | Keeps the data, shared by many servers |
| BM25 in Python | Postgres full-text search | Works with many documents |
| SQLite documents | Postgres and S3 | Many users at the same time, big files |
| SQLite jobs | Redis Streams | Many workers |
| `--role` typed by hand | Auth0 login and a signed token | Nobody can pick their own role |
| `app/memory.py` | Redis and Zep | Long-term memory |
| `app/guardrails.py` | Same Bedrock guardrail | Nothing to change |
| `page.html` | Full page with uploads and feedback | Ready for real users |

## Good to know

- In step 9 the page lets you pick a role. It is a demo on your own computer, so don't put it on the internet.
- A guardrail can also make mistakes. If it blocks correct answers, lower its grounding and relevance numbers a little and test again.
- The saved step 7 scores were measured before we moved to Bedrock Guardrails. Run `uv run evaluate.py step7` again after you create the guardrail.
