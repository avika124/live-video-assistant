"""Repairing published video settings that do not fit the model. Needs no model or torch."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from lva.models.hf import _fix_video_settings

IMAGE = {"image_mean": [0.485, 0.456, 0.406], "image_std": [0.229, 0.224, 0.225]}
VIDEO = {"image_mean": [0.481, 0.458, 0.408], "image_std": [0.269, 0.261, 0.276]}


def parts(video_size, image_size, encoder_size):
    processor = SimpleNamespace(
        video_processor=SimpleNamespace(size=video_size, **VIDEO),
        image_processor=SimpleNamespace(size=image_size, **IMAGE),
    )
    return processor, SimpleNamespace(vision_config=SimpleNamespace(image_size=encoder_size))


@pytest.mark.parametrize("encoder_size", [448, [448, 448]])
@pytest.mark.parametrize("wrap", [dict, lambda size: SimpleNamespace(**size)])
def test_a_video_size_that_does_not_fit_the_encoder_is_replaced(encoder_size, wrap):
    right = wrap({"height": 448, "width": 448})
    processor, config = parts(wrap({"height": 384, "width": 384}), right, encoder_size)
    assert _fix_video_settings(processor, config) == {"size": [448, 448], **IMAGE}
    assert processor.video_processor.size == right
    assert processor.video_processor.image_mean == IMAGE["image_mean"]
    assert processor.video_processor.image_std == IMAGE["image_std"]
    assert _fix_video_settings(processor, config) is None  # nothing left to do


@pytest.mark.parametrize(
    ("video_size", "image_size"),
    [
        ({"height": 448, "width": 448}, {"height": 448, "width": 448}),  # already fits
        ({"longest_edge": 384}, {"longest_edge": 1536}),  # SmolVLM2: not a fixed size
        ({"height": 384, "width": 384}, {"height": 224, "width": 224}),  # no known good size
    ],
)
def test_other_settings_are_left_alone(video_size, image_size):
    processor, config = parts(video_size, image_size, 448)
    assert _fix_video_settings(processor, config) is None
    assert processor.video_processor.size == video_size
    assert processor.video_processor.image_mean == VIDEO["image_mean"]


def test_a_processor_without_video_is_left_alone():
    config = SimpleNamespace(vision_config=SimpleNamespace(image_size=448))
    assert _fix_video_settings(SimpleNamespace(image_processor=None), config) is None
