"""Unit tests for prediction scoring logic."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from score_predictions import (  # noqa: E402
    extract_json_value,
    squad_scores,
    structured_scores,
)


class ScorePredictionsTests(unittest.TestCase):
    def test_squad_scores_rewards_unknown_on_unanswerable(self) -> None:
        records = [
            {
                "id": "ans-1",
                "answers": ["The Eiffel Tower"],
                "is_unanswerable": False,
            },
            {
                "id": "unk-1",
                "answers": [],
                "is_unanswerable": True,
            },
        ]
        predictions = {
            "ans-1": "eiffel tower.",
            "unk-1": "UNKNOWN",
        }
        scores = squad_scores(records, predictions)
        self.assertEqual(scores["exact_match"], 1.0)
        self.assertEqual(scores["token_f1"], 1.0)
        self.assertEqual(scores["answerable_em"], 1.0)
        self.assertEqual(scores["unanswerable_em"], 1.0)

    def test_squad_scores_missing_prediction_scores_zero(self) -> None:
        records = [{"id": "unk-1", "answers": [], "is_unanswerable": True}]
        scores = squad_scores(records, {})
        self.assertEqual(scores["exact_match"], 0.0)
        self.assertEqual(scores["unanswerable_em"], 0.0)

    def test_extract_json_value_handles_fences_and_raw_json(self) -> None:
        raw = '{"items": [{"name": "кава", "price_uah": 50}]}'
        parsed, raw_dict, valid = extract_json_value(raw)
        self.assertTrue(raw_dict)
        self.assertTrue(valid)
        self.assertEqual(parsed, {"items": [{"name": "кава", "price_uah": 50}]})

        fenced = '```json\n{"a": 1}\n```\nПояснення.'
        parsed_f, raw_dict_f, valid_f = extract_json_value(fenced)
        self.assertFalse(raw_dict_f)
        self.assertTrue(valid_f)
        self.assertEqual(parsed_f, {"a": 1})

    def test_structured_scores_distinguishes_raw_and_fenced_json(self) -> None:
        records = [
            {
                "id": "e1",
                "expected": {"items": [{"name": "капучино", "price_uah": 85}]},
            },
            {
                "id": "e2",
                "expected": {"date": "14 березня", "time": "15:30"},
            },
        ]
        predictions = {
            "e1": '```json\n[{"name": "Капучино", "price_uah": 85}]\n```',
            "e2": '{"date": "14 березня", "time": "15:30"}',
        }
        scores = structured_scores(records, predictions)
        self.assertEqual(scores["raw_valid_json"], 0.5)
        self.assertEqual(scores["valid_json"], 1.0)
        self.assertEqual(scores["valid_json_dict"], 0.5)
        self.assertEqual(scores["exact_match"], 0.5)
        self.assertEqual(scores["value_recall"], 1.0)


if __name__ == "__main__":
    unittest.main()
