"""Synthetic videos whose every frame says which frame it is.

Each frame shows a 4 x 4 grid of black and white cells: twelve cells spell the frame number
in binary and four carry a checksum. A test can therefore ask the reader for "the frame at
second 3.2" and check the picture it got back really is that frame, which catches seeking
and off-by-one mistakes that a timestamp alone would hide.

Used by the test suite; kept in the package so anyone can build a tiny video to try the
harness without downloading a benchmark.
"""

from __future__ import annotations

from collections.abc import Collection
from fractions import Fraction
from pathlib import Path
from typing import Any

import av
from PIL import Image, ImageDraw, ImageStat

GRID = 4
INDEX_BITS = 12
CHECK_MODULUS = 13  # fits in the four remaining cells
MAX_FRAMES = 2**INDEX_BITS


def frame_picture(index: int, size: tuple[int, int] = (96, 64)) -> Image.Image:
    """The picture for frame number ``index``."""
    if not 0 <= index < MAX_FRAMES:
        raise ValueError(f"frame number must be in [0, {MAX_FRAMES})")
    code = index | ((index % CHECK_MODULUS) << INDEX_BITS)
    width, height = size
    cell_w, cell_h = width // GRID, height // GRID
    image = Image.new("RGB", size, "black")
    draw = ImageDraw.Draw(image)
    for bit in range(GRID * GRID):
        if code >> bit & 1:
            col, row = bit % GRID, bit // GRID
            x0, y0 = col * cell_w, row * cell_h
            draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], fill="white")
    return image


def read_frame_number(image: Image.Image) -> int:
    """The frame number a picture made by :func:`frame_picture` encodes.

    Works after lossy compression and resizing. Raises ValueError when the checksum does
    not match, which means the picture is damaged or is not one of ours.
    """
    gray = image.convert("L")
    width, height = gray.size
    cell_w, cell_h = width / GRID, height / GRID
    code = 0
    for bit in range(GRID * GRID):
        col, row = bit % GRID, bit // GRID
        # Average the middle half of the cell, away from blurred edges.
        box = (
            int((col + 0.25) * cell_w),
            int((row + 0.25) * cell_h),
            max(int((col + 0.75) * cell_w), int((col + 0.25) * cell_w) + 1),
            max(int((row + 0.75) * cell_h), int((row + 0.25) * cell_h) + 1),
        )
        if ImageStat.Stat(gray.crop(box)).mean[0] > 127:
            code |= 1 << bit
    index = code & (MAX_FRAMES - 1)
    if code >> INDEX_BITS != index % CHECK_MODULUS:
        raise ValueError("picture does not carry a valid frame number")
    return index


def write_test_video(
    path: str | Path,
    *,
    seconds: float,
    fps: int = 10,
    size: tuple[int, int] = (96, 64),
    codec: str = "libx264",
    gop: int = 12,
    bframes: int = 2,
    first_pts: int = 0,
    skip: Collection[int] = (),
) -> int:
    """Write a test video and return how many frames it holds.

    Frame ``k`` is shown at ``k / fps`` seconds. ``gop`` is the distance between keyframes
    and ``bframes`` the number of out-of-order frames between references, so seeking and
    reordering are both exercised. ``first_pts`` shifts every timestamp, like a file whose
    stream does not start at zero. Frame numbers in ``skip`` are left out, which makes the
    frame rate variable.
    """
    count = round(seconds * fps)
    if count > MAX_FRAMES:
        raise ValueError(f"at most {MAX_FRAMES} frames")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with av.open(str(path), "w") as container:
        stream: Any = container.add_stream(codec, rate=fps)
        context = stream.codec_context
        context.width, context.height = size
        context.pix_fmt = "yuv420p"
        context.time_base = Fraction(1, fps)
        context.gop_size = gop
        context.max_b_frames = bframes
        if codec == "libx264":
            context.options = {"crf": "16", "preset": "veryfast"}
        else:
            context.bit_rate = 600_000
        written = 0
        for index in range(count):
            if index in skip:
                continue
            frame = av.VideoFrame.from_image(frame_picture(index, size))
            frame.pts = first_pts + index
            for packet in stream.encode(frame):
                container.mux(packet)
            written += 1
        for packet in stream.encode():
            container.mux(packet)
    return written
