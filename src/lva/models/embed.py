"""Embedders: models that turn a picture, or a sentence, into a vector.

A memory uses the vectors for two things: to tell which frames look alike, and to find
the frames that match a question. For the second, pictures and text must land in the same
space, which is what image-text models such as SigLIP and CLIP are trained for.

Every vector an embedder returns has length 1, so the dot product of two vectors is their
cosine similarity.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from typing import Any, Protocol

import numpy as np
from PIL import Image

DEFAULT_EMBEDDER = "hf:google/siglip2-base-patch16-224"


class Embedder(Protocol):
    def embed_images(self, images: Sequence[Image.Image]) -> np.ndarray:
        """One unit vector per picture, as rows of a float32 array."""
        ...

    def embed_text(self, text: str) -> np.ndarray:
        """The unit vector of a sentence, in the same space as the pictures."""
        ...

    def describe(self) -> dict[str, Any]:
        """Settings that identify this embedder in a results file."""
        ...


def unit_rows(array: np.ndarray) -> np.ndarray:
    """Scale every row to length 1. A row of zeros becomes a row of equal values."""
    array = np.asarray(array, dtype=np.float32)
    if not np.isfinite(array).all():
        raise FloatingPointError("an embedding contains NaN or infinity")
    norms = np.linalg.norm(array, axis=-1, keepdims=True)
    flat = np.full_like(array, 1.0 / np.sqrt(array.shape[-1]))
    return np.where(norms > 1e-12, array / np.maximum(norms, 1e-12), flat)


class ThumbnailEmbedder:
    """A stand-in that needs no model: a picture's vector is its tiny grey thumbnail.

    Pictures with the same coarse layout get similar vectors, so the ``distinct`` memory
    rule works with it. Text means nothing to it: a sentence gets a fixed pseudo-random
    vector, so do not use it to select frames by question outside tests and smoke runs.
    """

    def __init__(self, side: int = 8) -> None:
        if side < 2:
            raise ValueError("side must be at least 2")
        self.side = side

    def embed_images(self, images: Sequence[Image.Image]) -> np.ndarray:
        rows = []
        for image in images:
            small = image.convert("L").resize((self.side, self.side), Image.Resampling.BOX)
            pixels = np.asarray(small, dtype=np.float32).reshape(-1)
            rows.append(pixels - pixels.mean())  # brightness alone is not content
        return unit_rows(np.stack(rows))

    def embed_text(self, text: str) -> np.ndarray:
        seed = int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")
        vector = np.random.default_rng(seed).standard_normal(self.side * self.side)
        return unit_rows(vector[None, :])[0]

    def describe(self) -> dict[str, Any]:
        return {"kind": "thumbnail", "side": self.side}


def load_embedder(spec: str, **options: Any) -> Embedder:
    """Build an embedder from a spec.

    * ``hf:<model id>[@<revision>]`` runs an image-text model from the Hugging Face hub in
      this process. Options: ``device``, ``dtype``.
    * ``thumb`` is :class:`ThumbnailEmbedder`: no download, no understanding of text.
    """
    kind, _, rest = spec.partition(":")
    given = {key: value for key, value in options.items() if value is not None}
    if kind == "hf" and rest:
        from lva.models.hf_embed import TransformersEmbedder

        model_id, _, revision = rest.partition("@")
        allowed = {k: v for k, v in given.items() if k in ("device", "dtype")}
        return TransformersEmbedder(model_id, revision=revision or None, **allowed)
    if spec == "thumb":
        return ThumbnailEmbedder()
    raise ValueError(f"unknown embedder spec {spec!r}; use hf:<model id> or thumb")
