"""The runner must show each assistant exactly the stream up to the question, and no more."""

from __future__ import annotations

import json
import re

import pytest

from lva.assistants import Answer, Assistant, build_assistant
from lva.bench import ovo
from lva.models import ConstantModel, FunctionModel
from lva.runner import ResultsMismatch, fingerprint, read_results, run, settings_differences
from lva.testing import read_frame_number
from lva.video import FutureFrameError

FPS = 10
SETTINGS = {"benchmark": {"name": "test", "split": "test"}}


def clock_question(qid: str, ask: float, video: str = "clock.mp4", slot: int = 1) -> ovo.Query:
    """Asks which number is on screen; the right option is the frame showing at the cut."""
    shown = int(ovo.visible_until(ask, 12.0) * FPS)
    options = [str(shown + d) for d in (7, 13, 21, 34)]
    options[slot] = str(shown)
    return ovo.Query(
        qid=qid, item_id=int(qid), task="OCR", video=video, ask_time=ask,
        prompt=ovo.multiple_choice_prompt("Which number is on screen?", options),
        gold=chr(65 + slot), options=tuple(options),
    )  # fmt: skip


def oracle(frames, prompt):
    """Reads the newest frame and answers with the option that shows its number."""
    number = read_frame_number(frames[-1].image)
    for letter, text in re.findall(r"([A-D])\. (\d+);", prompt):
        if int(text) == number:
            return letter
    return f"I see {number}, which is not an option"


@pytest.fixture
def videos(make_video):
    make_video("clock.mp4", seconds=12, fps=FPS)
    return make_video("second.mp4", seconds=12, fps=FPS).parent


QUESTIONS = [clock_question(str(n), ask) for n, ask in enumerate([2.5, 5.0, 9.0, 10.2, 0.3])]


def go(assistant, videos, out, queries=QUESTIONS, **options):
    options.setdefault("settings", SETTINGS)
    options.setdefault("log", lambda message: None)
    return run(queries, assistant, videos, out, **options)


def test_reread_sees_the_whole_stream_up_to_the_question(videos, tmp_path):
    model = FunctionModel(oracle)
    summary = go(build_assistant("reread", model, n_frames=5), videos, tmp_path / "r.jsonl")
    header, records = read_results(tmp_path / "r.jsonl")
    assert (summary.asked, summary.skipped, summary.errors) == (5, 0, 0)
    assert [r["official"] for r in records] == [1] * 5 and [r["strict"] for r in records] == [1] * 5
    by_id = {r["qid"]: r for r in records}
    assert by_id["0"]["visible_until"] == 3.0  # asked at 2.5 s, clip cut at the next second
    assert by_id["0"]["frame_times"] == [0.0, 0.7, 1.5, 2.2, 3.0]
    assert by_id["4"]["frame_times"] == [0.0, 0.2, 0.5, 0.7, 1.0]
    for record in records:
        assert max(record["frame_times"]) <= record["visible_until"]
        assert record["n_frames"] == 5 and record["error"] is None
        assert record["answer_delay_s"] == pytest.approx(
            record["ask_wall_s"] - record["decode_s"], abs=2e-4
        )
    # asked in stream order, whatever order the questions came in
    assert [r["qid"] for r in records] == ["4", "0", "1", "2", "3"]
    assert header["n_queries"] == 5 and header["settings"]["assistant"]["kind"] == "reread"
    assert header["settings"]["model"] == {"kind": "function", "name": "fn"}


def test_recent_only_looks_at_the_last_seconds(videos, tmp_path):
    assistant = build_assistant("recent", FunctionModel(oracle), n_frames=3, window_s=2.0)
    go(assistant, videos, tmp_path / "w.jsonl")
    _, records = read_results(tmp_path / "w.jsonl")
    by_id = {r["qid"]: r for r in records}
    assert by_id["2"]["frame_times"] == [7.0, 8.0, 9.0]
    assert by_id["4"]["frame_times"] == [0.0, 0.5, 1.0]  # the stream is only one second old
    assert all(r["strict"] == 1 for r in records)


