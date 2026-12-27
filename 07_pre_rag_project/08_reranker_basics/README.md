# Reranker Basics

**Target project this builds toward**: [`38_rag_selfhosted_stack`](../../../38_rag_selfhosted_stack)
— specifically `app/retrieval/reranker.py`'s `rerank()` function, called
after `hybrid_search()` in the retrieval pipeline. Every exercise here
is a smaller, isolated version of a pattern that project actually runs
in production.

## What it is

A **reranker** is a second-pass model that re-scores a small pool of
already-retrieved candidates against the query, using a model that's
slower but more precise than the one used for initial retrieval. It
doesn't search the whole corpus — it only reorders (and often trims)
the candidates initial retrieval already handed it.

## Why bother reranking at all — what's wrong with raw vector-similarity order?

If initial vector search already returns "similar" documents, why add
another step? Two concrete problems with stopping at vector similarity
alone:

1. **Embedding similarity is a coarse, general-purpose signal.**
   Embedding models are trained to place *topically related* text
   nearby in vector space — they're not specifically trained to answer
   "does this passage actually answer THIS query." A document that
   shares a lot of vocabulary with the query can outscore a document
   that actually answers it, purely because of word overlap the
   embedding model weights heavily. This exercise set builds exactly
   that failure case by hand (see exercise 1): a keyword-stuffed but
   unhelpful document beats a genuinely relevant one on cosine
   similarity alone.
2. **Rerankers can look at the query and the full candidate text
   together (cross-encoding), instead of comparing two independently-
   computed vectors.** That joint view catches relevance signals a
   fixed embedding, computed without ever seeing the query, structurally
   cannot.

This is the classic **two-stage retrieval pattern**: stage 1 (vector
search) is fast and approximate — it's built to cheaply narrow millions
of chunks down to dozens of candidates. Stage 2 (reranking) is slower
and more precise — it's affordable specifically *because* it only ever
runs on that small candidate pool, never the whole corpus.

## Why `38_rag_selfhosted_stack` treats reranking as optional, not required

`app/retrieval/reranker.py` has a `RERANK_ENABLED` boolean with **no
class hierarchy** — just a plain if/else:

- **Off** (default): `rerank()` returns `results[:top_k]` unchanged,
  with `rerank_score=None` set on every result so downstream code can
  always check that field regardless of which branch ran.
- **On**: calls `boto3.client("bedrock-agent-runtime").rerank(...)`
  **directly** — NOT through the Bifrost gateway used for chat/
  embeddings, because Bedrock's rerank API isn't a chat/embeddings-
  shaped call and doesn't fit Bifrost's OpenAI-compatible proxy
  interface. The whole call is wrapped in `try`/`except` that falls
  back to the unranked top_k on ANY failure.

The design decision worth internalizing: **reranking is an optional
quality boost, never a hard dependency the pipeline can fail on.** A
broken reranker degrades answer quality (worse ordering); it should
never turn a working RAG pipeline into a broken one.

## Skills these exercises build

- The toggle-not-inheritance pattern: on/off behavior via a plain
  `if`/`else`, not a class hierarchy — appropriate when there are only
  two behaviors and neither needs its own state.
- Building/using a mock reranker (keyword-overlap scoring) as a stand-in
  for a real API, and seeing it change a wrong top-1 into a right one.
- Defensive fallback design: `try`/`except` around an *optional*
  enhancement, verified with a test that intentionally breaks the mock.
- (Stretch) the real `bedrock-agent-runtime.rerank()` boto3 call, called
  directly rather than through an OpenAI-compatible gateway.

## Setup

No external services needed for exercises 1-2 (the "reranker" is a
plain Python function). Exercise 3 (stretch) needs AWS credentials with
Bedrock rerank access — clearly marked optional.

```bash
uv sync   # shared environment, see ../README.md (boto3 is only needed for exercise 3)
```

## Exercises

Work through them in order — each builds on the last.

1. **`01_toggle_and_mock_rerank.py`** — implement `maybe_rerank(results,
   top_k, enabled)`: off slices unchanged, on calls a mocked
   keyword-overlap "rerank" function. Run it against a hand-crafted
   example where vector-similarity order is deliberately wrong (word
   overlap tricks a fake document into outranking the actually-relevant
   one) and watch the top-k set change between modes.
2. **`02_fallback_on_failure.py`** — wrap the rerank call in
   `try`/`except` so a reranker that raises an exception doesn't crash
   retrieval. Intentionally break the mock reranker and write a test
   confirming the pipeline still returns unranked results instead of
   crashing.
3. **`03_bedrock_rerank_stretch.py`** *(optional, needs AWS Bedrock
   access)* — the real `bedrock-agent-runtime.rerank()` call via boto3,
   mirroring `app/retrieval/reranker.py`'s `_bedrock_rerank()` almost
   exactly.

Solutions are in `SOLUTIONS.md`.
