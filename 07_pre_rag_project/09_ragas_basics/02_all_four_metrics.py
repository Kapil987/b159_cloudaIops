"""
Exercise 2: all four core metrics on a tiny 3-sample golden dataset.

answer_relevancy needs a SEPARATE embeddings model (it compares a
judge-generated hypothetical question against the real question via
cosine similarity) -- Groq has no embeddings API, so we use a small
local sentence-transformers model instead.

Run:
    python 02_all_four_metrics.py
"""
import os

from datasets import Dataset
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI
from ragas import evaluate
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import answer_relevancy, context_precision, context_recall, faithfulness

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
LOCAL_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def build_judge_llm():
    # TODO: same as exercise 1.
    raise NotImplementedError


def build_judge_embeddings():
    # TODO: construct HuggingFaceEmbeddings(model_name=LOCAL_EMBEDDING_MODEL),
    # wrap it in LangchainEmbeddingsWrapper, and return it.
    raise NotImplementedError


GOLDEN_DATASET = {
    "question": [
        "How many vacation days do employees get?",
        "What is the office WiFi password?",
        "Can I expense a client dinner?",
    ],
    "answer": [
        "Employees get 20 vacation days per year.",
        "The password is 'Sunshine2024'.",
        "Yes, client dinners are reimbursable up to $100 per person.",
    ],
    "contexts": [
        ["Full-time employees receive 20 paid vacation days annually."],
        ["Guest WiFi password: Sunshine2024. Rotated every quarter."],
        ["Client entertainment expenses (meals, dinners) are reimbursable up to $100/person with a receipt."],
    ],
    "ground_truth": [
        "20 vacation days per year.",
        "Sunshine2024",
        "Yes, up to $100 per person with a receipt.",
    ],
}


def main():
    judge_llm = build_judge_llm()
    judge_embeddings = build_judge_embeddings()

    dataset = Dataset.from_dict(GOLDEN_DATASET)

    # TODO: call evaluate() with all four metrics: faithfulness,
    # answer_relevancy, context_precision, context_recall. Pass both
    # llm=judge_llm and embeddings=judge_embeddings.
    result = None
    print(result)

    # TODO: convert to a pandas DataFrame (result.to_pandas()) and
    # print per-sample scores, not just the aggregate.


if __name__ == "__main__":
    main()


# --- Reflection questions ---
# 1. Which metric(s) actually needed the embeddings model? Were you
#    right in your exercise-1 guess?
# 2. context_precision and context_recall sound similar. Based on the
#    scores you got, write in one sentence what each one is actually
#    penalizing -- precision penalizes what, recall penalizes what?
