"""
Ask every ground truth question and let RAGAS mark the answers.

    uv run evaluate.py step2                    save the scores as step2
    uv run evaluate.py step2 --only Q03 Q13     try two questions, nothing is saved
    uv run evaluate.py compare                  all saved scores side by side

With LANGSMITH_API_KEY in .env, each run is also saved as a LangSmith experiment.
"""
import argparse
import asyncio
import json
import os
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

warnings.filterwarnings("ignore", category=DeprecationWarning)

from langchain_aws import BedrockEmbeddings, ChatBedrockConverse
from ragas.dataset_schema import SingleTurnSample
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.llms import LangchainLLMWrapper
from ragas.run_config import RunConfig
from ragas.metrics import AnswerRelevancy, ContextPrecision, ContextRecall, Faithfulness

from app.graph import ask
from app.models import CHAT_MODEL, EMBEDDING_MODEL, JUDGE_MODEL, REGION, RETRY
from app.search import index

FOLDER = Path("evaluation")
RESULTS = FOLDER / "results"
DATASET = "skylark-ground-truth"
WORKERS = int(os.getenv("EVAL_WORKERS", "4"))
METRICS = ["faithfulness", "answer_relevancy", "context_precision", "context_recall"]


def finished(response) -> bool:
    """RAGAS doesn't know Bedrock's stop reasons, so we tell it when an answer was cut off."""
    return all(g.message.response_metadata.get("stopReason") != "max_tokens" for gs in response.generations for g in gs)


judge = LangchainLLMWrapper(
    ChatBedrockConverse(model=JUDGE_MODEL, region_name=REGION, temperature=0, max_tokens=4000, config=RETRY),
    is_finished_parser=finished,
    run_config=RunConfig(max_retries=3, max_wait=10),  # the default can wait for minutes without a word
)
judge_embeddings = LangchainEmbeddingsWrapper(BedrockEmbeddings(model_id=EMBEDDING_MODEL, region_name=REGION, config=RETRY))


def ragas_scores(question: str, truth: str, answer: str, contexts: list[str]) -> dict:
    sample = SingleTurnSample(user_input=question, reference=truth, response=answer, retrieved_contexts=contexts)
    metrics = [
        Faithfulness(llm=judge),
        AnswerRelevancy(llm=judge, embeddings=judge_embeddings),
        ContextPrecision(llm=judge),
        ContextRecall(llm=judge),
    ]

    async def run():
        return await asyncio.gather(*(m.single_turn_ascore(sample) for m in metrics), return_exceptions=True)

    scores = {}
    for name, score in zip(METRICS, asyncio.run(run())):
        if isinstance(score, Exception):
            print(f"!! {name} could not be scored for {question!r}: {type(score).__name__}")
        else:
            scores[name] = round(float(score), 2)
    return scores


def check(item: dict, output: dict) -> dict:
    """Refusal questions have a yes or no result. RAGAS is for the others."""
    if item["type"].startswith("must_refuse"):
        return {"refused": float(output["answer"].startswith("I don't know"))}
    return ragas_scores(item["question"], item["ground_truth"], output["answer"], output["contexts"])


def app(item: dict) -> dict:
    result = ask(item["question"], item["role"], user=f"test-{item['id']}")
    return {"answer": result["answer"], "contexts": [c["text"] for c in result["found"]]}


def run_local(items: list[dict]) -> list[dict]:
    def one(item):
        output = app(item)
        return {"id": item["id"], "answer": output["answer"], **check(item, output)}

    with ThreadPoolExecutor(WORKERS) as pool:
        return list(pool.map(one, items))


def langsmith_works() -> bool:
    from langsmith import Client

    if not os.getenv("LANGSMITH_API_KEY"):
        return False
    try:
        Client().has_dataset(dataset_name=DATASET)
        return True
    except Exception as error:
        print(f"LangSmith is not reachable, so this run is only saved here: {type(error).__name__}")
        return False


def run_langsmith(items: list[dict], version: str) -> list[dict]:
    from langsmith import Client

    client = Client()
    if not client.has_dataset(dataset_name=DATASET):
        client.create_dataset(DATASET, description="Skylark Air questions with correct answers")
        client.create_examples(
            dataset_name=DATASET,
            inputs=[{k: i[k] for k in ("id", "type", "role", "question")} for i in items_all()],
            outputs=[{"ground_truth": i["ground_truth"]} for i in items_all()],
        )
    wanted = {i["id"] for i in items}
    examples = [e for e in client.list_examples(dataset_name=DATASET) if e.inputs["id"] in wanted]

    def ragas(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
        scores = check({**inputs, **reference_outputs}, outputs)
        return {"results": [{"key": k, "score": v} for k, v in scores.items()]}

    experiment = client.evaluate(
        app, data=examples, evaluators=[ragas], experiment_prefix=version, max_concurrency=WORKERS,
        metadata={"version": version, "model": CHAT_MODEL, "judge": JUDGE_MODEL},
    )
    rows = [
        {
            "id": r["example"].inputs["id"],
            "answer": (r["run"].outputs or {}).get("answer", ""),
            **{s.key: s.score for s in r["evaluation_results"]["results"]},
        }
        for r in experiment
    ]
    return sorted(rows, key=lambda row: row["id"])


def items_all() -> list[dict]:
    lines = (FOLDER / "ground_truth.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def average(rows: list[dict], key: str) -> float | None:
    scores = [r[key] for r in rows if r.get(key) is not None and r[key] == r[key]]
    return round(sum(scores) / len(scores), 2) if scores else None


def compare() -> None:
    saved = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(RESULTS.glob("*.json"))}
    print(f"{'':20}" + "".join(f"{v:>9}" for v in saved))
    for key in METRICS + ["refused"]:
        print(f"{key:20}" + "".join(f"{str(average(rows, key)):>9}" for rows in saved.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("version", help="a name for this run, or compare")
    parser.add_argument("--only", nargs="+", metavar="ID")
    args = parser.parse_args()

    if args.version == "compare":
        compare()
        raise SystemExit

    items = [i for i in items_all() if not args.only or i["id"] in args.only]
    if len(index()[0]) < 20:  # also builds the index once, before the parallel questions start
        raise SystemExit("Some documents are missing. Load them with docs.py and worker.py first.")
    print(f"answers: {CHAT_MODEL}   judge: {JUDGE_MODEL}")
    rows = run_langsmith(items, args.version) if langsmith_works() else run_local(items)

    for row in rows:
        scores = "  ".join(f"{k}={row[k]}" for k in METRICS + ["refused"] if k in row)
        print(f"{row['id']}  {scores}\n     {' '.join(row['answer'].split())[:110]}")
    if not args.only:  # a partial run must not replace the full scores
        RESULTS.mkdir(exist_ok=True)
        (RESULTS / f"{args.version}.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
        compare()
