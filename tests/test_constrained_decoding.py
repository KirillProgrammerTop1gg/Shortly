"""Unit tests for constrained decoding and few-shot templates."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from few_shot_templates import (  # noqa: E402
    FEW_SHOT_EXAMPLES,
    build_few_shot_prompt,
    get_few_shot_prompt,
)


class FewShotTemplatesTests(unittest.TestCase):
    def test_few_shot_examples_exist_for_all_constraints(self) -> None:
        expected_constraints = [
            "exclude_unavailable_items",
            "preserve_order_id",
            "exclude_delivery_from_items",
            "include_quantity",
            "do_not_infer_missing_information",
            "exclude_negated_action",
            "preserve_dates",
        ]
        for constraint in expected_constraints:
            self.assertIn(constraint, FEW_SHOT_EXAMPLES)
            self.assertGreater(len(FEW_SHOT_EXAMPLES[constraint]), 0)

    def test_get_few_shot_prompt_returns_formatted_examples(self) -> None:
        prompt = get_few_shot_prompt("exclude_unavailable_items", num_shots=1)
        self.assertIn("Приклад 1:", prompt)
        self.assertIn("Контекст:", prompt)
        self.assertIn("Завдання:", prompt)
        self.assertIn("JSON:", prompt)
        self.assertIn("капучино", prompt)

    def test_get_few_shot_prompt_respects_num_shots(self) -> None:
        prompt1 = get_few_shot_prompt("exclude_unavailable_items", num_shots=1)
        prompt2 = get_few_shot_prompt("exclude_unavailable_items", num_shots=2)
        self.assertLess(prompt1.count("Приклад"), prompt2.count("Приклад"))

    def test_get_few_shot_prompt_unknown_constraint_returns_empty(self) -> None:
        prompt = get_few_shot_prompt("unknown_constraint")
        self.assertEqual(prompt, "")

    def test_build_few_shot_prompt_combines_multiple_constraints(self) -> None:
        record = {
            "context": "Test context",
            "question": "Test question",
            "constraints": ["exclude_unavailable_items", "preserve_order_id"],
        }
        prompt = build_few_shot_prompt(record, ["exclude_unavailable_items", "preserve_order_id"], num_shots=1)
        # Check that both examples' content appears
        self.assertIn("капучино", prompt)  # From exclude_unavailable_items example
        self.assertIn("order_id", prompt)  # From preserve_order_id example
        self.assertIn("---", prompt)  # Separator

    def test_build_few_shot_prompt_empty_constraints(self) -> None:
        record = {"context": "Test", "question": "Test", "constraints": []}
        prompt = build_few_shot_prompt(record, [], num_shots=1)
        self.assertEqual(prompt, "")


class ConstrainedDecodingTests(unittest.TestCase):
    def test_build_extraction_schema_basic(self) -> None:
        # Import here to avoid requiring outlines for basic tests
        sys.path.insert(0, str(SCRIPTS_DIR))
        from constrained_decoding import build_extraction_schema  # noqa: E402

        schema = build_extraction_schema(["valid_json"])
        self.assertEqual(schema["type"], "object")
        self.assertTrue(schema["additionalProperties"])

    def test_build_extraction_schema_with_constraints(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        from constrained_decoding import build_extraction_schema  # noqa: E402

        schema = build_extraction_schema(["include_name_and_price", "preserve_order_id"])
        self.assertIn("items", schema["properties"])
        self.assertIn("order_id", schema["properties"])
        self.assertFalse(schema["additionalProperties"])

    def test_build_extraction_schema_omit_duration(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        from constrained_decoding import build_extraction_schema  # noqa: E402

        schema = build_extraction_schema(["do_not_infer_missing_information", "omit_duration"])
        # Should not have duration field
        self.assertNotIn("duration", schema["properties"])


if __name__ == "__main__":
    unittest.main()