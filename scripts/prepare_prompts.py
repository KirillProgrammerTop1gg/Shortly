"""Create comparable prompt variants for the evaluation datasets."""

from __future__ import annotations

import argparse
import json
import math
import re
import time
from collections import Counter
from enum import Enum
from pathlib import Path
from typing import Any


DICTIONARY = (
    "Легенда: CTX = відповідай лише за контекстом; "
    "UNK = якщо відповіді немає в контексті, поверни UNKNOWN."
)
DICTIONARY_DEFINITIONS = {
    "J": "поверни лише коректний JSON",
    "NA": "не вигадуй дані, яких немає в контексті",
    "EX": "не включай позиції, прямо виключені в умові",
}

GREETING_PREFIX = (
    "Привіт! Будь ласка, допоможи мені, якщо можеш. "
)
POLITE_SUFFIX = " Дякую наперед!"


class CleanupLevel(str, Enum):
    """Aggressiveness levels for rule-based prompt cleanup."""
    CONSERVATIVE = "conservative"   # Remove only greetings/thanks at boundaries
    MODERATE = "moderate"           # Also remove polite requests, hedging
    AGGRESSIVE = "aggressive"       # Also remove filler words, redundancy


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def build_prompt(
    record: dict[str, Any],
    task_type: str,
    include_schema: bool = False,
) -> str:
    """Build prompt for a record.

    Args:
        record: Dataset record with context, question, etc.
        task_type: "squad" or "extraction".
        include_schema: If True and task_type is "extraction", include JSON schema
            from record["json_schema"] if present.

    Returns:
        Formatted prompt string.
    """
    if task_type == "squad":
        return (
            f"{GREETING_PREFIX}Відповідай коротко, використовуючи лише контекст. "
            "Якщо відповіді немає, напиши UNKNOWN. "
            f'Контекст: {record["context"]}\n'
            f'Запитання: {record["question"]}{POLITE_SUFFIX}\nВідповідь:'
        )

    # Structured extraction
    base_instruction = "Витягни дані з контексту та поверни лише коректний JSON."
    if include_schema and "json_schema" in record:
        schema_str = json.dumps(record["json_schema"], ensure_ascii=False)
        base_instruction += f" Схема: {schema_str}"

    return (
        f"{GREETING_PREFIX}{base_instruction} "
        f'Контекст: {record["context"]}\n'
        f'Завдання: {record["question"]}{POLITE_SUFFIX}\nJSON:'
    )


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def clean_prompt(text: str, level: CleanupLevel = CleanupLevel.MODERATE) -> str:
    """Clean prompt with configurable aggressiveness.

    Args:
        text: The prompt text to clean.
        level: Aggressiveness level (conservative, moderate, aggressive).

    Returns:
        Cleaned prompt text.
    """
    context_start = text.find("Контекст: ")
    if context_start < 0:
        return normalize_whitespace(text)
    question_candidates = [
        index
        for marker in ("\nЗапитання: ", "\nЗавдання: ")
        if (index := text.find(marker, context_start)) >= 0
    ]
    output_candidates = [
        index
        for marker in ("\nВідповідь:", "\nJSON:")
        if (index := text.find(marker, context_start)) >= 0
    ]
    if not question_candidates or not output_candidates:
        return normalize_whitespace(text)
    question_start = min(question_candidates)
    output_start = min(index for index in output_candidates if index > question_start)
    header = normalize_whitespace(text[:context_start])
    context_and_label = text[context_start:question_start]
    task = text[question_start:output_start]
    output_cue = text[output_start:]

    # Level 1: Conservative - only greetings/thanks at boundaries
    greeting_pattern = (
        r"^(?:(?:привіт|вітаю|доброго дня|доброго ранку|доброго вечора|"
        r"hello|hi|good morning|good afternoon|good evening)"
        r"[!,. ]*\s*)+"
    )
    header = re.sub(greeting_pattern, "", header, flags=re.IGNORECASE)
    signoff_pattern = (
        r"\s+(?:(?:дякую(?: наперед)?|гарного дня|гарного вечора|"
        r"thanks(?: in advance)?|thank you|have a nice day)[!. ]*)+$"
    )
    task = re.sub(signoff_pattern, "", task, flags=re.IGNORECASE)

    if level == CleanupLevel.CONSERVATIVE:
        return f"{header} {context_and_label}{task}{output_cue}"

    # Level 2: Moderate - also remove polite requests
    courtesy_pattern = (
        r"^(?:будь ласка[, ]*)?(?:допоможи(?: мені)?|допоможіть(?: мені)?|"
        r"please help(?: me)?)[^.!?]*[.!?]\s*"
    )
    header = re.sub(courtesy_pattern, "", header, flags=re.IGNORECASE)

    if level == CleanupLevel.MODERATE:
        return f"{header} {context_and_label}{task}{output_cue}"

    # Level 3: Aggressive - remove hedging, filler words
    hedging_patterns = [
        (r"\b(?:я думаю|я вважаю|мабуть|скоріш за все|ймовірно|maybe|perhaps|probably|i think|i believe)\b", ""),
        (r"\b(?:будь ласка|please)\b", ""),
        (r"\s+", " "),
    ]
    for pattern, replacement in hedging_patterns:
        task = re.sub(pattern, replacement, task, flags=re.IGNORECASE)
    task = normalize_whitespace(task)

    return f"{header} {context_and_label}{task}{output_cue}"


