"""Run the agent over golden_set.yaml and score it with Ragas.

Usage: python -m eval.ragas_eval
"""
from pathlib import Path

import yaml
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import answer_relevancy, context_precision, context_recall, faithfulness

from agent.graph import ask

GOLDEN_SET_PATH = Path(__file__).parent / "golden_set.yaml"


def build_eval_dataset() -> Dataset:
    golden = yaml.safe_load(GOLDEN_SET_PATH.read_text())

    rows = {"question": [], "answer": [], "contexts": [], "ground_truth": []}
    for item in golden:
        result = ask(item["question"])
        rows["question"].append(item["question"])
        rows["answer"].append(result["answer"])
        rows["contexts"].append([c["text"] for c in result["context_chunks"]])
        rows["ground_truth"].append(item["ground_truth"])

    return Dataset.from_dict(rows)


def main():
    dataset = build_eval_dataset()
    result = evaluate(
        dataset,
        metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
    )
    print(result)


if __name__ == "__main__":
    main()