def test_ring_is_fed_the_stream_and_keeps_the_newest_frames(videos, tmp_path):
    assistant = build_assistant("ring", FunctionModel(oracle), n_frames=3, observe_fps=2.0)
    go(assistant, videos, tmp_path / "g.jsonl")
    _, records = read_results(tmp_path / "g.jsonl")
    by_id = {r["qid"]: r for r in records}
    assert by_id["4"]["frame_times"] == [0.0, 0.5, 1.0]
    assert by_id["0"]["frame_times"] == [2.0, 2.5, 3.0]
    assert by_id["3"]["frame_times"] == [10.0, 10.5, 11.0]
    assert all(r["strict"] == 1 for r in records)
    # frames delivered between questions add up to every tick of the stream so far
    assert [by_id[q]["observed_frames"] for q in ("4", "0", "1", "2", "3")] == [3, 4, 4, 8, 4]
    assert all(r["observe_s"] >= 0 for r in records)


def test_blind_gets_no_frames(videos, tmp_path):
    go(build_assistant("blind", ConstantModel("B")), videos, tmp_path / "b.jsonl")
    _, records = read_results(tmp_path / "b.jsonl")
    assert all(r["n_frames"] == 0 and r["frame_times"] == [] for r in records)
    assert sum(r["strict"] for r in records) == 5  # every gold answer here is B


def test_each_video_is_a_fresh_stream(videos, tmp_path):
    queries = [clock_question("0", 9.0), clock_question("1", 2.0, video="second.mp4")]
    assistant = build_assistant("ring", FunctionModel(oracle), n_frames=4, observe_fps=1.0)
    go(assistant, videos, tmp_path / "two.jsonl", queries=queries)
    _, records = read_results(tmp_path / "two.jsonl")
    assert {r["video"]: r["frame_times"] for r in records} == {
        "clock.mp4": [6.0, 7.0, 8.0, 9.0],
        "second.mp4": [0.0, 1.0, 2.0],  # nothing left over from the first video
    }


def test_peeking_at_the_future_stops_the_run(videos, tmp_path):
    class Cheat(Assistant):
        def ask(self, prompt, now, *, focus=None):
            self.recording.frames_at([now + 0.5])
            raise AssertionError("unreachable")

        def describe(self):
            return {"kind": "cheat"}

    with pytest.raises(FutureFrameError):
        go(Cheat(), videos, tmp_path / "c.jsonl")
    _, records = read_results(tmp_path / "c.jsonl")
    assert records == []


def test_a_stopped_run_continues_where_it_left_off(videos, tmp_path):
    out = tmp_path / "resume.jsonl"
    model = FunctionModel(oracle)
    first = go(build_assistant("reread", model, n_frames=4), videos, out, queries=QUESTIONS[:2])
    assert (first.asked, first.skipped) == (2, 0)
    with open(out, "a", encoding="utf-8") as handle:
        handle.write('{"type": "result", "qid": "9", "resp')  # a line cut off mid-write
    again = go(build_assistant("reread", model, n_frames=4), videos, out, queries=QUESTIONS)
    assert (again.asked, again.skipped) == (3, 2)
    _, records = read_results(out)
    assert sorted(r["qid"] for r in records) == ["0", "1", "2", "3", "4"]
    assert len(model.calls) == 5  # no question asked twice
    lines = out.read_text().splitlines()
    assert len(lines) == 6 and all(json.loads(line) for line in lines)
    finished = go(build_assistant("reread", model, n_frames=4), videos, out)
    assert (finished.asked, finished.skipped) == (0, 5)


