"""The reader must hand back exactly the frame that is on screen at a requested time."""

from __future__ import annotations

import random
import shutil
import subprocess

import pytest
from PIL import Image, ImageChops, ImageStat

from lva.testing import frame_picture, read_frame_number, write_test_video
from lva.video import FutureFrameError, Recording, VideoReader, uniform_times

FPS = 10
VARIANTS = {
    "reordered frames": dict(codec="libx264", gop=12, bframes=2),
    "one keyframe only": dict(codec="libx264", gop=250, bframes=0),
    "mpeg4": dict(codec="mpeg4", gop=12, bframes=0),
    "stream starts late": dict(codec="libx264", gop=12, bframes=2, first_pts=50),
    "dropped frames": dict(codec="libx264", gop=12, bframes=2, skip={3, 4, 5, 40, 41, 77}),
}


def on_screen(t: float, present: list[int]) -> int:
    """The frame number that should be showing at time t."""
    return max(k for k in present if k / FPS <= t + 1e-6)


def test_the_pattern_survives_a_round_trip():
    for number in (0, 1, 7, 100, 4095):
        assert read_frame_number(frame_picture(number)) == number
    with pytest.raises(ValueError):
        read_frame_number(Image.new("RGB", (96, 64), "white"))


@pytest.mark.parametrize("variant", VARIANTS)
def test_every_time_maps_to_the_right_frame(make_video, variant):
    options = VARIANTS[variant]
    path = make_video(seconds=12, fps=FPS, **options)
    present = [k for k in range(120) if k not in options.get("skip", ())]
    with VideoReader(path) as reader:
        for k in present:  # in order
            frame = reader.frame_at_or_before(k / FPS)
            assert read_frame_number(frame.image) == k
            assert frame.t == pytest.approx(k / FPS)
        rng = random.Random(0)
        for _ in range(200):  # jumping around, between frames and past the end
            t = rng.uniform(0, 14)
            frame = reader.frame_at_or_before(t)
            want = on_screen(t, present)
            assert read_frame_number(frame.image) == want
            assert frame.t == pytest.approx(want / FPS)
            assert frame.t <= t + 1e-6


def test_frames_at_returns_distinct_frames_in_time_order(make_video):
    path = make_video(seconds=12, fps=FPS)
    with VideoReader(path) as reader:
        frames = reader.frames_at([5.0, 0.0, 5.04, 2.5, 11.9, 30.0])
        assert [read_frame_number(f.image) for f in frames] == [0, 25, 50, 119]
        assert reader.frames_at([]) == []
        assert reader.frame_at_or_before(-1.0) is None


def test_stream_delivers_what_a_camera_would(make_video):
    path = make_video(seconds=12, fps=FPS, skip={20, 21})
    present = [k for k in range(120) if k not in (20, 21)]
    with VideoReader(path) as reader:
        got = [read_frame_number(f.image) for f in reader.stream(2.0, end=6.0)]
        assert got == [on_screen(tick / 2, present) for tick in range(13)]
        assert got[4] == 19  # the 2.0 s tick falls in the gap and shows the last frame before it
        assert [read_frame_number(f.image) for f in reader.stream(FPS)] == present
        with pytest.raises(ValueError):
            next(reader.stream(0))


def test_duration_and_info(make_video):
    with VideoReader(make_video(seconds=12, fps=FPS)) as reader:
        assert reader.duration == pytest.approx(12.0, abs=0.11)
        assert reader.info["width"] == 96 and reader.info["height"] == 64


def test_max_side_downsizes_and_keeps_the_picture(make_video):
    path = make_video(seconds=2, fps=FPS, size=(192, 128))
    with VideoReader(path, max_side=48) as reader:
        frame = reader.frame_at_or_before(1.3)
        assert frame.image.size == (48, 32)
        assert read_frame_number(frame.image) == 13


def test_a_file_without_video_is_rejected(tmp_path):
    path = tmp_path / "empty.mp4"
    path.write_bytes(b"not a video")
    with pytest.raises(Exception):  # noqa: B017 - PyAV raises its own error types
        VideoReader(path)


@pytest.mark.parametrize("angle", [90, 180, 270])
def test_sideways_video_comes_out_upright(tmp_path, angle):
    """Compare with what ffmpeg itself shows for a clip that carries a rotation flag."""
    if shutil.which("ffmpeg") is None:
        pytest.skip("needs the ffmpeg command")
    plain, turned, shown = tmp_path / "plain.mp4", tmp_path / "turned.mp4", tmp_path / "ref.png"
    write_test_video(plain, seconds=2, fps=FPS)
    flag = ["ffmpeg", "-v", "error", "-y", "-display_rotation", str(angle), "-i", str(plain)]
    if subprocess.run([*flag, "-c", "copy", str(turned)], capture_output=True).returncode:
        pytest.skip("this ffmpeg cannot write a rotation flag")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(turned), "-frames:v", "1", str(shown)],
        check=True,
    )
    reference = Image.open(shown).convert("L")
    with VideoReader(turned) as reader:
        ours = reader.frame_at_or_before(0.0).image.convert("L")
    assert ours.size == reference.size
    assert ImageStat.Stat(ImageChops.difference(ours, reference)).mean[0] < 2.0


def test_a_recording_never_shows_the_future(make_video):
    with VideoReader(make_video(seconds=12, fps=FPS)) as reader:
        recording = Recording(reader)
        recording.advance(4.0)
        assert [read_frame_number(f.image) for f in recording.frames_at([0.0, 4.0])] == [0, 40]
        with pytest.raises(FutureFrameError):
            recording.frames_at([1.0, 4.1])
        with pytest.raises(ValueError):
            recording.advance(3.0)
        assert recording.decode_seconds > 0


def test_uniform_times():
    assert uniform_times(0, 9, 4) == [0, 3, 6, 9]
    assert uniform_times(0, 9, 1) == [9]
    assert uniform_times(4, 8, 2, "midpoints") == [5, 7]
    assert uniform_times(0, 9, 0) == []
    assert uniform_times(2, 2, 3) == [2, 2, 2]
    with pytest.raises(ValueError):
        uniform_times(0, 9, 4, "random")
    with pytest.raises(ValueError):
        uniform_times(5, 1, 2)
