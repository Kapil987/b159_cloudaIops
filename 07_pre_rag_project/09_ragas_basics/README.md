# RAGAS Basics

## What it is

[RAGAS](https://docs.ragas.io/) scores a RAG pipeline's answers against a "golden dataset" (question + reference answer + retrieved context), using an LLM as the judge for metrics like `faithfulness`, `answer_relevancy`, `context_precision`, and `context_recall`.

## Why this project uses it (vs. the alternative: eyeballing answers)

You could just read your RAG chatbot's answers and decide "that looks right." That works for 5 questions. It falls apart once you change a prompt, swap a model, or add reranking — you have no repeatable way to tell if a change made things better or worse across dozens of questions, and no way to catch a regression before a user does. RAGAS turns "does this feel right" into a number you can compare run over run.

**Trade-off**: the judge itself is an LLM, so scores have noise and cost real tokens per run — a golden dataset of 50 questions × 4 metrics is 200 judge calls, not free and not perfectly deterministic. It's a proxy for quality, not ground truth.

## What `38_rag_selfhosted_stack` actually does

`evals/run_ragas_eval.py`: the judge LLM is a Groq-backed `ChatOpenAI` wrapped in RAGAS's `LangchainLLMWrapper` (avoids needing an `OPENAI_API_KEY` RAGAS would otherwise default to). `answer_relevancy` additionally needs an **embeddings** model (to compare a judge-generated hypothetical question against the real one) — Groq has no embeddings API, so a local `sentence-transformers/all-MiniLM-L6-v2` model is wrapped in `LangchainEmbeddingsWrapper` instead. The golden dataset (`evals/golden_dataset.json`) holds `question`/`reference`/`relevant_contexts` per sample; a live run fills in `actual_response`/`actual_contexts` by calling the real `/query` endpoint. `RunConfig(max_workers=...)` throttles concurrency so Groq's free-tier rate limit doesn't 429 the whole run.

## Skills these exercises build

- Understanding what each of the four core metrics actually measures (and which ones need an embeddings model vs. just an LLM judge)
- Wrapping a non-OpenAI chat model (Groq) for a framework that defaults to expecting OpenAI
- Structuring a golden dataset with a clear reference-vs-actual distinction
- Reading a metric score critically instead of treating it as ground truth

## Setup

```bash
uv sync   # shared environment, see ../README.md
```

Get a free Groq key at [console.groq.com/keys](https://console.groq.com/keys) and set it:

```bash
export GROQ_API_KEY=your_key_here
```

## Exercises

Work through them in order — each builds on the last.

1. **`01_first_ragas_score.py`** — score ONE hand-written sample with `faithfulness` only (no embeddings needed), see the raw number.
2. **`02_all_four_metrics.py`** — add `answer_relevancy`/`context_precision`/`context_recall`, wire up the local embeddings model, score a tiny 3-sample golden dataset.
3. **`03_break_it_on_purpose.py`** — feed in a deliberately unfaithful answer (contradicts the context) and a deliberately irrelevant one, and confirm the scores actually catch it. This is the "does this tool even work" check.
4. **`04_golden_dataset_design.py`** — build your own 5-question golden dataset from scratch for a tiny fake knowledge base, run all four metrics, and interpret which questions score low and why.

Solutions are in `SOLUTIONS.md`.
