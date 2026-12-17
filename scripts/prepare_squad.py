"""Download and create a reproducible SQuAD 2.0 evaluation sample."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import urllib.request
from pathlib import Path
from typing import Any


SOURCE_URL = "https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v2.0.json"
SOURCE_SHA256 = "80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8"


def fetch_dataset(path: Path) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        request = urllib.request.Request(
            SOURCE_URL, headers={"User-Agent": "Shortly-research/1.0"}
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            path.write_bytes(response.read())
    source_bytes = path.read_bytes()
    checksum = hashlib.sha256(source_bytes).hexdigest()
    if checksum != SOURCE_SHA256:
        raise ValueError(
            f"Unexpected SQuAD source checksum for {path}: {checksum}. "
            "Remove the file and download it again from the official source."
        )
    return json.loads(source_bytes.decode("utf-8"))


def flatten_dataset(document: dict[str, Any]) -> list[dict[str, Any]]:
    examples = []
    for article in document["data"]:
        for paragraph_index, paragraph in enumerate(article["paragraphs"]):
            for qa in paragraph["qas"]:
                answers = qa["answers"]
                examples.append(
                    {
                        "id": qa["id"],
                        "title": article["title"],
                        "context_id": f'{qa["id"].split("-")[0]}-{paragraph_index}',
                        "context": paragraph["context"],
                        "question": qa["question"],
                        "answers": sorted({answer["text"] for answer in answers}),
                        "is_unanswerable": bool(qa["is_impossible"]),
                        "source": "SQuAD 2.0 dev",
                    }
                )
    return examples


def balanced_sample(
    examples: list[dict[str, Any]], size: int, seed: int
) -> list[dict[str, Any]]:
    answerable = [item for item in examples if not item["is_unanswerable"]]
    unanswerable = [item for item in examples if item["is_unanswerable"]]
    randomizer = random.Random(seed)
    answerable_count = min(len(answerable), size // 2)
    unanswerable_count = min(len(unanswerable), size - answerable_count)
    answerable_count = min(len(answerable), size - unanswerable_count)
    selected = randomizer.sample(answerable, answerable_count)
    selected += randomizer.sample(unanswerable, unanswerable_count)
    randomizer.shuffle(selected)
    return selected


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--source", type=Path, default=Path("data/raw/squad-v2-dev.json")
    )
    parser.add_argument(
        "--output", type=Path, default=Path("data/processed/squad-v2-sample.jsonl")
    )
    args = parser.parse_args()
    if args.size < 2:
        parser.error("--size must be at least 2 to include both answer classes")

    source = fetch_dataset(args.source)
    examples = flatten_dataset(source)
    sample = balanced_sample(examples, args.size, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as output_file:
        for example in sample:
            output_file.write(json.dumps(example, ensure_ascii=False) + "\n")

    answerable_count = sum(not item["is_unanswerable"] for item in sample)
    print(
        f"Wrote {len(sample)} examples to {args.output} "
        f"({answerable_count} answerable, {len(sample) - answerable_count} "
        f"unanswerable, seed={args.seed})."
    )


if __name__ == "__main__":
    main()
