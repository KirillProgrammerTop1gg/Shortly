"""Summarize per-example experiment outputs by compression method."""

from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

from score_predictions import (
    contains_reference,
    exact_match,
    extract_json_value,
    squad_references,
    token_f1,
    value_recall,
)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def answer_quality(record: dict[str, Any], prediction: Any, task_type: str) -> dict[str, Any]:
    if task_type == "squad":
        is_unanswerable = bool(record.get("is_unanswerable") or not record["answers"])
        if prediction is None:
            return {
                "quality": 0.0,
                "token_f1": 0.0,
                "contains_answer": 0.0,
                "is_unanswerable": is_unanswerable,
            }
        references = squad_references(record)
        answer = str(prediction)
        return {
            "quality": exact_match(answer, references),
            "token_f1": token_f1(answer, references),
            "contains_answer": contains_reference(answer, references),
            "is_unanswerable": is_unanswerable,
        }
    parsed, raw_valid_dict, is_valid_json = extract_json_value(prediction)
    return {
        "quality": float(parsed == record["expected"]),
        "raw_valid_json": float(raw_valid_dict),
        "valid_json": float(is_valid_json),
        "valid_json_dict": float(isinstance(parsed, dict)),
        "value_recall": value_recall(parsed, record["expected"]),
    }


def mean_if_present(rows: list[dict[str, Any]], field: str) -> float | None:
    values = [row[field] for row in rows if isinstance(row.get(field), (int, float))]
    return statistics.mean(values) if values else None


def total_input_tokens(row: dict[str, Any]) -> int | None:
    if not isinstance(row.get("input_tokens"), (int, float)):
        return None
    compressor_tokens = row.get("compressor_input_tokens")
    extra = compressor_tokens if isinstance(compressor_tokens, (int, float)) else 0
    return int(row["input_tokens"]) + int(extra)


def total_output_tokens(row: dict[str, Any]) -> int | None:
    if not isinstance(row.get("output_tokens"), (int, float)):
        return None
    compressor_tokens = row.get("compressor_output_tokens")
    extra = compressor_tokens if isinstance(compressor_tokens, (int, float)) else 0
    return int(row["output_tokens"]) + int(extra)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--type", choices=("squad", "extraction"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    records = {record["id"]: record for record in read_jsonl(args.dataset)}
    runs = read_jsonl(args.runs)
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen_runs = set()
    for run in runs:
        if run["id"] not in records:
            raise ValueError(f"Unknown example id in run data: {run['id']}")
        method = run["method"]
        run_key = (method, run["id"])
        if run_key in seen_runs:
            raise ValueError(f"Duplicate result for method={method}, id={run['id']}")
        seen_runs.add(run_key)
        quality = answer_quality(records[run["id"]], run.get("prediction"), args.type)
        tot_in = total_input_tokens(run)
        tot_out = total_output_tokens(run)
        tot_all = (tot_in + tot_out) if (tot_in is not None and tot_out is not None) else None
        grouped[method].append(
            {
                **run,
                **quality,
                "total_input_tokens": tot_in,
                "total_output_tokens": tot_out,
                "total_tokens": tot_all,
            }
        )

    baseline_rows = grouped.get("baseline")
    baseline_mean_total_input = (
        mean_if_present(baseline_rows, "total_input_tokens") if baseline_rows else None
    )
    baseline_mean_answer_input = (
        mean_if_present(baseline_rows, "input_tokens") if baseline_rows else None
    )

    summary = []
    for method, rows in sorted(grouped.items()):
        answer_cost = mean_if_present(rows, "cost")
        compressor_cost = mean_if_present(rows, "compressor_cost")
        mean_in = mean_if_present(rows, "input_tokens")
        mean_tot_in = mean_if_present(rows, "total_input_tokens")
        item: dict[str, Any] = {
            "method": method,
            "examples": len(rows),
            "dataset_examples": len(records),
            "coverage": len({row["id"] for row in rows}) / len(records) if records else 0.0,
            "quality": statistics.mean(row["quality"] for row in rows),
            "mean_input_tokens": mean_in,
            "mean_output_tokens": mean_if_present(rows, "output_tokens"),
            "mean_total_input_tokens": mean_tot_in,
            "mean_total_output_tokens": mean_if_present(rows, "total_output_tokens"),
            "mean_total_tokens": mean_if_present(rows, "total_tokens"),
            "answer_input_savings_vs_baseline_pct": (
                100.0 * (baseline_mean_answer_input - mean_in) / baseline_mean_answer_input
                if (baseline_mean_answer_input and mean_in is not None)
                else None
            ),
            "total_input_savings_vs_baseline_pct": (
                100.0 * (baseline_mean_total_input - mean_tot_in) / baseline_mean_total_input
                if (baseline_mean_total_input and mean_tot_in is not None)
                else None
            ),
            "mean_compression_seconds": mean_if_present(rows, "compression_seconds"),
            "mean_compressor_input_tokens": mean_if_present(rows, "compressor_input_tokens"),
            "mean_compressor_output_tokens": mean_if_present(rows, "compressor_output_tokens"),
            "mean_compressor_seconds": mean_if_present(rows, "compressor_seconds"),
            "mean_answer_seconds": mean_if_present(rows, "answer_seconds"),
            "mean_end_to_end_seconds": mean_if_present(rows, "end_to_end_seconds"),
            "median_end_to_end_seconds": (
                statistics.median(
                    row["end_to_end_seconds"]
                    for row in rows
                    if isinstance(row.get("end_to_end_seconds"), (int, float))
                )
                if any(isinstance(row.get("end_to_end_seconds"), (int, float)) for row in rows)
                else None
            ),
            "mean_answer_cost": answer_cost,
            "mean_compressor_cost": compressor_cost,
            "mean_total_cost": mean_if_present(rows, "total_cost"),
            "sum_gpu_energy_joules_est": (
                sum(row["gpu_energy_joules_est"] for row in rows)
                if all(
                    isinstance(row.get("gpu_energy_joules_est"), (int, float))
                    for row in rows
                )
                else None
            ),
            "peak_gpu_memory_mib": (
                max(row["gpu_memory_peak_mib"] for row in rows)
                if all(
                    isinstance(row.get("gpu_memory_peak_mib"), (int, float))
                    for row in rows
                )
                else None
            ),
        }
        if args.type == "squad":
            ans_rows = [row for row in rows if not row["is_unanswerable"]]
            unk_rows = [row for row in rows if row["is_unanswerable"]]
            item["token_f1"] = statistics.mean(row["token_f1"] for row in rows)
            item["answerable_em"] = (
                statistics.mean(row["quality"] for row in ans_rows) if ans_rows else None
            )
            item["answerable_f1"] = (
                statistics.mean(row["token_f1"] for row in ans_rows) if ans_rows else None
            )
            item["answerable_contains"] = (
                statistics.mean(row["contains_answer"] for row in ans_rows)
                if ans_rows
                else None
            )
            item["unanswerable_em"] = (
                statistics.mean(row["quality"] for row in unk_rows) if unk_rows else None
            )
        else:
            item["raw_valid_json"] = statistics.mean(row["raw_valid_json"] for row in rows)
            item["valid_json"] = statistics.mean(row["valid_json"] for row in rows)
            item["valid_json_dict"] = statistics.mean(
                row["valid_json_dict"] for row in rows
            )
            item["value_recall"] = statistics.mean(row["value_recall"] for row in rows)
        summary.append(item)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote summary for {len(summary)} methods to {args.output}")


if __name__ == "__main__":
    main()
