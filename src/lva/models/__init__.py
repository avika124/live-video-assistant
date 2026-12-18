"""Model adapters. :func:`load_model` builds one from a short text spec."""

from __future__ import annotations

from typing import Any

from lva.models.base import Generation, Model
from lva.models.fake import ConstantModel, FunctionModel

__all__ = ["ConstantModel", "FunctionModel", "Generation", "Model", "load_model"]


def load_model(spec: str, **options: Any) -> Model:
    """Build a model from a spec.

    * ``hf:<model id>[@<revision>]`` runs a Hugging Face model in this process.
      Options: ``device``, ``dtype``, ``frames_as``.
    * ``openai:<model name>`` calls an OpenAI-compatible server. Option: ``base_url``
      (required), ``label_times``.
    * ``constant:<text>`` always answers ``<text>``; a control that never sees the video.
    """
    kind, _, rest = spec.partition(":")
    given = {key: value for key, value in options.items() if value is not None}
    if kind == "hf" and rest:
        from lva.models.hf import TransformersModel

        model_id, _, revision = rest.partition("@")
        allowed = {k: v for k, v in given.items() if k in ("device", "dtype", "frames_as")}
        return TransformersModel(model_id, revision=revision or None, **allowed)
    if kind == "openai" and rest:
        from lva.models.openai_compat import OpenAICompatModel

        if "base_url" not in given:
            raise ValueError("an openai: model needs --base-url")
        allowed = {k: v for k, v in given.items() if k in ("base_url", "label_times")}
        return OpenAICompatModel(rest, **allowed)
    if kind == "constant":
        return ConstantModel(rest)
    raise ValueError(
        f"unknown model spec {spec!r}; use hf:<model id>, openai:<model name> or constant:<text>"
    )
