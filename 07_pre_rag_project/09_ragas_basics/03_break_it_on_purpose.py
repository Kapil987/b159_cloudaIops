"""
Exercise 3: prove the metrics actually catch bad answers.

If a metric can't tell the difference between a good answer and a
deliberately bad one, it's not measuring what you think it is. This
exercise builds that trust before you rely on RAGAS for anything real.

Run:
    python 03_break_it_on_purpose.py
"""
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness

# Reuse your build_judge_llm() from exercise 1/2 -- copy it here or
# import it if you restructure these into a shared helper module.


def build_judge_llm():
    raise NotImplementedError


def main():
    judge_llm = build_judge_llm()

    dataset = Dataset.from_dict(
        {
            "question": [
                "What is the return policy?",
                "What is the return policy?",
            ],
            # TODO: make "answer" for the FIRST row faithful to the
            # context, and the SECOND row deliberately UNFAITHFUL --
            # e.g. state a return window the context never mentions.
            "answer": [
                "TODO: faithful answer",
                "TODO: unfaithful answer that contradicts the context",
            ],
            "contexts": [
                ["Our return policy allows returns within 30 days of purchase for a full refund."],
                ["Our return policy allows returns within 30 days of purchase for a full refund."],
            ],
            "ground_truth": [
                "Returns are accepted within 30 days for a full refund.",
                "Returns are accepted within 30 days for a full refund.",
            ],
        }
    )

    # TODO: evaluate() with faithfulness only, print per-sample scores.
    # The faithful row should score noticeably higher than the
    # unfaithful one. If it doesn't, something's wrong with your setup
    # (wrong context wired to wrong answer is the most common mistake).
    result = None
    print(result)


if __name__ == "__main__":
    main()


# --- Reflection questions ---
# 1. How big a gap between the two scores would make you trust this
#    metric? What if both scored ~0.9 despite one being clearly wrong
#    -- would you keep using it, tune the prompt, or switch judge
#    models?
# 2. This test used an OBVIOUS contradiction. Real hallucinations are
#    often subtler (a plausible-sounding detail the context never
#    said). Do you expect faithfulness to catch subtle cases as
#    reliably as this obvious one? Why or why not?
