"""Summarize multi-subtask dictionary experiment results by subtask count and method."""

from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

from score_predictions import extract_json_value, value_recall


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def subtask_key_coverage(parsed: Any, expected: dict[str, Any], subtask_count: int) -> float:
    if subtask_count == 1:
        return 1.0 if isinstance(parsed, (dict, list)) else 0.0
    if not isinstance(parsed, dict):
        return 0.0
    expected_keys = set(expected.keys())
    if not expected_keys:
        return 1.0
    return len(expected_keys & set(parsed.keys())) / len(expected_keys)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("data/processed/structured-extraction-subtasks.jsonl"),
    )
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    records = {row["id"]: row for row in read_jsonl(args.dataset)}
    runs = read_jsonl(args.runs)
    grouped: dict[tuple[int, str], list[dict[str, Any]]] = defaultdict(list)
    seen = set()
    for run in runs:
        rec = records[run["id"]]
        key = (run["method"], run["id"])
        if key in seen:
            raise ValueError(f"Duplicate result for method={run['method']}, id={run['id']}")
        seen.add(key)
        parsed, raw_dict, is_valid = extract_json_value(run.get("prediction"))
        k = rec["subtask_count"]
        grouped[(k, run["method"])].append(
            {
                **run,
                "raw_valid_json": float(raw_dict),
                "valid_json": float(is_valid),
                "valid_json_dict": float(isinstance(parsed, dict)),
                "exact_match": float(parsed == rec["expected"]),
                "value_recall": value_recall(parsed, rec["expected"]),
                "subtask_key_coverage": subtask_key_coverage(
                    parsed, rec["expected"], k
                ),
            }
        )

    summary = []
    for (k, method), rows in sorted(grouped.items()):
        baseline_rows = grouped.get((k, "rule_cleanup")) or grouped.get((k, "baseline"))
        base_in = (
            statistics.mean(r["input_tokens"] for r in baseline_rows)
            if baseline_rows
            else None
        )
        mean_in = statistics.mean(r["input_tokens"] for r in rows)
        summary.append(
            {
                "subtask_count": k,
                "method": method,
                "examples": len(rows),
                "mean_input_tokens": round(mean_in, 2),
                "mean_output_tokens": round(
                    statistics.mean(r["output_tokens"] for r in rows), 2
                ),
                "input_savings_vs_rule_cleanup_pct": (
                    round(100.0 * (base_in - mean_in) / base_in, 2)
                    if base_in
                    else None
                ),
                "mean_end_to_end_seconds": round(
                    statistics.mean(r["end_to_end_seconds"] for r in rows), 2
                ),
                "raw_valid_json": round(
                    statistics.mean(r["raw_valid_json"] for r in rows), 4
                ),
                "valid_json": round(
                    statistics.mean(r["valid_json"] for r in rows), 4
                ),
                "valid_json_dict": round(
                    statistics.mean(r["valid_json_dict"] for r in rows), 4
                ),
                "subtask_key_coverage": round(
                    statistics.mean(r["subtask_key_coverage"] for r in rows), 4
                ),
                "exact_match": round(
                    statistics.mean(r["exact_match"] for r in rows), 4
                ),
                "value_recall": round(
                    statistics.mean(r["value_recall"] for r in rows), 4
                ),
            }
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote {len(summary)} subtask summary rows to {args.output}")


if __name__ == "__main__":
    main()
