"""Asking questions about a video of your own, and the picture of the frames used."""

from __future__ import annotations

import pytest

from lva.assistants import build_assistant
from lva.cli import main
from lva.demo import ask_video, clock, contact_sheet, parse_time
from lva.models import FunctionModel
from lva.models.embed import ThumbnailEmbedder
from lva.testing import read_frame_number

FPS = 10


def seconds_seen(frames, prompt):
    return " ".join(str(read_frame_number(frame.image) // FPS) for frame in frames)


def test_times_are_read_and_written_as_a_clock():
    assert parse_time("95") == 95.0 and parse_time("95.5") == 95.5
    assert parse_time("1:35") == 95.0 and parse_time("0:01:35") == 95.0
    assert parse_time(" 2:00 ") == 120.0
    for bad in ("", "abc", "1:", "1:2:3:4", "-5", "1:x"):
        with pytest.raises(ValueError):
            parse_time(bad)
    assert clock(95.9) == "01:35" and clock(0) == "00:00" and clock(3725) == "62:05"


def test_questions_are_asked_at_their_moments_on_one_stream(make_video):
    video = make_video("mine.mp4", seconds=30, fps=FPS)
    assistant = build_assistant(
        "memory", FunctionModel(seconds_seen), n_frames=4, recent_frames=2, capacity=8,
        embedder=ThumbnailEmbedder(), select="even",
    )  # fmt: skip
    asked = ask_video(video, [(20.0, "second question"), (6.0, "first question")], assistant)
    assert [item.question for item in asked] == ["first question", "second question"]
    first, second = asked
    assert first.at == 6.0 and first.answer.split()[-2:] == ["5", "6"]
    assert second.answer.split()[-2:] == ["19", "20"]
    for item in asked:
        assert max(item.frame_times) <= item.at and len(item.frame_times) == 4
        assert item.answer_delay_s >= 0 and item.extra["from_buffer"] == 2
    assert (first.observed_frames, second.observed_frames) == (7, 14)  # seconds 0-6, then 7-20
    # a question after the end of the video is asked at the end
    late = ask_video(video, [(500.0, "what was last?")], build_assistant(
        "reread", FunctionModel(seconds_seen), n_frames=2))  # fmt: skip
    assert late[0].at == pytest.approx(30.0, abs=0.2) and late[0].answer.split()[-1] == "29"
    with pytest.raises(ValueError, match="before the stream starts"):
        ask_video(video, [(-1.0, "?")], assistant)


def test_contact_sheet_shows_the_frames_that_were_used(make_video):
    video = make_video("mine.mp4", seconds=30, fps=FPS, size=(192, 128))
    times = [2.0, 7.0, 11.0, 24.0, 25.0]
    sheet = contact_sheet(video, times, newest=2, columns=3, cell_width=192)
    assert sheet.size == (3 * 192, 2 * (128 + 22))  # two rows of three cells, the last one empty
    for index, t in enumerate(times):
        left, top = (index % 3) * 192, (index // 3) * 150 + 22
        cell = sheet.crop((left, top, left + 192, top + 128))
        assert read_frame_number(cell) == int(t * FPS)  # the right frame, in the right cell
    plain = contact_sheet(video, [3.0], cell_width=96)
    assert plain.size == (96, 64 + 22)
    with pytest.raises(ValueError):
        contact_sheet(video, [])


def test_ask_command_prints_answers_and_saves_sheets(make_video, tmp_path, capsys):
    video = make_video("mine.mp4", seconds=20, fps=FPS)
    sheet = tmp_path / "out" / "frames"
    code = main(["ask", "--video", str(video), "--ask", "0:15", "What happened first?",
                 "--ask", "5", "What is on screen?", "--model", "constant:a clock",
                 "--embedder", "thumb", "--frames", "4", "--memory-size", "6",
                 "--sheet", str(sheet)])  # fmt: skip
    assert code == 0
    printed = capsys.readouterr().out
    assert printed.index("[00:05] What is on screen?") < printed.index("[00:15] What happened")
    assert "a clock" in printed and "(2 from memory, 2 newest)" in printed
    assert "frames at" in printed and "watched 6 new frames" in printed
    assert (tmp_path / "out" / "frames-1.jpg").is_file()
    assert (tmp_path / "out" / "frames-2.jpg").is_file()
    with pytest.raises(SystemExit, match="No such video"):
        main(
            [
                "ask",
                "--video",
                str(tmp_path / "none.mp4"),
                "--ask",
                "1",
                "?",
                "--model",
                "constant:x",
            ]
        )
    with pytest.raises(SystemExit, match="cannot read 'soon' as a time"):
        main(["ask", "--video", str(video), "--ask", "soon", "?", "--model", "constant:x"])
