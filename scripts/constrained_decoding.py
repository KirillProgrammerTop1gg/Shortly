"""Constrained decoding for structured extraction using Outlines."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

try:
    import outlines
    from outlines.models import from_transformers
    from outlines.generator import Generator, JsonSchema
    CONSTRAINED_DECODING_AVAILABLE = True
except ImportError:
    outlines = None
    from_transformers = None
    Generator = None
    JsonSchema = None
    CONSTRAINED_DECODING_AVAILABLE = False


def build_extraction_schema(constraints: list[str]) -> dict[str, Any]:
    """Build JSON schema based on extraction constraints.

    Args:
        constraints: List of constraint strings from dataset.

    Returns:
        JSON schema dict for Outlines constrained generation.
    """
    # Base schema for extraction tasks
    schema = {
        "type": "object",
        "properties": {},
        "required": [],
        "additionalProperties": False,
    }

    # Map constraints to schema properties
    constraint_map = {
        "valid_json": {},  # Handled by Outlines
        "valid_json_dict": {},
        "include_name_and_price": {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "price_uah": {"type": "number"},
                    },
                    "required": ["name", "price_uah"],
                    "additionalProperties": False,
                },
            }
        },
        "preserve_order_id": {
            "order_id": {"type": "string"},
        },
        "exclude_delivery_from_items": {},
        "include_quantity": {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "quantity": {"type": "integer"},
                        "unit_price_uah": {"type": "number"},
                    },
                    "required": ["name", "quantity", "unit_price_uah"],
                    "additionalProperties": False,
                },
            }
        },
        "preserve_exact_values": {},
        "do_not_infer_missing_information": {},
        "omit_duration": {},
        "exclude_negated_action": {
            "tasks": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "action": {"type": "string"},
                        "deadline": {"type": "string"},
                    },
                    "required": ["action", "deadline"],
                    "additionalProperties": False,
                },
            }
        },
        "preserve_deadlines": {},
        "preserve_dates": {
            "origin_city": {"type": "string"},
            "sent_date": {"type": "string"},
            "recipient": {"type": "string"},
            "delivery_date": {"type": "string"},
        },
        "omit_weight": {},
        "exclude_unavailable_items": {},
    }

    # Merge properties from all constraints
    for constraint in constraints:
        if constraint in constraint_map:
            schema["properties"].update(constraint_map[constraint])

    # If no specific properties, allow flexible object
    if not schema["properties"]:
        schema["additionalProperties"] = True

    return schema


class ConstrainedExtractor:
    """Wrapper for Outlines constrained JSON generation."""

    def __init__(
        self,
        model_path: str | None = None,
        dtype: str = "auto",
        quantization: str | None = None,
        model: Any = None,
        tokenizer: Any = None,
    ):
        """Initialize constrained extractor.

        Args:
            model_path: Path to local HF model (if not providing model/tokenizer directly).
            dtype: Model dtype (auto, float32, bfloat16, float16).
            quantization: Quantization method (none, 4bit, 8bit).
            model: Pre-loaded model (optional, for reuse).
            tokenizer: Pre-loaded tokenizer (optional, for reuse).
        """
        if not CONSTRAINED_DECODING_AVAILABLE:
            raise RuntimeError("Outlines not installed. Run: pip install outlines")

        self.model_path = model_path
        self.dtype = dtype
        self.quantization = quantization
        self._model = None
        self._tokenizer = None
        self._provided_model = model
        self._provided_tokenizer = tokenizer

    def _load_model(self):
        """Load model with Outlines Transformers wrapper."""
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        if self._provided_model is not None and self._provided_tokenizer is not None:
            # Use provided model/tokenizer
            model = self._provided_model
            tokenizer = self._provided_tokenizer
        else:
            # Load from path
            tokenizer = AutoTokenizer.from_pretrained(
                self.model_path, local_files_only=True, trust_remote_code=False
            )

            model_kwargs = {
                "local_files_only": True,
                "trust_remote_code": False,
            }

            if self.quantization == "4bit":
                from transformers import BitsAndBytesConfig
                model_kwargs["quantization_config"] = BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_compute_dtype=torch.float16,
                    bnb_4bit_use_double_quant=True,
                    bnb_4bit_quant_type="nf4",
                )
                model_kwargs["device_map"] = "auto"
            elif self.quantization == "8bit":
                from transformers import BitsAndBytesConfig
                model_kwargs["quantization_config"] = BitsAndBytesConfig(load_in_8bit=True)
                model_kwargs["device_map"] = "auto"
            else:
                dtype_map = {
                    "auto": "auto",
                    "float32": torch.float32,
                    "bfloat16": torch.bfloat16,
                    "float16": torch.float16,
                }
                model_kwargs["dtype"] = dtype_map[self.dtype]
                if torch.cuda.is_available():
                    model_kwargs["device_map"] = "auto"

            model = AutoModelForCausalLM.from_pretrained(self.model_path, **model_kwargs)
            model.eval()

        # Wrap with Outlines new API
        self._model = from_transformers(model, tokenizer)
        self._tokenizer = tokenizer

    def extract(
        self,
        prompt: str,
        constraints: list[str],
        max_new_tokens: int = 512,
    ) -> tuple[str, int, int]:
        """Generate constrained JSON output.

        Args:
            prompt: Input prompt.
            constraints: List of constraint strings.
            max_new_tokens: Maximum tokens to generate.

        Returns:
            Tuple of (json_string, input_tokens, output_tokens).
        """
        if self._model is None:
            self._load_model()

        schema = build_extraction_schema(constraints)
        json_schema = JsonSchema(schema)
        generator = Generator(self._model, output_type=json_schema)

        # Generate with Outlines (pass max_new_tokens via inference_kwargs)
        result = generator(prompt, max_new_tokens=max_new_tokens)

        # Count tokens
        input_tokens = len(self._tokenizer.encode(prompt))
        output_tokens = len(self._tokenizer.encode(result))

        # Result is already a JSON string from the generator
        return result, input_tokens, output_tokens


def extract_with_constraints(
    model_path: str,
    prompt: str,
    constraints: list[str],
    max_new_tokens: int = 512,
    dtype: str = "auto",
    quantization: str | None = None,
) -> tuple[str, int, int]:
    """Convenience function for one-off constrained extraction.

    Args:
        model_path: Path to local HF model.
        prompt: Input prompt.
        constraints: List of constraint strings.
        max_new_tokens: Maximum tokens to generate.
        dtype: Model dtype.
        quantization: Quantization method.

    Returns:
        Tuple of (json_string, input_tokens, output_tokens).
    """
    extractor = ConstrainedExtractor(model_path, dtype, quantization)
    return extractor.extract(prompt, constraints, max_new_tokens)