"""A model behind an OpenAI-compatible HTTP API, such as a vLLM server or a hosted service.

Frames are sent as JPEG images in one chat message, in time order, followed by the prompt.
Only the standard library is used. The API key is read from the ``LVA_API_KEY`` environment
variable (or ``OPENAI_API_KEY``) and is never written to a results file or a log.
"""

from __future__ import annotations

import base64
import io
import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Sequence
from typing import Any

from lva.models.base import Generation
from lva.video import Frame

_RETRY_STATUS = {408, 409, 425, 429, 500, 502, 503, 504}


class ModelRequestError(RuntimeError):
    """The server refused the request or kept failing."""


def _data_url(frame: Frame, quality: int) -> str:
    buffer = io.BytesIO()
    frame.image.convert("RGB").save(buffer, format="JPEG", quality=quality)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


class OpenAICompatModel:
    def __init__(
        self,
        model: str,
        base_url: str,
        *,
        api_key: str | None = None,
        timeout: float = 300.0,
        retries: int = 4,
        jpeg_quality: int = 90,
        label_times: bool = False,
        seed: int = 0,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self._api_key = api_key or os.environ.get("LVA_API_KEY") or os.environ.get("OPENAI_API_KEY")
        self.timeout = timeout
        self.retries = retries
        self.jpeg_quality = jpeg_quality
        self.label_times = label_times
        self.seed = seed

    def _messages(self, frames: Sequence[Frame], prompt: str) -> list[dict[str, Any]]:
        content: list[dict[str, Any]] = []
        for frame in frames:
            if self.label_times:
                content.append({"type": "text", "text": f"Frame at {frame.t:.1f} s:"})
            content.append(
                {"type": "image_url", "image_url": {"url": _data_url(frame, self.jpeg_quality)}}
            )
        content.append({"type": "text", "text": prompt})
        return [{"role": "user", "content": content}]

    def generate(
        self, frames: Sequence[Frame], prompt: str, max_new_tokens: int = 16
    ) -> Generation:
        started = time.perf_counter()
        body = json.dumps(
            {
                "model": self.model,
                "messages": self._messages(frames, prompt),
                "max_tokens": max_new_tokens,
                "temperature": 0,
                "seed": self.seed,
            }
        ).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        reply = self._post(body, headers)
        try:
            text = reply["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as error:
            raise ModelRequestError(f"unexpected reply shape: {str(reply)[:200]}") from error
        usage = reply.get("usage") or {}
        return Generation(
            text=text.strip(),
            seconds=time.perf_counter() - started,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
        )

    def _post(self, body: bytes, headers: dict[str, str]) -> dict[str, Any]:
        url = self.base_url + "/chat/completions"
        last = "no attempt made"
        for attempt in range(self.retries + 1):
            if attempt:
                time.sleep(min(2.0 ** (attempt - 1), 30.0))
            request = urllib.request.Request(url, data=body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as error:
                detail = error.read().decode("utf-8", "replace")[:300]
                last = f"HTTP {error.code}: {detail}"
                if error.code not in _RETRY_STATUS:
                    break
            except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
                last = f"{type(error).__name__}: {error}"
            except json.JSONDecodeError as error:
                last = f"reply was not JSON: {error}"
        raise ModelRequestError(f"request to {url} failed: {last}")

    def describe(self) -> dict[str, Any]:
        return {
            "kind": "openai-compatible",
            "model": self.model,
            "base_url": self.base_url,
            "jpeg_quality": self.jpeg_quality,
            "label_times": self.label_times,
            "seed": self.seed,
        }
