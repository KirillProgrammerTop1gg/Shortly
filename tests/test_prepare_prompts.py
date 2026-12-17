"""Unit tests for prompt preparation and compression methods."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from prepare_prompts import (  # noqa: E402
    CleanupLevel,
    build_prompt,
    clean_prompt,
    compress_dictionary_question,
    normalize_whitespace,
    select_context,
    select_context_token_aware,
    variants,
)


class PreparePromptsTests(unittest.TestCase):
    def test_clean_prompt_strips_outer_courtesy_only(self) -> None:
        record = {
            "id": "q1",
            "context": "Привіт у контексті. Дякую залишається тут.",
            "question": "Яка відповідь?",
            "answers": ["так"],
            "is_unanswerable": False,
        }
        original = build_prompt(record, "squad")
        cleaned = clean_prompt(original)
        self.assertNotIn("Привіт! Будь ласка", cleaned)
        self.assertNotIn("Дякую наперед!", cleaned)
        self.assertIn("Привіт у контексті. Дякую залишається тут.", cleaned)
        self.assertIn("Запитання: Яка відповідь?\nВідповідь:", cleaned)

    def test_normalize_whitespace_collapses_newlines_and_spaces(self) -> None:
        self.assertEqual(normalize_whitespace("  a\n\tb   c  "), "a b c")

    def test_bm25_select_context_respects_budget_and_retains_answer_sentence(self) -> None:
        context = (
            "Cats are small domesticated mammals. "
            "The Eiffel Tower is located in Paris, France. "
            "Many tourists visit museums every year."
        )
        question = "Where is the Eiffel Tower located?"
        selected = select_context(context, question, budget=10)
        self.assertIn("Eiffel Tower", selected)
        self.assertLessEqual(len(selected.split()), 10)

    def test_dictionary_compression_tracks_used_codes_in_order(self) -> None:
        question = (
            "Поверни JSON з полями name і status. "
            "Не включай скасовані. Не вигадуй відсутню дату."
        )
        compressed, codes = compress_dictionary_question(question)
        self.assertEqual(codes, ["J", "NA", "EX"])
        self.assertIn("J", compressed)
        self.assertIn("NA", compressed)
        self.assertIn("EX", compressed)
        self.assertNotIn("Поверни JSON", compressed)

    def test_variants_outputs_expected_methods(self) -> None:
        squad_record = {
            "id": "s1",
            "context": "Sentence one. Sentence two.",
            "question": "Question?",
            "answers": ["one"],
            "is_unanswerable": False,
        }
        squad_methods = [row["method"] for row in variants(squad_record, "squad", 120)]
        self.assertEqual(
            squad_methods,
            ["baseline", "whitespace", "rule_cleanup", "bm25", "dictionary"],
        )

        ext_record = {
            "id": "e1",
            "task_type": "structured_extraction",
            "context": "Товар А — 10 грн.",
            "question": "Поверни JSON з ціною.",
            "expected": {"price": 10},
            "constraints": ["valid_json"],
        }
        ext_methods = [row["method"] for row in variants(ext_record, "extraction", 120)]
        self.assertEqual(
            ext_methods,
            ["baseline", "whitespace", "rule_cleanup", "dictionary"],
        )

    def test_clean_prompt_conservative_keeps_polite_request(self) -> None:
        record = {
            "id": "q1",
            "context": "Context.",
            "question": "Question?",
            "answers": ["yes"],
            "is_unanswerable": False,
        }
        original = build_prompt(record, "squad")
        cleaned = clean_prompt(original, level=CleanupLevel.CONSERVATIVE)
        # Conservative removes greetings/thanks but keeps polite request
        self.assertNotIn("Привіт! Будь ласка", cleaned)
        self.assertNotIn("Дякую наперед!", cleaned)
        self.assertIn("Будь ласка, допоможи мені", cleaned)

    def test_clean_prompt_moderate_removes_polite_request(self) -> None:
        record = {
            "id": "q1",
            "context": "Context.",
            "question": "Question?",
            "answers": ["yes"],
            "is_unanswerable": False,
        }
        original = build_prompt(record, "squad")
        cleaned = clean_prompt(original, level=CleanupLevel.MODERATE)
        # Moderate removes greetings, thanks, AND polite request
        self.assertNotIn("Привіт! Будь ласка", cleaned)
        self.assertNotIn("Дякую наперед!", cleaned)
        self.assertNotIn("Будь ласка, допоможи мені", cleaned)

    def test_clean_prompt_aggressive_removes_hedging(self) -> None:
        # Use build_prompt to create proper structure, then add hedging in task
        record = {
            "id": "q1",
            "context": "Текст контексту.",
            "question": "Питання? Я думаю, це важливо.",
            "answers": ["так"],
            "is_unanswerable": False,
        }
        original = build_prompt(record, "squad")
        # Original: "Привіт! Будь ласка, допоможи мені, якщо можеш. Відповідай коротко, використовуючи лише контекст. Якщо відповіді немає, напиши UNKNOWN. Контекст: Текст контексту.\nЗапитання: Питання? Я думаю, це важливо.\nВідповідь:"
        cleaned = clean_prompt(original, level=CleanupLevel.AGGRESSIVE)
        # Aggressive should remove "Я думаю" from the task portion
        self.assertNotIn("Я думаю", cleaned)
        self.assertNotIn("можливо", cleaned.lower())

    def test_select_context_token_aware_respects_token_budget(self) -> None:
        # Simple mock tokenizer that splits by whitespace
        class MockTokenizer:
            def encode(self, text: str) -> list[int]:
                return list(range(len(text.split())))

        context = "Sentence one. Sentence two. Sentence three."
        question = "Which sentence?"
        tokenizer = MockTokenizer()
        selected = select_context_token_aware(context, question, budget_tokens=2, tokenizer=tokenizer)
        # Should fit within 2 tokens (approx 2 words)
        self.assertLessEqual(len(tokenizer.encode(selected)), 2)

    def test_variants_accepts_cleanup_level(self) -> None:
        squad_record = {
            "id": "s1",
            "context": "Context.",
            "question": "Question?",
            "answers": ["yes"],
            "is_unanswerable": False,
        }
        # Should not raise
        rows = variants(squad_record, "squad", 120, cleanup_level=CleanupLevel.AGGRESSIVE)
        rule_cleanup_row = next(r for r in rows if r["method"] == "rule_cleanup")
        self.assertNotIn("Я думаю", rule_cleanup_row["prompt"])


if __name__ == "__main__":
    unittest.main()
