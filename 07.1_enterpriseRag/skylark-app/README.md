# Skylark Air document assistant: the full app

Based on `39_selfRAG_UI/09_capstone_live_ui`, changed for this class.

## Start

```bash
cp .env.example .env      # fill in the values marked REQUIRED
docker compose up -d --build
```

| What | URL |
|---|---|
| The app | http://localhost:8501 |
| API health | http://localhost:8000/health |
| Traces | https://smith.langchain.com |

To switch models, change `MODEL_FAMILY` to `nova` or `claude` in `.env`, then run `docker compose up -d`.

## Set up once

1. **Auth0:** create the roles `staff` and `manager` and give them to two test users. A user with no role is a passenger. Your Action must add the claim `https://skylark-air/roles`. Add the app's address to Allowed Callback URLs, Allowed Logout URLs and Allowed Web Origins.
2. **S3:** create a private bucket and put its name in `.env`.
3. **Bedrock Guardrail:** create one with content filters, prompt attack and contextual grounding. Put its ID in `.env`.
4. **LangSmith:** put your API key in `.env`.

## On EC2

- Give the instance an IAM role instead of copying AWS keys. In `docker-compose.yml`, remove the `~/.aws` lines.
- Set the instance metadata hop limit to 2, otherwise containers can't use the IAM role.
- Open only ports 8501 and 8000, and only to your own IP address.

## What changed from the original

| Change | Why |
|---|---|
| Roles are `staff` and `manager` | Airline project |
| Roles come from a signed token | The browser could claim any role |
| "Skip approval" is gone | Anyone could skip the manager |
| LangSmith replaces Langfuse | One tracing tool, and seven fewer containers |
| Embeddings are sent 10 at a time | A document with more than 20 chunks waited forever |
| Unfinished uploads are retried 3 times | A crashed worker lost the file |
| Databases have no public ports | Nobody outside needs them |

## Test without Docker or AWS

```bash
cd backend
uv run --extra api --extra worker --with pytest --with fakeredis python -m pytest -q
```
