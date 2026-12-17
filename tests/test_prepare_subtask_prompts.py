"""Unit tests for multi-subtask prompt generation and summarization."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from prepare_subtask_prompts import build_subtask_variants, group_records  # noqa: E402
from summarize_subtasks import subtask_key_coverage  # noqa: E402


class SubtaskPromptsTests(unittest.TestCase):
    def test_group_records_drops_remainder(self) -> None:
        records = [{"id": f"e{i}"} for i in range(7)]
        groups = group_records(records, 3)
        self.assertEqual(len(groups), 2)
        self.assertEqual([len(g) for g in groups], [3, 3])

    def test_build_subtask_variants_k3_shares_legend(self) -> None:
        sample = [
            {
                "id": f"extract-00{i}",
                "context": f"Контекст {i}",
                "question": "Поверни JSON. Не включай зайве.",
                "expected": {"a": i},
            }
            for i in (1, 2, 3)
        ]
        rec, rows = build_subtask_variants(sample, 3, 1)
        self.assertEqual(rec["subtask_count"], 3)
        self.assertEqual(len(rec["subtask_ids"]), 3)
        by_method = {row["method"]: row for row in rows}
        self.assertIn("Легенда: J =", by_method["dictionary"]["prompt"])
        self.assertEqual(by_method["dictionary"]["prompt"].count("Легенда:"), 1)
        self.assertTrue(by_method["dictionary"]["prompt"].endswith("\nJSON:"))

    def test_subtask_key_coverage(self) -> None:
        expected = {"extract-001": {}, "extract-002": {}, "extract-003": {}}
        self.assertAlmostEqual(
            subtask_key_coverage({"extract-001": {}, "extract-003": {}}, expected, 3),
            2 / 3,
        )
        self.assertEqual(subtask_key_coverage(["bad"], expected, 3), 0.0)


if __name__ == "__main__":
    unittest.main()
