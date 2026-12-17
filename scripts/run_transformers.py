"""Run local Hugging Face causal language models directly from Python."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from gpu_monitor import NvidiaGpuMonitor

# Optional imports for Phase 2 features
try:
    from constrained_decoding import ConstrainedExtractor, extract_with_constraints
    CONSTRAINED_DECODING_AVAILABLE = True
except ImportError:
    CONSTRAINED_DECODING_AVAILABLE = False
    ConstrainedExtractor = None
    extract_with_constraints = None

try:
    from few_shot_templates import build_few_shot_prompt
    FEW_SHOT_AVAILABLE = True
except ImportError:
    FEW_SHOT_AVAILABLE = False
    build_few_shot_prompt = None


def load_model(
    model_path: str,
    dtype_name: str = "auto",
    quantization: str | None = None,
) -> tuple[Any, Any]:
    """Load model and tokenizer with optional quantization.

    Args:
        model_path: Path to local model or HF model ID.
        dtype_name: Data type for model weights (auto, float32, bfloat16, float16).
        quantization: Quantization method (none, 4bit, 8bit). Requires bitsandbytes.

    Returns:
        Tuple of (tokenizer, model).
    """
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as error:
        raise RuntimeError(
            "Install PyTorch and Transformers in the active Python environment. "
            "Accelerate is needed for automatic GPU device mapping when CUDA is available."
        ) from error

    dtype_map = {
        "auto": "auto",
        "float32": torch.float32,
        "bfloat16": torch.bfloat16,
        "float16": torch.float16,
    }

    tokenizer = AutoTokenizer.from_pretrained(
        model_path, local_files_only=True, trust_remote_code=False
    )

    model_kwargs: dict[str, Any] = {
        "local_files_only": True,
        "trust_remote_code": False,
    }

    # Handle quantization
    if quantization == "4bit":
        try:
            from transformers import BitsAndBytesConfig
        except ImportError:
            raise RuntimeError("4-bit quantization requires bitsandbytes. Install with: pip install bitsandbytes")
        model_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
            bnb_4bit_quant_type="nf4",
        )
        model_kwargs["device_map"] = "auto"
    elif quantization == "8bit":
        try:
            from transformers import BitsAndBytesConfig
        except ImportError:
            raise RuntimeError("8-bit quantization requires bitsandbytes. Install with: pip install bitsandbytes")
        model_kwargs["quantization_config"] = BitsAndBytesConfig(load_in_8bit=True)
        model_kwargs["device_map"] = "auto"
    else:
        model_kwargs["dtype"] = dtype_map[dtype_name]
        if torch.cuda.is_available():
            model_kwargs["device_map"] = "auto"

    model = AutoModelForCausalLM.from_pretrained(model_path, **model_kwargs)
    model.eval()
    return tokenizer, model


REWRITE_INSTRUCTION = (
    "Rewrite the following prompt as concisely as possible. Preserve every fact, "
    "number, negation, exclusion, uncertainty, and output-format requirement. "
    "Do not answer the task. Return only the rewritten prompt.\n\n"
)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def generate(
    tokenizer: Any, model: Any, prompt: str, max_new_tokens: int
) -> tuple[str, int, int]:
    import torch

    if not getattr(tokenizer, "chat_template", None):
        raise ValueError(
            "This tokenizer has no chat template. Use a chat/instruct model "
            "with a template installed locally."
        )
    encoded = tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}],
        tokenize=True,
        add_generation_prompt=True,
        return_tensors="pt",
        return_dict=True,
    )
    encoded = {key: value.to(model.device) for key, value in encoded.items()}
    input_tokens = int(encoded["input_ids"].shape[-1])
    with torch.inference_mode():
        generated = model.generate(
            **encoded,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )
    output_ids = generated[0, input_tokens:]
    output_tokens = int(output_ids.shape[-1])
    answer = tokenizer.decode(output_ids, skip_special_tokens=True)
    return answer.strip(), input_tokens, output_tokens


def generate_with_metrics(
    tokenizer: Any, model: Any, prompt: str, max_new_tokens: int
) -> tuple[str, int, int, float, dict[str, Any]]:
    with NvidiaGpuMonitor() as monitor:
        started = time.perf_counter()
        answer, input_tokens, output_tokens = generate(
            tokenizer, model, prompt, max_new_tokens
        )
        elapsed = time.perf_counter() - started
    return answer, input_tokens, output_tokens, elapsed, monitor.metrics()


def existing_run_keys(path: Path) -> set[tuple[str, str]]:
    if not path.exists():
        return set()
    return {(row["method"], row["id"]) for row in read_jsonl(path)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompts", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", required=True, help="Local model directory or HF cache ID.")
    parser.add_argument("--compressor-model", help="Optional local compressor model path.")
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument("--compressor-max-new-tokens", type=int)
    parser.add_argument(
        "--dtype",
        choices=("auto", "float32", "bfloat16", "float16"),
        default="auto",
        help="Model weight dtype (float32 is typically faster on CPUs without BF16).",
    )
    parser.add_argument(
        "--quantization",
        choices=("none", "4bit", "8bit"),
        default="none",
        help="Quantization method for model loading (requires bitsandbytes for 4bit/8bit).",
    )
    parser.add_argument(
        "--compressor-quantization",
        choices=("none", "4bit", "8bit"),
        default="none",
        help="Quantization method for compressor model.",
    )
    parser.add_argument("--threads", type=int, help="Optional PyTorch CPU thread count.")
    parser.add_argument("--limit", type=int, help="Optional maximum number of prompts to run.")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Skip (method, id) rows already present in --output.",
    )
    # Phase 2: Constrained decoding and few-shot
    parser.add_argument(
        "--constrained-decoding",
        action="store_true",
        help="Use Outlines constrained JSON generation for extraction tasks (requires outlines).",
    )
    parser.add_argument(
        "--few-shot",
        type=int,
        default=0,
        help="Number of few-shot examples per constraint for extraction (0-2).",
    )
    args = parser.parse_args()
    if args.max_new_tokens < 1:
        parser.error("--max-new-tokens must be positive")
    if args.compressor_max_new_tokens is not None and args.compressor_max_new_tokens < 1:
        parser.error("--compressor-max-new-tokens must be positive")

    if args.threads is not None:
        import torch

        torch.set_num_threads(args.threads)

    quantization = None if args.quantization == "none" else args.quantization
    compressor_quantization = None if args.compressor_quantization == "none" else args.compressor_quantization

    answering_tokenizer, answering_model = load_model(
        args.model, dtype_name=args.dtype, quantization=quantization
    )
    if args.compressor_model:
        if Path(args.compressor_model).resolve() == Path(args.model).resolve():
            compressor_tokenizer, compressor_model = answering_tokenizer, answering_model
        else:
            compressor_tokenizer, compressor_model = load_model(
                args.compressor_model,
                dtype_name=args.dtype,
                quantization=compressor_quantization,
            )
    else:
        compressor_tokenizer = compressor_model = None

    prompts = read_jsonl(args.prompts)
    if args.limit is not None:
        prompts = prompts[: args.limit]
    completed = existing_run_keys(args.output) if args.resume else set()
    compressor_limit = args.compressor_max_new_tokens or args.max_new_tokens

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("a", encoding="utf-8") as output_file:
        for row in prompts:
            method_name = (
                f"{row['method']}+local_llm_rewrite"
                if compressor_model is not None
                else row["method"]
            )
            if (method_name, row["id"]) in completed:
                continue
            prompt = row["prompt"]

            # Phase 2: Apply few-shot examples for extraction tasks
            if args.few_shot > 0 and build_few_shot_prompt is not None:
                source_record = row.get("source_record", {})
                constraints = source_record.get("constraints", [])
                if constraints:
                    few_shot_prefix = build_few_shot_prompt(
                        source_record, constraints, num_shots=args.few_shot
                    )
                    if few_shot_prefix:
                        prompt = few_shot_prefix + prompt

            compressor_result = {}
            compressor_gpu = None
            compressor_seconds = 0.0
            if compressor_model is not None:
                (
                    prompt,
                    compressor_input_tokens,
                    compressor_output_tokens,
                    compressor_seconds,
                    compressor_gpu,
                ) = generate_with_metrics(
                    compressor_tokenizer,
                    compressor_model,
                    REWRITE_INSTRUCTION + prompt,
                    compressor_limit,
                )
                compressor_result = {
                    "compressor_model": args.compressor_model,
                    "compressor_input_tokens": compressor_input_tokens,
                    "compressor_output_tokens": compressor_output_tokens,
                    "compressor_seconds": compressor_seconds,
                    "compressor_gpu": compressor_gpu,
                }

            # Phase 2: Use constrained decoding for extraction tasks
            constrained_extractor = None
            if args.constrained_decoding and CONSTRAINED_DECODING_AVAILABLE:
                source_record = row.get("source_record", {})
                constraints = source_record.get("constraints", [])
                if constraints and ConstrainedExtractor is not None:
                    # Initialize extractor once (reuse for all examples)
                    if constrained_extractor is None:
                        constrained_extractor = ConstrainedExtractor(
                            args.model, dtype=args.dtype, quantization=quantization,
                            model=answering_model, tokenizer=answering_tokenizer
                        )

            if constrained_extractor is not None:
                with NvidiaGpuMonitor() as monitor:
                    started = time.perf_counter()
                    prediction, input_tokens, output_tokens = constrained_extractor.extract(
                        prompt, constraints, max_new_tokens=args.max_new_tokens
                    )
                    answer_seconds = time.perf_counter() - started
                answer_gpu = monitor.metrics()
            else:
                (
                    prediction,
                    input_tokens,
                    output_tokens,
                    answer_seconds,
                    answer_gpu,
                ) = generate_with_metrics(
                    answering_tokenizer, answering_model, prompt, args.max_new_tokens
                )
            result = {
                "id": row["id"],
                "method": method_name,
                "prediction": prediction,
                "model": args.model,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "answer_seconds": answer_seconds,
                "compression_seconds": row.get("compression_seconds", 0.0),
                "end_to_end_seconds": (
                    (row.get("compression_seconds", 0.0) or 0.0)
                    + compressor_seconds
                    + answer_seconds
                ),
                "answer_gpu": answer_gpu,
                **compressor_result,
            }
            metrics = [answer_gpu]
            if compressor_gpu is not None:
                metrics.append(compressor_gpu)
                result["gpu_components"] = {
                    "compressor": compressor_gpu,
                    "answer": answer_gpu,
                }
            energy = [item["gpu_energy_joules_est"] for item in metrics]
            memory = [item["gpu_memory_peak_mib"] for item in metrics]
            result["gpu_energy_joules_est"] = (
                sum(energy) if all(value is not None for value in energy) else None
            )
            result["gpu_memory_peak_mib"] = (
                max(memory) if all(value is not None for value in memory) else None
            )
            output_file.write(json.dumps(result, ensure_ascii=False) + "\n")
            output_file.flush()
    print(f"Wrote local Transformers results to {args.output}")


if __name__ == "__main__":
    main()
