"""Score model predictions against either project evaluation dataset."""

from __future__ import annotations

import argparse
import json
import re
import string
from collections import Counter
from pathlib import Path
from typing import Any


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def normalize_answer(text: str) -> str:
    text = text.lower()
    text = "".join(character for character in text if character not in string.punctuation)
    text = re.sub(r"\b(a|an|the)\b", " ", text)
    return " ".join(text.split())


def exact_match(prediction: str, references: list[str]) -> float:
    normalized = normalize_answer(prediction)
    return float(any(normalized == normalize_answer(reference) for reference in references))


def token_f1(prediction: str, references: list[str]) -> float:
    predicted_tokens = normalize_answer(prediction).split()
    best = 0.0
    for reference in references:
        reference_tokens = normalize_answer(reference).split()
        common = Counter(predicted_tokens) & Counter(reference_tokens)
        overlap = sum(common.values())
        if not predicted_tokens or not reference_tokens:
            score = float(predicted_tokens == reference_tokens)
        elif overlap == 0:
            score = 0.0
        else:
            precision = overlap / len(predicted_tokens)
            recall = overlap / len(reference_tokens)
            score = 2 * precision * recall / (precision + recall)
        best = max(best, score)
    return best


def squad_references(record: dict[str, Any]) -> list[str]:
    return record["answers"] if record.get("answers") else ["UNKNOWN"]


def contains_reference(prediction: str, references: list[str]) -> float:
    normalized_pred = normalize_answer(prediction)
    if not normalized_pred:
        return 0.0
    return float(
        any(
            (norm_ref := normalize_answer(reference)) and norm_ref in normalized_pred
            for reference in references
        )
    )


def extract_json_value(prediction: Any) -> tuple[Any, bool, bool]:
    """Parse JSON from a prediction, supporting markdown code fences.

    Returns (parsed_value, raw_valid_dict, valid_json).
    """
    if isinstance(prediction, dict):
        return prediction, True, True
    if isinstance(prediction, list):
        return prediction, False, True
    if not isinstance(prediction, str):
        return None, False, False

    stripped = prediction.strip()
    try:
        parsed = json.loads(stripped)
        return parsed, isinstance(parsed, dict), isinstance(parsed, (dict, list))
    except json.JSONDecodeError:
        pass

    fence_match = re.search(
        r"```(?:json)?\s*(.*?)\s*```", stripped, flags=re.DOTALL | re.IGNORECASE
    )
    if fence_match:
        try:
            parsed = json.loads(fence_match.group(1).strip())
            return parsed, False, isinstance(parsed, (dict, list))
        except json.JSONDecodeError:
            pass

    decoder = json.JSONDecoder()
    for index, char in enumerate(stripped):
        if char in "{[":
            try:
                parsed, _ = decoder.raw_decode(stripped[index:])
                return parsed, False, isinstance(parsed, (dict, list))
            except json.JSONDecodeError:
                continue
    return None, False, False


def leaf_scalars(value: Any) -> list[str]:
    if isinstance(value, dict):
        items: list[str] = []
        for subvalue in value.values():
            items.extend(leaf_scalars(subvalue))
        return items
    if isinstance(value, list):
        items = []
        for subvalue in value:
            items.extend(leaf_scalars(subvalue))
        return items
    if value is None:
        return []
    if isinstance(value, bool):
        return ["true" if value else "false"]
    if isinstance(value, (int, float)):
        if isinstance(value, float) and value.is_integer():
            return [str(int(value))]
        return [str(value)]
    return [" ".join(str(value).casefold().split())]


def value_recall(prediction: Any, expected: Any) -> float:
    expected_values = leaf_scalars(expected)
    if not expected_values:
        return 1.0 if prediction == expected else 0.0
    if not isinstance(prediction, (dict, list)):
        return 0.0
    predicted_counts = Counter(leaf_scalars(prediction))
    expected_counts = Counter(expected_values)
    matched = sum((expected_counts & predicted_counts).values())
    return matched / len(expected_values)


def squad_scores(records: list[dict[str, Any]], predictions: dict[str, Any]) -> dict[str, float]:
    exact_scores = []
    f1_scores = []
    answerable_em = []
    answerable_f1 = []
    answerable_contains = []
    unanswerable_em = []
    for record in records:
        is_unanswerable = bool(record.get("is_unanswerable") or not record["answers"])
        if record["id"] not in predictions:
            exact_scores.append(0.0)
            f1_scores.append(0.0)
            if is_unanswerable:
                unanswerable_em.append(0.0)
            else:
                answerable_em.append(0.0)
                answerable_f1.append(0.0)
                answerable_contains.append(0.0)
            continue
        prediction = str(predictions.get(record["id"], ""))
        references = squad_references(record)
        em = exact_match(prediction, references)
        f1 = token_f1(prediction, references)
        exact_scores.append(em)
        f1_scores.append(f1)
        if is_unanswerable:
            unanswerable_em.append(em)
        else:
            answerable_em.append(em)
            answerable_f1.append(f1)
            answerable_contains.append(contains_reference(prediction, references))
    count = len(records)
    return {
        "examples": count,
        "exact_match": sum(exact_scores) / count if count else 0.0,
        "token_f1": sum(f1_scores) / count if count else 0.0,
        "answerable_em": (
            sum(answerable_em) / len(answerable_em) if answerable_em else 0.0
        ),
        "answerable_f1": (
            sum(answerable_f1) / len(answerable_f1) if answerable_f1 else 0.0
        ),
        "answerable_contains": (
            sum(answerable_contains) / len(answerable_contains)
            if answerable_contains
            else 0.0
        ),
        "unanswerable_em": (
            sum(unanswerable_em) / len(unanswerable_em) if unanswerable_em else 0.0
        ),
    }


def structured_scores(
    records: list[dict[str, Any]], predictions: dict[str, Any]
) -> dict[str, float]:
    exact = []
    raw_valid_json = []
    valid_json = []
    valid_json_dict = []
    recalls = []
    for record in records:
        parsed, raw_dict, is_valid = extract_json_value(predictions.get(record["id"]))
        raw_valid_json.append(float(raw_dict))
        valid_json.append(float(is_valid))
        valid_json_dict.append(float(isinstance(parsed, dict)))
        exact.append(float(parsed == record["expected"]))
        recalls.append(value_recall(parsed, record["expected"]))
    count = len(records)
    return {
        "examples": count,
        "raw_valid_json": sum(raw_valid_json) / count if count else 0.0,
        "valid_json": sum(valid_json) / count if count else 0.0,
        "valid_json_dict": sum(valid_json_dict) / count if count else 0.0,
        "exact_match": sum(exact) / count if count else 0.0,
        "value_recall": sum(recalls) / count if count else 0.0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--type", choices=("squad", "extraction"), required=True)
    args = parser.parse_args()

    records = read_jsonl(args.dataset)
    prediction_rows = read_jsonl(args.predictions)
    predictions = {row["id"]: row.get("prediction") for row in prediction_rows}
    scores = (
        squad_scores(records, predictions)
        if args.type == "squad"
        else structured_scores(records, predictions)
    )
    print(json.dumps(scores, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
