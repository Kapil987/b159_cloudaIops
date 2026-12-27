"""
Exercise 4: design your own golden dataset from scratch.

This is the part that actually matters in a real project -- RAGAS
is just a scoring engine; the hard, valuable work is picking good
questions and honest reference answers.

Run:
    python 04_golden_dataset_design.py
"""
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import answer_relevancy, context_precision, context_recall, faithfulness

# A tiny fake knowledge base -- pretend this is what got chunked and
# embedded in a real RAG pipeline.
KNOWLEDGE_BASE = [
    "The office is open Monday-Friday, 9am-6pm. Closed on public holidays.",
    "New hires get a laptop and a $50 setup budget for peripherals.",
    "Expense reports must be submitted within 14 days of the expense.",
    "The parking garage requires a badge; visitor parking is on level 1.",
]


def main():
    # TODO: write 5 questions a real employee might ask about this
    # knowledge base. For each one:
    #   - question: the question text
    #   - answer: pretend this is what your RAG pipeline "answered"
    #     (you're simulating actual_response here -- make at least
    #     ONE of your 5 answers subtly wrong on purpose)
    #   - contexts: which KNOWLEDGE_BASE string(s) would a real
    #     retriever have returned for this question
    #   - ground_truth: the actually correct answer, written by you
    #     independent of whatever "answer" you wrote above
    questions = []
    answers = []
    contexts = []
    ground_truths = []

    dataset = Dataset.from_dict(
        {
            "question": questions,
            "answer": answers,
            "contexts": contexts,
            "ground_truth": ground_truths,
        }
    )

    judge_llm = None  # TODO: build this (reuse exercise 1/2's helper)
    judge_embeddings = None  # TODO: build this (reuse exercise 2's helper)

    # TODO: evaluate() with all four metrics, print a per-sample table.
    result = None
    print(result)


if __name__ == "__main__":
    main()


# --- Reflection questions ---
# 1. Did your deliberately-wrong answer actually score lower? On
#    which metric(s) specifically -- faithfulness, or something else?
#    If it didn't score lower, what does that tell you about how
#    subtle the error needs to be to matter?
# 2. Writing ground_truth independently from answer is annoying and
#    slow. What's the risk if you instead just copy the answer into
#    ground_truth to save time? What would that make every score
#    measure instead of what you actually want measured?
# 3. If you had to build a real golden dataset of 50 questions for a
#    production RAG system, where would the questions come from --
#    would you write them yourself, or is there a better source? What
#    are the tradeoffs of each?
