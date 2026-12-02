"""Reproduce the paired bootstrap and the controlled follow_links trace in REPORT.md."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from random import Random
from statistics import mean
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def paired_bootstrap(report: Path, seed: int = 17, draws: int = 1000) -> dict:
    """Read the tracked per-question score table and resample shared question indices."""
    _, table = report.read_text(encoding="utf-8").split("## Per-question scores\n", 1)
    records = [line.strip().strip("|").split("|") for line in table.splitlines() if line.startswith("|")]
    columns = [value.strip() for value in records[0]]
    scores = [[value.strip() for value in row] for row in records[2:]]
    if not scores or len({row[0] for row in scores}) != len(scores):
        raise ValueError("The score table must contain one row per question.")
    rng = Random(seed)
    samples = [rng.choices(range(len(scores)), k=len(scores)) for _ in range(draws)]

    def percentile(values: list[float], probability: float) -> float:
        position = (len(values) - 1) * probability
        lower = int(position)
        return values[lower] + (values[min(lower + 1, len(values) - 1)] - values[lower]) * (position - lower)

    results = {}
    flat = columns.index("flat")
    for system in ("graph", "wiki"):
        other = columns.index(system)
        differences = [float(row[flat]) - float(row[other]) for row in scores]
        estimates = sorted(mean(differences[i] for i in sample) for sample in samples)
        results[f"flat - {system}"] = {
            "difference_pp": round(100 * mean(differences), 3),
            "ci95_pp": [round(100 * percentile(estimates, p), 3) for p in (0.025, 0.975)],
        }
    return results


def controlled_follow_links() -> dict:
    """Force the first q09 action and let the normal judge handle later steps."""
    from kb import agentic_rag, benchmark

    question = next(q["question"] for q in benchmark.load_questions() if q["id"] == "q09")
    original_judge = agentic_rag.judge

    def first_link(question, evidence, history):
        if history:
            return original_judge(question, evidence, history)
        return {
            "sufficient": False,
            "missing": "Đối chiếu trang liên kết (thử nghiệm có kiểm soát)",
            "action": "follow_links",
            "arg": "graph-nexus-basics-map-mode",
        }

    with patch.object(agentic_rag, "judge", first_link):
        result = agentic_rag.answer(question)
    return {"id": "q09", "controlled": True, "trace": result["trace"], "answer": result["answer"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--follow-links", action="store_true", help="run the controlled q09 trace with the configured LLM")
    args = parser.parse_args()
    result = controlled_follow_links() if args.follow_links else paired_bootstrap(ROOT / "out" / "benchmark.md")
    print(json.dumps(result, indent=2))
