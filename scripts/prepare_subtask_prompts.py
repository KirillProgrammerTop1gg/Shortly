"""Build multi-subtask structured extraction datasets and dictionary prompts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from prepare_prompts import (
    DICTIONARY_DEFINITIONS,
    GREETING_PREFIX,
    POLITE_SUFFIX,
    compress_dictionary_question,
    read_jsonl,
    terms,
)


def count_hf_tokens(tokenizer: Any, text: str) -> tuple[int, int | None]:
    raw_count = len(tokenizer.encode(text))
    if not getattr(tokenizer, "chat_template", None):
        return raw_count, None
    templated = tokenizer.apply_chat_template(
        [{"role": "user", "content": text}],
        tokenize=True,
        add_generation_prompt=True,
    )
    if isinstance(templated, dict) or hasattr(templated, "keys"):
        ids = templated["input_ids"]
        chat_count = len(ids[0]) if ids and isinstance(ids[0], list) else len(ids)
    else:
        chat_count = len(templated)
    return raw_count, chat_count


def group_records(
    records: list[dict[str, Any]], subtask_count: int
) -> list[list[dict[str, Any]]]:
    usable = len(records) - (len(records) % subtask_count)
    return [
        records[index : index + subtask_count]
        for index in range(0, usable, subtask_count)
    ]


def build_subtask_variants(
    group: list[dict[str, Any]], subtask_count: int, group_index: int
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    group_id = f"subtask-k{subtask_count}-{group_index:03d}"
    subtask_ids = [item["id"] for item in group]
    expected_map = {item["id"]: item["expected"] for item in group}

    if subtask_count == 1:
        item = group[0]
        clean_body = (
            f"Контекст: {item['context']}\n"
            f"Завдання: {item['question']}"
        )
        baseline_prompt = (
            f"{GREETING_PREFIX}Витягни дані з контексту та поверни лише коректний JSON.\n"
            f"{clean_body}{POLITE_SUFFIX}\nJSON:"
        )
        rule_cleanup_prompt = (
            "Витягни дані з контексту та поверни лише коректний JSON.\n"
            f"{clean_body}\nJSON:"
        )
        compressed_question, used_codes = compress_dictionary_question(item["question"])
        legend = "; ".join(
            f"{code} = {DICTIONARY_DEFINITIONS[code]}" for code in used_codes
        )
        dictionary_prompt = (
            f"Легенда: {legend}.\n"
            f"Контекст: {item['context']}\n"
            f"Завдання: {compressed_question}\nJSON:"
        )
    else:
        clean_blocks = [
            f"Підзадача {index} ({item['id']}).\n"
            f"Контекст: {item['context']}\n"
            f"Завдання: {item['question']}"
            for index, item in enumerate(group, 1)
        ]
        schema_note = (
            "Витягни дані для кожної підзадачі та поверни один коректний JSON-об'єкт, "
            "де ключами є ідентифікатори підзадач."
        )
        joined_clean = "\n".join(clean_blocks)
        baseline_prompt = (
            f"{GREETING_PREFIX}{schema_note}\n"
            f"{joined_clean}{POLITE_SUFFIX}\nJSON:"
        )
        rule_cleanup_prompt = f"{schema_note}\n{joined_clean}\nJSON:"

        used_codes: list[str] = []
        dict_blocks = []
        for index, item in enumerate(group, 1):
            compressed_question, codes = compress_dictionary_question(item["question"])
            used_codes.extend(codes)
            dict_blocks.append(
                f"Підзадача {index} ({item['id']}).\n"
                f"Контекст: {item['context']}\n"
                f"Завдання: {compressed_question}"
            )
        unique_codes = list(dict.fromkeys(used_codes))
        legend = "; ".join(
            f"{code} = {DICTIONARY_DEFINITIONS[code]}" for code in unique_codes
        )
        dictionary_prompt = (
            f"Легенда: {legend}.\n"
            "Витягни дані для кожної підзадачі та поверни один JSON-об'єкт, "
            "де ключами є ідентифікатори підзадач.\n"
            + "\n".join(dict_blocks)
            + "\nJSON:"
        )

    dataset_record = {
        "id": group_id,
        "task_type": "structured_extraction_subtasks",
        "subtask_count": subtask_count,
        "subtask_ids": subtask_ids,
        "expected": expected_map if subtask_count > 1 else group[0]["expected"],
        "source_records": group,
    }
    prompt_rows = [
        {
            "id": group_id,
            "task_type": "extraction_subtasks",
            "subtask_count": subtask_count,
            "method": method,
            "prompt": prompt,
            "compression_seconds": 0.0,
            "prompt_word_count": len(terms(prompt)),
            "source_record": dataset_record,
        }
        for method, prompt in (
            ("baseline", baseline_prompt),
            ("rule_cleanup", rule_cleanup_prompt),
            ("dictionary", dictionary_prompt),
        )
    ]
    return dataset_record, prompt_rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("data/processed/structured-extraction.jsonl"),
    )
    parser.add_argument(
        "--subtask-counts",
        type=int,
        nargs="+",
        default=[1, 3, 5],
    )
    parser.add_argument(
        "--dataset-output",
        type=Path,
        default=Path("data/processed/structured-extraction-subtasks.jsonl"),
    )
    parser.add_argument(
        "--prompts-output",
        type=Path,
        default=Path("results/prompts/extraction-subtasks.jsonl"),
    )
    parser.add_argument(
        "--tokenizer-model",
        default="models/Qwen2.5-0.5B-Instruct",
        help="Optional local Hugging Face tokenizer path.",
    )
    args = parser.parse_args()

    records = read_jsonl(args.dataset)
    hf_tokenizer = None
    if args.tokenizer_model and Path(args.tokenizer_model).exists():
        from transformers import AutoTokenizer

        hf_tokenizer = AutoTokenizer.from_pretrained(
            args.tokenizer_model, local_files_only=True, trust_remote_code=False
        )

    dataset_rows = []
    prompt_rows = []
    for k in args.subtask_counts:
        for index, group in enumerate(group_records(records, k), 1):
            rec, variants_list = build_subtask_variants(group, k, index)
            dataset_rows.append(rec)
            for row in variants_list:
                if hf_tokenizer is not None:
                    raw_tok, chat_tok = count_hf_tokens(hf_tokenizer, row["prompt"])
                    row["prompt_token_count"] = raw_tok
                    row["prompt_chat_token_count"] = chat_tok
                    row["tokenizer"] = args.tokenizer_model
                else:
                    row["prompt_token_count"] = None
                    row["prompt_chat_token_count"] = None
                    row["tokenizer"] = None
                prompt_rows.append(row)

    args.dataset_output.parent.mkdir(parents=True, exist_ok=True)
    with args.dataset_output.open("w", encoding="utf-8") as handle:
        for row in dataset_rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    args.prompts_output.parent.mkdir(parents=True, exist_ok=True)
    with args.prompts_output.open("w", encoding="utf-8") as handle:
        for row in prompt_rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(
        f"Wrote {len(dataset_rows)} multi-subtask records to {args.dataset_output} "
        f"and {len(prompt_rows)} prompts to {args.prompts_output}"
    )


if __name__ == "__main__":
    main()
