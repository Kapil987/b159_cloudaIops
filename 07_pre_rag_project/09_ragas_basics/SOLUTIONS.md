# Solutions — RAGAS Basics

## 01_first_ragas_score.py

```python
def build_judge_llm():
    chat = ChatOpenAI(
        base_url=GROQ_BASE_URL,
        api_key=os.environ["GROQ_API_KEY"],
        model="openai/gpt-oss-20b",
    )
    return LangchainLLMWrapper(chat)
```

```python
result = evaluate(dataset, metrics=[faithfulness], llm=judge_llm)
```

## 02_all_four_metrics.py

```python
def build_judge_embeddings():
    hf_embeddings = HuggingFaceEmbeddings(model_name=LOCAL_EMBEDDING_MODEL)
    return LangchainEmbeddingsWrapper(embeddings=hf_embeddings)
```

```python
result = evaluate(
    dataset,
    metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
    llm=judge_llm,
    embeddings=judge_embeddings,
)
print(result.to_pandas())
```

Only `answer_relevancy` needs the embeddings model — it compares a
judge-generated hypothetical question against the real question via
cosine similarity. `faithfulness`, `context_precision`, and
`context_recall` are pure LLM-judge metrics.

`context_precision` penalizes *irrelevant* context making it into the
retrieved set (signal-to-noise of retrieval). `context_recall`
penalizes *missing* context — reference facts that should have been
retrieved but weren't.

## 03_break_it_on_purpose.py

```python
"answer": [
    "Items can be returned within 30 days of purchase for a full refund.",
    "Items can be returned within 90 days of purchase for store credit only.",
],
```

The second answer states a return window (90 days) and refund type
(store credit) the context never says — a clean contradiction.
`faithfulness` should score the second row noticeably lower (often
close to 0, vs close to 1 for the first).

## 04_golden_dataset_design.py

There's no single correct dataset here — the exercise is the design
process. A reasonable example:

```python
questions = [
    "What are the office hours?",
    "Do new employees get a laptop?",
    "How long do I have to submit an expense report?",
    "Where can visitors park?",
    "Can I submit an expense report after a month?",  # deliberately wrong answer below
]
answers = [
    "The office is open 9am-6pm on weekdays, closed on public holidays.",
    "Yes, new hires receive a laptop plus a $50 peripherals budget.",
    "Expense reports must be submitted within 14 days.",
    "Visitors park on level 1 of the garage.",
    "Yes, you can submit up to 60 days after the expense.",  # WRONG -- policy says 14 days
]
contexts = [
    [KNOWLEDGE_BASE[0]],
    [KNOWLEDGE_BASE[1]],
    [KNOWLEDGE_BASE[2]],
    [KNOWLEDGE_BASE[3]],
    [KNOWLEDGE_BASE[2]],
]
ground_truths = [
    "9am-6pm weekdays, closed public holidays.",
    "Yes, laptop plus $50 setup budget.",
    "Within 14 days of the expense.",
    "Level 1 of the parking garage.",
    "No — must be within 14 days, not 60.",
]
```

The 5th sample's `faithfulness` score should drop noticeably since the
answer directly contradicts the retrieved context's 14-day rule.
