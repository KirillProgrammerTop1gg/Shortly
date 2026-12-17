"""Unit tests for dataset validation."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from validate_dataset import validate_extraction, validate_squad  # noqa: E402


class ValidateDatasetTests(unittest.TestCase):
    def test_validate_squad_rejects_conflicting_unanswerable_flag(self) -> None:
        bad = [
            {
                "id": "s1",
                "context": "Hello world.",
                "question": "What?",
                "answers": [],
                "is_unanswerable": False,
            }
        ]
        with self.assertRaises(ValueError):
            validate_squad(bad, Path("dummy.jsonl"))

    def test_validate_extraction_accepts_valid_record(self) -> None:
        good = [
            {
                "id": "e1",
                "task_type": "structured_extraction",
                "context": "Товар 1 — 10 грн.",
                "question": "Поверни JSON.",
                "expected": {"price": 10},
                "constraints": ["valid_json"],
            }
        ]
        validate_extraction(good, Path("dummy.jsonl"))


if __name__ == "__main__":
    unittest.main()