def compress_dictionary_question(question: str) -> tuple[str, list[str]]:
    used_codes = []

    def replace_with(code: str):
        def replacement(match: re.Match[str]) -> str:
            used_codes.append(code)
            return code

        return replacement

    compressed = re.sub(
        r"Поверни JSON",
        replace_with("J"),
        question,
        count=1,
        flags=re.IGNORECASE,
    )
    compressed = re.sub(
        r"Не вигадуй[^.!?]*[.!?]?",
        replace_with("NA"),
        compressed,
        flags=re.IGNORECASE,
    )
    compressed = re.sub(
        r"Не включай",
        replace_with("EX"),
        compressed,
        flags=re.IGNORECASE,
    )
    return compressed, list(dict.fromkeys(used_codes))


def terms(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower(), flags=re.UNICODE)


def bm25_score(
    query_terms: list[str],
    document_terms: list[str],
    average_length: float,
    document_frequencies: Counter[str],
    document_count: int,
) -> float:
    frequencies = Counter(document_terms)
    score = 0.0
    for term in set(query_terms):
        frequency = frequencies[term]
        if not frequency:
            continue
        inverse_document_frequency = math.log(
            1 + (document_count - document_frequencies[term] + 0.5)
            / (document_frequencies[term] + 0.5)
        )
        denominator = frequency + 1.2 * (
            1 - 0.75 + 0.75 * len(document_terms) / average_length
        )
        score += inverse_document_frequency * frequency * 2.2 / denominator
    return score


def select_context(context: str, question: str, budget: int) -> str:
    """Select context sentences using BM25 with word-count budget."""
    sentences = re.split(r"(?<=[.!?])\s+", context.strip())
    if not sentences:
        return context
    query_terms = terms(question)
    sentence_terms = [terms(sentence) for sentence in sentences]
    document_frequencies = Counter(
        term for document in sentence_terms for term in set(document)
    )
    average_length = max(1.0, sum(map(len, sentence_terms)) / len(sentence_terms))
    ranked = sorted(
        range(len(sentences)),
        key=lambda index: (
            bm25_score(
                query_terms,
                sentence_terms[index],
                average_length,
                document_frequencies,
                len(sentences),
            ),
            -index,
        ),
        reverse=True,
    )
    selected = []
    used = 0
    for index in ranked:
        sentence = sentences[index]
        sentence_words = sentence.split()
        remaining = budget - used
        if len(sentence_words) <= remaining:
            selected.append(sentence)
            used += len(sentence_words)
    if not selected and sentences:
        selected = [sentences[ranked[0]]]
    return " ".join(selected)


