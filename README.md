# Shortly

Research project comparing prompt compression methods by answer quality, input tokens, cost, and latency.

## Evaluation data

The initial question-answering sample is drawn reproducibly from the SQuAD 2.0 development set. It contains 100 examples with an equal split between answerable and unanswerable questions.

```bash
python scripts/prepare_squad.py --size 100 --seed 42
```

The script downloads the source file to `data/raw/` and writes the sampled JSONL file to `data/processed/`. The sample uses Python's `random.Random(42)`, selecting 50 answerable and 50 unanswerable examples, then shuffling the combined list. Each record contains a context, question, reference answers, and an `is_unanswerable` flag. The source file is pinned by SHA-256 `80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8`. SQuAD 2.0 is distributed under CC BY-SA 4.0. Source: [SQuAD](https://rajpurkar.github.io/SQuAD-explorer/).

The current sample has 100 unique questions. All 50 answerable examples have at least one reference answer present in the supplied context. Contexts range from 37 to 297 whitespace-separated words.

Structured extraction has a 60-example hand-authored pilot set in `data/processed/structured-extraction.jsonl`. It covers exclusions, missing values, dates, quantities, ordering, negation, status filtering, and output-field requirements. Each record includes an expected JSON object and explicit constraints for evaluation.

Validate either dataset with:

```bash
python scripts/validate_dataset.py
python scripts/validate_dataset.py data/processed/squad-v2-sample.jsonl --type squad
```

Prediction files use JSONL rows with an `id` and `prediction` field. SQuAD predictions are strings. Structured extraction predictions are JSON objects:

```json
{"id":"extract-001","prediction":{"items":[{"name":"капучино","price_uah":85}]}}
```

Score a prediction file with:

```bash
python scripts/score_predictions.py --type squad --dataset data/processed/squad-v2-sample.jsonl --predictions results/squad-predictions.jsonl
python scripts/score_predictions.py --type extraction --dataset data/processed/structured-extraction.jsonl --predictions results/extraction-predictions.jsonl
```

SQuAD scoring reports normalized exact match (using `UNKNOWN` as the reference for unanswerable questions) and token F1, plus answerable/unanswerable breakdowns. Structured extraction reports raw valid JSON rate, fence-stripped valid JSON rate, exact match against the expected object, and leaf-value recall.

Create prompt variants for a first run:

```bash
python scripts/prepare_prompts.py --type squad --dataset data/processed/squad-v2-sample.jsonl --output results/squad-prompts.jsonl
python scripts/prepare_prompts.py --type extraction --dataset data/processed/structured-extraction.jsonl --output results/extraction-prompts.jsonl
```

The prompt builder prepares a baseline, whitespace normalization, and rule cleanup for both tasks. The baseline includes a fixed greeting, polite request, and thanks so that rule cleanup can be measured on the same input. Rule cleanup removes those phrases only at prompt boundaries, preserving the context and task text.

**New: Configurable rule cleanup aggressiveness** — use `--cleanup-level` with `conservative` (greetings/thanks only), `moderate` (also polite requests), or `aggressive` (also hedging/filler words).

SQuAD also has BM25 sentence selection with inverse document frequency and a shared-dictionary variant. Structured extraction has a dictionary variant using `J` for the JSON requirement, `NA` for not inventing missing data, and `EX` for excluding explicitly disallowed items. The legend includes only codes used by that example.

**New: Token-aware BM25 budget** — use `--bm25-token-budget` with `--tokenizer-model` to measure budget in actual model tokens instead of whitespace words.

**New: JSON schema injection for extraction** — use `--include-schema` to embed a JSON schema from `record["json_schema"]` into extraction prompts, improving structured output validity.

Local model-based rewriting is available through `run_transformers.py` using its `--compressor-model` option. Prepared prompt variants do not contain model predictions.

Prompt records include the full source example, a word count, and an optional exact token count. To count tokens with a named `tiktoken` encoding or a local Hugging Face tokenizer directory, pass `--tokenizer-model cl100k_base` or `--tokenizer-model models/Qwen2.5-0.5B-Instruct`. Without that option, `prompt_token_count` and `tokenizer` remain null. Choose the encoding used by the target model before comparing token savings.

To build the multi-subtask dictionary dataset (1, 3, and 5 subtasks sharing the same rules) and count tokens with the local tokenizer:

```bash
python scripts/prepare_subtask_prompts.py --subtask-counts 1 3 5 --tokenizer-model models/Qwen2.5-0.5B-Instruct
python scripts/summarize_subtasks.py --runs results/cpu-test/extraction-subtasks-runs.jsonl --output results/cpu-test/extraction-subtasks-summary.json
```

Run automated tests with:

```bash
python -m unittest discover -s tests -v
```

To summarize model runs, write one JSONL row per example and method with `id`, `method`, `prediction`, `input_tokens`, `output_tokens`, `compression_seconds`, `end_to_end_seconds`, and optional GPU metrics. If prompts were rewritten by the small-model compressor, preserve its `compressor_input_tokens`, `compressor_output_tokens`, `compressor_seconds`, `compressor_gpu`, and `compressor_model` fields in the run rows. The summary reports per-method quality, token use, time, estimated GPU energy, and peak VRAM. Then run:

```bash
python scripts/summarize_runs.py --type squad --dataset data/processed/squad-v2-sample.jsonl --runs results/squad-runs.jsonl --output results/squad-summary.json
python scripts/summarize_runs.py --type extraction --dataset data/processed/structured-extraction.jsonl --runs results/extraction-runs.jsonl --output results/extraction-summary.json
```

## Local inference and GPU measurements

Inference loads local Hugging Face-compatible causal language models directly in Python with Transformers:

```bash
python -m pip install torch transformers accelerate
python scripts/run_transformers.py --prompts results/squad-prompts.jsonl --output results/squad-local-runs.jsonl --model /path/to/local/model
```

**New: Quantization support** — use `--quantization 4bit` or `--quantization 8bit` (requires `bitsandbytes`) for faster inference and lower memory usage. Separate `--compressor-quantization` for the compressor model.

The model files must already be available locally. Add `--compressor-model /path/to/small/local/model` to run each prompt through a local compression model before the answering model. Results retain the source method name with `+local_llm_rewrite` and record compressor and answer token counts, durations, and GPU metrics separately.

**New: Constrained JSON decoding** — use `--constrained-decoding` with Outlines to guarantee valid JSON output for structured extraction tasks. Requires `pip install outlines`.

**New: Few-shot examples** — use `--few-shot N` (1-2) to prepend constraint-specific examples to extraction prompts, improving adherence to constraints like "exclude unavailable items" or "preserve order_id".

The prompt preparation output can be run one method at a time. For example, use `results/prompts/squad-bm25.jsonl` or `results/prompts/squad-dictionary.jsonl` as `--prompts`, then save each run to a separate JSONL file under `results/`. Prompt-only checks are recorded in `results/prompt-method-check.json`.

On NVIDIA systems with `nvidia-smi` available, the runner samples GPU utilization, used VRAM, and board power during each generation call. It estimates board energy by integrating sampled power over request time. The run summary reports estimated energy summed over examples and peak sampled VRAM. This is a board-level estimate, not per-process accounting, and includes other GPU activity and idle draw. If GPU telemetry is unavailable, fields remain null. GPU telemetry currently supports NVIDIA through `nvidia-smi`.
