"""Checks against real models. They need downloaded weights, so they only run on request::

    LVA_TEST_MODEL=HuggingFaceTB/SmolVLM2-256M-Video-Instruct \
    LVA_TEST_EMBEDDER=google/siglip2-base-patch16-224 pytest tests/test_real_models.py

Without those variables every test here is skipped, and the rest of the suite needs no
model at all.
"""

from __future__ import annotations

import os

import numpy as np
import pytest

from lva.testing import frame_picture
from lva.video import Frame

MODEL = os.environ.get("LVA_TEST_MODEL")
EMBEDDER = os.environ.get("LVA_TEST_EMBEDDER")


@pytest.fixture(scope="module")
def model():
    if not MODEL:
        pytest.skip("set LVA_TEST_MODEL to a vision-language model id to run this")
    from lva.models import load_model

    return load_model(f"hf:{MODEL}")


@pytest.fixture(scope="module")
def embedder():
    if not EMBEDDER:
        pytest.skip("set LVA_TEST_EMBEDDER to an image-text model id to run this")
    from lva.models.embed import load_embedder

    return load_embedder(f"hf:{EMBEDDER}")


def frames(count: int) -> list[Frame]:
    return [
        Frame(t=3.0 * n, image=frame_picture(37 * n + 5, size=(480, 320))) for n in range(count)
    ]


def test_frames_encoded_ahead_reproduce_pictures(model):
    assert model.can_encode
    assert model.verify_encoding() < 0.05
    pictures = frames(5)
    encoded = [model.encode(frame) for frame in pictures]
    assert [e.t for e in encoded] == [f.t for f in pictures]
    assert all(e.nbytes == encoded[0].nbytes > 0 for e in encoded)
    for prompt in ("Describe the pattern in a few words.", "Is anything white? Answer Yes or No."):
        plain = model.generate(pictures, prompt, max_new_tokens=8)
        ahead = model.generate(encoded, prompt, max_new_tokens=8)
        assert ahead.text == plain.text
        assert ahead.prompt_tokens == plain.prompt_tokens
        assert ahead.visual_tokens == plain.visual_tokens == 5 * model._tokens_per_frame
        assert ahead.completion_tokens == plain.completion_tokens
    # any subset, in any stored order of encoding, is a valid prompt
    subset = model.generate([encoded[0], encoded[3]], "Describe.", max_new_tokens=4)
    assert subset.visual_tokens == 2 * model._tokens_per_frame
    with pytest.raises(ValueError, match="not a mix"):
        model.generate([pictures[0], encoded[1]], "Describe.")


def test_embedder_gives_unit_vectors_in_one_space(embedder):
    pictures = [frame.image for frame in frames(3)]
    vectors = embedder.embed_images(pictures)
    assert vectors.ndim == 2 and vectors.shape[0] == 3 and vectors.dtype == np.float32
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-4)
    alone = embedder.embed_images(pictures[:1])[0]
    assert np.allclose(alone, vectors[0], atol=1e-4)  # batching does not change a vector
    text = embedder.embed_text("A black and white grid")
    assert text.shape == (vectors.shape[1],)
    assert np.linalg.norm(text) == pytest.approx(1.0, abs=1e-4)
    if embedder.describe()["lowercase_text"]:
        assert np.allclose(text, embedder.embed_text("a black and white grid"), atol=1e-5)
    assert np.isfinite(embedder.embed_text("word " * 400)).all()  # long text is cut, not an error