def select_context_token_aware(
    context: str,
    question: str,
    budget_tokens: int,
    tokenizer: Any,
) -> str:
    """Select context sentences using BM25 with token-count budget.

    Args:
        context: Full context text.
        question: Question to rank sentences against.
        budget_tokens: Maximum token budget for selected context.
        tokenizer: HuggingFace tokenizer with encode() method.

    Returns:
        Selected context sentences within token budget.
    """
    sentences = re.split(r"(?<=[.!?])\s+", context.strip())
    if not sentences:
        return context

    query_terms = terms(question)
    sentence_terms = [terms(sentence) for sentence in sentences]
    document_frequencies = Counter(
        term for document in sentence_terms for term in set(document)
    )
    average_length = max(1.0, sum(map(len, sentence_terms)) / len(sentence_terms))
    ranked = sorted(
        range(len(sentences)),
        key=lambda index: (
            bm25_score(
                query_terms,
                sentence_terms[index],
                average_length,
                document_frequencies,
                len(sentences),
            ),
            -index,
        ),
        reverse=True,
    )

    selected = []
    used_tokens = 0
    for index in ranked:
        sentence = sentences[index]
        sentence_tokens = len(tokenizer.encode(sentence))
        remaining = budget_tokens - used_tokens
        if sentence_tokens <= remaining:
            selected.append(sentence)
            used_tokens += sentence_tokens

    if not selected and sentences:
        selected = [sentences[ranked[0]]]
    return " ".join(selected)