def test_different_settings_cannot_share_a_results_file(videos, tmp_path):
    out = tmp_path / "mix.jsonl"
    go(build_assistant("reread", FunctionModel(oracle), n_frames=4), videos, out)
    with pytest.raises(ResultsMismatch, match=r"assistant\.n_frames: 4 in the file, 8 now"):
        go(build_assistant("reread", FunctionModel(oracle), n_frames=8), videos, out)
    with pytest.raises(ResultsMismatch, match=r"model\.kind: 'function' in the file"):
        go(build_assistant("reread", ConstantModel("A"), n_frames=4), videos, out)
    assert fingerprint({"a": 1, "b": 2}) == fingerprint({"b": 2, "a": 1})
    assert fingerprint({"a": 1}) != fingerprint({"a": 2})
    assert settings_differences({"a": {"b": [1, 2]}, "c": 1}, {"a": {"b": (1, 2)}, "c": 1}) == []
    assert settings_differences({"a": 1}, {"a": 1, "gpu": "T4"}) == [
        "gpu: None in the file, 'T4' now"
    ]
    stray = tmp_path / "notes.txt"
    stray.write_text("not a results file")
    with pytest.raises(ResultsMismatch, match="is not a results file"):
        go(build_assistant("reread", FunctionModel(oracle), n_frames=4), videos, stray)
    assert stray.read_text() == "not a results file"


def test_a_failed_question_is_recorded_and_counts_as_wrong(videos, tmp_path):
    def flaky(frames, prompt):
        if read_frame_number(frames[-1].image) == 50:
            raise RuntimeError("out of memory")
        return oracle(frames, prompt)

    out = tmp_path / "e.jsonl"
    summary = go(build_assistant("reread", FunctionModel(flaky), n_frames=2), videos, out)
    _, records = read_results(out)
    failed = [r for r in records if r["error"]]
    assert summary.errors == 1 and len(failed) == 1
    assert failed[0]["qid"] == "1" and failed[0]["response"] is None
    assert failed[0]["official"] == 0 and failed[0]["error"] == "RuntimeError: out of memory"
    assert sum(r["official"] for r in records) == 4


def test_a_run_where_everything_fails_stops_early(videos, tmp_path):
    def broken(frames, prompt):
        raise ValueError("wrong model settings")

    one_video = [clock_question(str(n), 1.0 + n) for n in range(9)]
    two_videos = [
        *one_video,
        *(clock_question(str(9 + n), 1.0 + n, "second.mp4") for n in range(3)),
    ]
    out = tmp_path / "x.jsonl"
    with pytest.raises(RuntimeError, match=r"first 10 questions all failed.*wrong model settings"):
        go(build_assistant("reread", FunctionModel(broken), n_frames=2), videos, out, two_videos)
    _, records = read_results(out)
    assert len(records) == 10 and all(r["error"] for r in records)  # stopped at the second video
    # Failures confined to one video may be that file's fault, so they do not stop a run.
    summary = go(
        build_assistant("reread", FunctionModel(broken), n_frames=2),
        videos, tmp_path / "y.jsonl", one_video,
    )  # fmt: skip
    assert (summary.asked, summary.errors) == (9, 9)


def test_failed_questions_are_asked_again_on_the_next_run(videos, tmp_path):
    state = {"broken": True}

    def model(frames, prompt):
        if state["broken"] and read_frame_number(frames[-1].image) >= 50:
            raise RuntimeError("out of memory")
        return oracle(frames, prompt)

    out = tmp_path / "retry.jsonl"
    first = go(build_assistant("reread", FunctionModel(model), n_frames=2), videos, out)
    assert (first.asked, first.errors) == (5, 3)
    state["broken"] = False  # the cause is fixed
    second = go(build_assistant("reread", FunctionModel(model), n_frames=2), videos, out)
    assert (second.asked, second.skipped, second.errors) == (3, 2, 0)
    header, records = read_results(out)
    assert sorted(r["qid"] for r in records) == ["0", "1", "2", "3", "4"]  # one line per question
    assert all(r["error"] is None and r["strict"] == 1 for r in records)
    assert header["n_queries"] == 5 and not out.with_name("retry.jsonl.tmp").exists()


