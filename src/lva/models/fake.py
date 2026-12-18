"""Stand-in models: controls for real runs, and building blocks for tests."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from lva.models.base import Generation
from lva.video import Frame


class ConstantModel:
    """Always gives the same answer and never looks at the video.

    A control: whatever this scores is what a method gets for free from the answer
    distribution alone.
    """

    def __init__(self, text: str) -> None:
        self.text = text

    def generate(
        self, frames: Sequence[Frame], prompt: str, max_new_tokens: int = 16
    ) -> Generation:
        return Generation(text=self.text, seconds=0.0)

    def describe(self) -> dict[str, Any]:
        return {"kind": "constant", "text": self.text}


class FunctionModel:
    """Answers with ``function(frames, prompt)``. For tests."""

    def __init__(self, function: Callable[[Sequence[Frame], str], str], name: str = "fn") -> None:
        self._function = function
        self._name = name
        self.calls: list[tuple[list[float], str]] = []

    def generate(
        self, frames: Sequence[Frame], prompt: str, max_new_tokens: int = 16
    ) -> Generation:
        self.calls.append(([frame.t for frame in frames], prompt))
        return Generation(text=self._function(frames, prompt), seconds=0.0)

    def describe(self) -> dict[str, Any]:
        return {"kind": "function", "name": self._name}
