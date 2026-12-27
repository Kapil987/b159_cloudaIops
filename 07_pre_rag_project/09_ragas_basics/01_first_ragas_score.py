"""
Exercise 1: score ONE sample with faithfulness only.

faithfulness checks whether the answer is actually supported by the
retrieved context — no embeddings model needed for this one metric,
just an LLM judge. Good first exercise since it's the cheapest/fastest
metric to get working end to end.

Run:
    python 01_first_ragas_score.py
"""
import os

from datasets import Dataset
from langchain_openai import ChatOpenAI
from ragas import evaluate
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import faithfulness

GROQ_BASE_URL = "https://api.groq.com/openai/v1"


def build_judge_llm():
    # TODO: construct a ChatOpenAI pointed at Groq's base_url, using
    # os.environ["GROQ_API_KEY"] and model="openai/gpt-oss-20b",
    # then wrap it in LangchainLLMWrapper and return it.
    raise NotImplementedError


def main():
    judge_llm = build_judge_llm()

    # One hand-written sample: a faithful answer, fully supported by context.
    dataset = Dataset.from_dict(
        {
            "question": ["What is the return policy?"],
            "answer": ["Items can be returned within 30 days of purchase for a full refund."],
            "contexts": [["Our return policy allows returns within 30 days of purchase for a full refund."]],
            "ground_truth": ["Returns are accepted within 30 days for a full refund."],
        }
    )

    # TODO: call evaluate(dataset, metrics=[faithfulness], llm=judge_llm)
    # and print the result.
    result = None
    print(result)


if __name__ == "__main__":
    main()


# --- Reflection questions ---
# 1. faithfulness only needs an LLM judge, not an embeddings model --
#    which of the other three metrics (answer_relevancy,
#    context_precision, context_recall) do you think ALSO only needs
#    an LLM, and which needs something more? Guess before reading
#    exercise 2.
# 2. The judge model itself could be wrong. What would make you trust
#    a faithfulness score of 0.85 -- would you want to see the judge's
#    actual reasoning, or is the number alone enough to act on?