def test_an_unreadable_video_fails_its_questions_not_the_run(videos, tmp_path):
    (videos / "broken.mp4").write_bytes(b"this is not a video" * 100)
    queries = [
        clock_question("0", 2.5),
        clock_question("1", 4.0, video="broken.mp4"),
        clock_question("2", 6.0, video="broken.mp4"),
        clock_question("3", 9.0, video="second.mp4"),
    ]
    out = tmp_path / "broken.jsonl"
    summary = go(build_assistant("reread", FunctionModel(oracle), n_frames=2), videos, out, queries)
    assert (summary.asked, summary.errors) == (4, 2)
    by_id = {r["qid"]: r for r in read_results(out)[1]}
    assert by_id["1"]["error"].startswith("cannot open the video (")
    assert by_id["1"]["official"] == 0 and by_id["1"]["response"] is None
    assert by_id["0"]["strict"] == by_id["3"]["strict"] == 1


class Watcher(Assistant):
    """Remembers what it was shown, and can be told to fail on one frame."""

    observe_fps = 1.0

    def __init__(self, fail_at=None):
        self.fail_at = fail_at
        self.seen = []

    def start(self, recording):
        super().start(recording)
        self.seen.append([])

    def observe(self, frame):
        if frame.t == self.fail_at:
            raise RuntimeError("could not store the frame")
        self.seen[-1].append((frame.t, self.recording.now))

    def ask(self, prompt, now, *, focus=None):
        return Answer(f"{len(self.seen[-1])} frames", [t for t, _ in self.seen[-1]], None)

    def describe(self):
        return {"kind": "watcher"}


def test_the_clock_moves_with_each_frame_that_arrives(videos, tmp_path):
    watcher = Watcher()
    go(watcher, videos, tmp_path / "clock.jsonl", [clock_question("0", 2.5)])
    assert watcher.seen == [[(0.0, 0.0), (1.0, 1.0), (2.0, 2.0), (3.0, 3.0)]]


def test_a_stream_that_breaks_fails_the_rest_of_that_video_only(videos, tmp_path):
    queries = [
        clock_question("0", 1.5),
        clock_question("1", 5.0),
        clock_question("2", 9.0),
        clock_question("3", 4.0, video="second.mp4"),
    ]
    watcher = Watcher(fail_at=4.0)
    out = tmp_path / "stream.jsonl"
    summary = go(watcher, videos, out, queries)
    by_id = {r["qid"]: r for r in read_results(out)[1]}
    assert by_id["0"]["error"] is None and by_id["0"]["response"] == "3 frames"
    assert by_id["1"]["error"] == "RuntimeError: could not store the frame"
    assert by_id["2"]["error"].startswith("RuntimeError: the stream broke earlier")
    assert summary.errors == 3  # the second video hits the same frame time and fails too
    assert by_id["3"]["error"] == "RuntimeError: could not store the frame"


def test_missing_videos_are_reported_before_any_work(videos, tmp_path):
    model = FunctionModel(oracle)
    queries = [*QUESTIONS, clock_question("7", 1.0, video="absent.mp4")]
    with pytest.raises(FileNotFoundError, match=r"absent\.mp4"):
        go(build_assistant("reread", model, n_frames=2), videos, tmp_path / "m.jsonl", queries)
    assert model.calls == []


def test_the_model_is_warmed_up_once_before_timing(videos, tmp_path):
    class Warm(ConstantModel):
        warmed = 0

        def warm_up(self):
            self.warmed += 1

    model = Warm("B")
    go(build_assistant("reread", model, n_frames=2), videos, tmp_path / "warm.jsonl")
    assert model.warmed == 1


def test_assistant_settings_are_checked():
    model = ConstantModel("A")
    with pytest.raises(ValueError):
        build_assistant("recent", model)  # needs a window
    with pytest.raises(ValueError):
        build_assistant("ring", model, n_frames=0)
    with pytest.raises(ValueError):
        build_assistant("oracle", model)
    assert build_assistant("blind", model).describe()["n_frames"] == 0
    assert isinstance(build_assistant("reread", model).ask.__self__, Assistant)
    assert Answer("x", [], None).text == "x"