def variants(
    record: dict[str, Any],
    task_type: str,
    bm25_budget: int,
    cleanup_level: CleanupLevel = CleanupLevel.MODERATE,
    include_schema: bool = False,
) -> list[dict[str, Any]]:
    original = build_prompt(record, task_type, include_schema=include_schema)
    prompt_variants = [
        ("baseline", original, 0.0),
        ("whitespace", normalize_whitespace(original), 0.0),
        ("rule_cleanup", clean_prompt(original, level=cleanup_level), 0.0),
    ]
    if task_type == "squad":
        started = time.perf_counter()
        context = select_context(record["context"], record["question"], bm25_budget)
        compressed = (
            f"{GREETING_PREFIX}Відповідай коротко, використовуючи лише контекст. "
            "Якщо відповіді немає, напиши UNKNOWN. "
            f"Контекст: {context}\nЗапитання: {record['question']}\nВідповідь:"
        )
        compressed = compressed.replace(
            f"Запитання: {record['question']}\nВідповідь:",
            f"Запитання: {record['question']}{POLITE_SUFFIX}\nВідповідь:",
        )
        prompt_variants.append(("bm25", compressed, time.perf_counter() - started))
        dictionary_prompt = (
            f"{GREETING_PREFIX}{DICTIONARY}\nCTX {record['context']}\n"
            f"Запитання: {record['question']}{POLITE_SUFFIX}\nВідповідь:"
        )
        prompt_variants.append(("dictionary", dictionary_prompt, 0.0))
    else:
        compressed_question, used_codes = compress_dictionary_question(
            record["question"]
        )
        legend = "; ".join(
            f"{code} = {DICTIONARY_DEFINITIONS[code]}" for code in used_codes
        )
        dictionary_prompt = (
            f"{GREETING_PREFIX}Легенда: {legend}.\n"
            f"Контекст: {record['context']}\n"
            f"Завдання: {compressed_question}{POLITE_SUFFIX}\nВідповідь:"
        )
        prompt_variants.append(("dictionary", dictionary_prompt, 0.0))
    output = []
    for method, prompt, compression_seconds in prompt_variants:
        output.append(
            {
                "id": record["id"],
                "task_type": task_type,
                "method": method,
                "prompt": prompt,
                "compression_seconds": compression_seconds,
                "prompt_word_count": len(terms(prompt)),
                "source_record": record,
            }
        )
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--type", choices=("squad", "extraction"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bm25-budget", type=int, default=120, help="Word-count budget for BM25")
    parser.add_argument("--bm25-token-budget", type=int, help="Token-count budget for BM25 (requires --tokenizer-model)")
    parser.add_argument(
        "--cleanup-level",
        choices=[c.value for c in CleanupLevel],
        default=CleanupLevel.MODERATE.value,
        help="Rule cleanup aggressiveness: conservative, moderate, aggressive",
    )
    parser.add_argument(
        "--include-schema",
        action="store_true",
        help="Include JSON schema in extraction prompts (requires json_schema field in records)",
    )
    parser.add_argument(
        "--tokenizer-model",
        help="Optional tiktoken encoding name, for example cl100k_base.",
    )
    args = parser.parse_args()
    if args.bm25_budget < 1:
        parser.error("--bm25-budget must be positive")
    if args.bm25_token_budget is not None and args.bm25_token_budget < 1:
        parser.error("--bm25-token-budget must be positive")
    if args.bm25_token_budget is not None and not args.tokenizer_model:
        parser.error("--bm25-token-budget requires --tokenizer-model")

    encoding = None
    hf_tokenizer = None
    if args.tokenizer_model:
        local_path = Path(args.tokenizer_model)
        if local_path.exists():
            try:
                from transformers import AutoTokenizer
            except ImportError:
                parser.error(
                    "Local Hugging Face tokenizer requires transformers to be installed."
                )
            hf_tokenizer = AutoTokenizer.from_pretrained(
                str(local_path), local_files_only=True, trust_remote_code=False
            )
        else:
            try:
                import tiktoken
            except ImportError:
                parser.error(
                    "--tokenizer-model requires tiktoken (or a local HF tokenizer path). "
                    "Install tiktoken with `python -m pip install tiktoken`."
                )
            try:
                encoding = tiktoken.get_encoding(args.tokenizer_model)
            except ValueError:
                parser.error(f"Unknown tiktoken encoding: {args.tokenizer_model}")

    cleanup_level = CleanupLevel(args.cleanup_level)
    generated = []
    for record in read_jsonl(args.dataset):
        rows = variants(
            record,
            args.type,
            args.bm25_budget,
            cleanup_level=cleanup_level,
            include_schema=args.include_schema,
        )
        # If token-aware BM25 is requested, regenerate BM25 variant with token budget
        if args.bm25_token_budget is not None and hf_tokenizer is not None and args.type == "squad":
            for row in rows:
                if row["method"] == "bm25":
                    started = time.perf_counter()
                    context = select_context_token_aware(
                        record["context"],
                        record["question"],
                        args.bm25_token_budget,
                        hf_tokenizer,
                    )
                    compressed = (
                        f"{GREETING_PREFIX}Відповідай коротко, використовуючи лише контекст. "
                        "Якщо відповіді немає, напиши UNKNOWN. "
                        f"Контекст: {context}\nЗапитання: {record['question']}\nВідповідь:"
                    )
                    compressed = compressed.replace(
                        f"Запитання: {record['question']}\nВідповідь:",
                        f"Запитання: {record['question']}{POLITE_SUFFIX}\nВідповідь:",
                    )
                    row["prompt"] = compressed
                    row["compression_seconds"] = time.perf_counter() - started
                    row["prompt_word_count"] = len(terms(compressed))
        for row in rows:
            if hf_tokenizer is not None:
                row["prompt_token_count"] = len(hf_tokenizer.encode(row["prompt"]))
                if getattr(hf_tokenizer, "chat_template", None):
                    templated = hf_tokenizer.apply_chat_template(
                        [{"role": "user", "content": row["prompt"]}],
                        tokenize=True,
                        add_generation_prompt=True,
                    )
                    if isinstance(templated, dict) or hasattr(templated, "keys"):
                        ids = templated["input_ids"]
                        row["prompt_chat_token_count"] = (
                            len(ids[0]) if ids and isinstance(ids[0], list) else len(ids)
                        )
                    else:
                        row["prompt_chat_token_count"] = len(templated)
                else:
                    row["prompt_chat_token_count"] = None
            elif encoding is not None:
                row["prompt_token_count"] = len(encoding.encode(row["prompt"]))
                row["prompt_chat_token_count"] = None
            else:
                row["prompt_token_count"] = None
                row["prompt_chat_token_count"] = None
            row["tokenizer"] = args.tokenizer_model
        generated.extend(rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as output_file:
        for row in generated:
            output_file.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Wrote {len(generated)} prompt variants to {args.output}")


if __name__ == "__main__":
    main()
