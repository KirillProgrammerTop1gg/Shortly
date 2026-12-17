"""Unit tests for run summarization."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"


class SummarizeRunsTests(unittest.TestCase):
    def test_summarize_runs_computes_compressor_and_answer_totals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            dataset_path = tmp_dir / "squad.jsonl"
            runs_path = tmp_dir / "runs.jsonl"
            output_path = tmp_dir / "summary.json"

            dataset_rows = [
                {"id": "1", "answers": ["quantum"], "is_unanswerable": False},
                {"id": "2", "answers": [], "is_unanswerable": True},
            ]
            dataset_path.write_text(
                "\n".join(json.dumps(r) for r in dataset_rows) + "\n", encoding="utf-8"
            )

            run_rows = [
                {
                    "id": "1",
                    "method": "baseline",
                    "prediction": "quantum",
                    "input_tokens": 100,
                    "output_tokens": 5,
                    "compression_seconds": 0.0,
                    "answer_seconds": 2.0,
                    "end_to_end_seconds": 2.0,
                },
                {
                    "id": "2",
                    "method": "baseline",
                    "prediction": "UNKNOWN",
                    "input_tokens": 100,
                    "output_tokens": 2,
                    "compression_seconds": 0.0,
                    "answer_seconds": 2.0,
                    "end_to_end_seconds": 2.0,
                },
                {
                    "id": "1",
                    "method": "baseline+local_llm_rewrite",
                    "prediction": "quantum",
                    "input_tokens": 60,
                    "output_tokens": 5,
                    "compressor_input_tokens": 120,
                    "compressor_output_tokens": 50,
                    "compressor_seconds": 3.0,
                    "compression_seconds": 0.0,
                    "answer_seconds": 1.5,
                    "end_to_end_seconds": 4.5,
                },
                {
                    "id": "2",
                    "method": "baseline+local_llm_rewrite",
                    "prediction": "wrong",
                    "input_tokens": 60,
                    "output_tokens": 5,
                    "compressor_input_tokens": 120,
                    "compressor_output_tokens": 50,
                    "compressor_seconds": 3.0,
                    "compression_seconds": 0.0,
                    "answer_seconds": 1.5,
                    "end_to_end_seconds": 4.5,
                },
            ]
            runs_path.write_text(
                "\n".join(json.dumps(r) for r in run_rows) + "\n", encoding="utf-8"
            )

            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "summarize_runs.py"),
                    "--type",
                    "squad",
                    "--dataset",
                    str(dataset_path),
                    "--runs",
                    str(runs_path),
                    "--output",
                    str(output_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            summary = {row["method"]: row for row in json.loads(output_path.read_text())}
            self.assertEqual(summary["baseline"]["quality"], 1.0)
            self.assertEqual(summary["baseline"]["mean_total_input_tokens"], 100.0)
            rewrite = summary["baseline+local_llm_rewrite"]
            self.assertEqual(rewrite["quality"], 0.5)
            self.assertEqual(rewrite["mean_input_tokens"], 60.0)
            self.assertEqual(rewrite["mean_total_input_tokens"], 180.0)
            self.assertAlmostEqual(rewrite["answer_input_savings_vs_baseline_pct"], 40.0)
            self.assertAlmostEqual(rewrite["total_input_savings_vs_baseline_pct"], -80.0)


if __name__ == "__main__":
    unittest.main()
