"""An image-text embedding model (SigLIP, CLIP and relatives) run with Transformers.

Needs the ``hf`` extra: ``pip install "live-video-assistant[hf]"``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
from PIL import Image

from lva.models.embed import unit_rows
from lva.models.hf import _cached_revision


class TransformersEmbedder:
    def __init__(
        self,
        model_id: str,
        *,
        revision: str | None = None,
        device: str = "auto",
        dtype: str = "auto",
    ) -> None:
        import torch
        import transformers
        from transformers import AutoModel, AutoProcessor

        self._torch = torch
        self.model_id = model_id
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.device = device
        if dtype == "auto":
            dtype = "float16" if self.device.startswith("cuda") else "float32"
        self.dtype_name = dtype
        self._dtype = getattr(torch, dtype)

        self.processor = AutoProcessor.from_pretrained(model_id, revision=revision)
        self.model: Any = AutoModel.from_pretrained(model_id, revision=revision, dtype=self._dtype)
        self.model.to(self.device).eval()
        for needed in ("get_image_features", "get_text_features"):
            if not hasattr(self.model, needed):
                raise ValueError(f"{model_id} is not an image-text embedding model")
        # These models are trained on text padded to one fixed length, and need the same
        # at use; the length is the size of the text tower's position table.
        text_config = getattr(self.model.config, "text_config", None)
        self._text_length = int(getattr(text_config, "max_position_embeddings", 64))
        # Some checkpoints (SigLIP 2) were trained on lower-case text and say so in their
        # tokenizer settings, yet the tokenizer class they load leaves capitals alone.
        tokenizer = getattr(self.processor, "tokenizer", None)
        self._lowercase = bool(getattr(tokenizer, "init_kwargs", {}).get("do_lower_case"))
        self.revision = revision or _cached_revision(model_id)
        self._versions = {"torch": torch.__version__, "transformers": transformers.__version__}

    def _vectors(self, output: Any) -> np.ndarray:
        # Older library versions return the vectors, newer ones an object that holds them.
        tensor = getattr(output, "pooler_output", output)
        return unit_rows(tensor.float().cpu().numpy())

    def embed_images(self, images: Sequence[Image.Image]) -> np.ndarray:
        pictures = [image.convert("RGB") for image in images]
        inputs = self.processor(images=pictures, return_tensors="pt")
        inputs = inputs.to(self.device, dtype=self._dtype)
        with self._torch.inference_mode():
            output = self.model.get_image_features(**inputs)
        return self._vectors(output)

    def embed_text(self, text: str) -> np.ndarray:
        inputs = self.processor(
            text=[text.lower() if self._lowercase else text],
            padding="max_length",
            truncation=True,
            max_length=self._text_length,
            return_tensors="pt",
        ).to(self.device)
        with self._torch.inference_mode():
            output = self.model.get_text_features(**inputs)
        return self._vectors(output)[0]

    def describe(self) -> dict[str, Any]:
        return {
            "kind": "transformers",
            "model_id": self.model_id,
            "revision": self.revision,
            "dtype": self.dtype_name,
            "device": self.device,
            "lowercase_text": self._lowercase,
            **self._versions,
        }
