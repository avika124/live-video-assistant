"""The command line, end to end on synthetic data."""

from __future__ import annotations

import shutil

import pytest

from conftest import DATA
from lva.bench import ovo
from lva.cli import main
from lva.runner import read_results


@pytest.fixture
def data(tmp_path, make_video):
    """A data folder laid out like a downloaded benchmark, with two synthetic videos."""
    folder = tmp_path / "data"
    folder.mkdir()
    shutil.copy(DATA / "mini_ovo.json", folder / ovo.ANNOTATION_FILE)
    for name in ("clock.mp4", "other.mp4"):
        source = make_video(name, seconds=12)
        target = folder / "videos" / "demo" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source, target)
    return folder


def test_selfcheck_passes(capsys):
    assert main(["selfcheck"]) == 0
    printed = capsys.readouterr().out
    assert "Self-check passed" in printed and "FAILED" not in printed


def test_run_then_report_then_compare(data, tmp_path, capsys):
    yes, a = tmp_path / "yes.jsonl", tmp_path / "a.jsonl"
    common = ["run", "--data", str(data), "--split", "all"]
    blind = ["--assistant", "blind", "--model", "constant:Yes", "--out", str(yes)]
    assert main([*common, *blind]) == 0
    assert main([*common, "--assistant", "reread", "--frames", "4", "--model", "constant:A",
                 "--out", str(a)]) == 0  # fmt: skip
    printed = capsys.readouterr().out
    assert "8 questions" in printed and "Answered 8 questions" in printed

    header, records = read_results(a)
    assert len(records) == 8 and all(r["n_frames"] == 4 for r in records)
    benchmark = header["settings"]["benchmark"]
    assert benchmark["split"] == "all" and benchmark["rounding"] == "ceil"
    assert len(benchmark["annotation_sha256"]) == 64
    assert header["environment"]["python"]
    by_id = {r["qid"]: r for r in records}
    assert by_id["0"]["official"] == 1  # gold A
    assert by_id["0"]["visible_until"] == 5.0  # asked at 4.2 s

    _, said_yes = read_results(yes)
    assert {r["qid"] for r in said_yes if r["official"]} == {"3_0", "4_1"}

    report = tmp_path / "report.md"
    assert main(["report", str(a), str(yes), "--resamples", "50", "--out", str(report)]) == 0
    text = report.read_text()
    assert "constant / reread, 4 frames" in text or "A / reread, 4 frames" in text
    assert "| EPM Episodic Memory | 1 | 100.0 |" in text
    assert main(["compare", str(a), str(yes)]) == 0
    assert "8 shared questions" in capsys.readouterr().out


def test_limit_tasks_and_default_file_name(data, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["run", "--data", str(data), "--split", "all", "--tasks", "REC", "SSR",
                 "--limit", "3", "--assistant", "ring", "--frames", "2",
                 "--model", "constant:No"]) == 0  # fmt: skip
    out = tmp_path / "results" / "ovo-all-ring2f-1fps-no.jsonl"
    _, records = read_results(out)
    assert len(records) == 3 and {r["task"] for r in records} <= {"REC", "SSR"}


def test_limit_takes_an_even_spread_not_the_first_questions(data, tmp_path):
    everything, some = tmp_path / "all.jsonl", tmp_path / "some.jsonl"
    common = ["run", "--data", str(data), "--split", "all", "--assistant", "blind"]
    assert main([*common, "--model", "constant:A", "--out", str(everything)]) == 0
    assert main([*common, "--model", "constant:A", "--limit", "4", "--out", str(some)]) == 0
    order = [r["qid"] for r in read_results(everything)[1]]
    picked = [r["qid"] for r in read_results(some)[1]]
    assert picked == order[::2] and len(order) == 8  # every second question, in the same order
    with pytest.raises(SystemExit, match="must be a positive number"):
        main([*common, "--model", "constant:A", "--limit", "0", "--out", str(some)])


def test_helpful_errors(data, tmp_path):
    with pytest.raises(SystemExit, match="needs --window"):
        main(["run", "--data", str(data), "--assistant", "recent", "--model", "constant:A"])
    with pytest.raises(SystemExit, match="No question file"):
        main(["run", "--data", str(tmp_path / "nowhere"), "--model", "constant:A"])
    with pytest.raises(SystemExit, match="No question file"):
        main(["ovo", "info", "--data", str(tmp_path / "nowhere")])
    out = tmp_path / "mix.jsonl"
    run = ["run", "--data", str(data), "--split", "all", "--model", "constant:A", "--out", str(out)]
    assert main([*run, "--frames", "2"]) == 0
    with pytest.raises(
        SystemExit, match=r"different settings \(assistant\.n_frames: 2 in the file"
    ):
        main([*run, "--frames", "4"])
    (data / "videos" / "demo" / "other.mp4").unlink()
    with pytest.raises(SystemExit, match=r"Download them first\. Run: lva ovo fetch"):
        main([*run, "--frames", "2", "--out", str(tmp_path / "gone.jsonl")])


def test_info_lists_every_split(data, capsys):
    assert main(["ovo", "info", "--data", str(data)]) == 0
    printed = capsys.readouterr().out
    assert "| all | 2 | 8 | 1 | 1 | 6 | unknown | 2/2 |" in printed


def test_memory_assistant_from_the_command_line(data, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    run = ["run", "--data", str(data), "--split", "all", "--model", "constant:A"]
    memory = ["--assistant", "memory", "--embedder", "thumb", "--frames", "4", "--memory-size", "3"]
    assert main([*run, *memory]) == 0
    out = tmp_path / "results" / "ovo-all-memory4f-1fps-r2-m3-distinct-question-a.jsonl"
    header, records = read_results(out)
    assert len(records) == 8 and all(r["error"] is None for r in records)
    assistant = header["settings"]["assistant"]
    assert assistant["kind"] == "memory" and assistant["embedder"] == {
        "kind": "thumbnail",
        "side": 8,
    }
    assert (assistant["recent_frames"], assistant["capacity"]) == (2, 3)
    assert max(r["extra"]["remembered"] for r in records) == 3  # full, and no fuller
    assert all(r["n_frames"] <= 4 for r in records)
    printed = capsys.readouterr().out
    assert "2 newest + memory of 3 (keeps distinct, picks by question)" in printed
    assert "Frames in memory, most at any question | 3 |" in printed
    # the comparison rules have their own default file, so runs cannot overwrite each other
    even = ["--memory-keep", "even", "--memory-select", "even", "--recent-frames", "1"]
    assert main([*run, *memory, *even]) == 0
    assert (tmp_path / "results" / "ovo-all-memory4f-1fps-r1-m3-even-even-a.jsonl").exists()
    assert main([*run, *memory, "--memory-side", "0"]) == 0
    full = tmp_path / "results" / "ovo-all-memory4f-1fps-r2-m3-distinct-question-side0-a.jsonl"
    assert read_results(full)[0]["settings"]["assistant"]["keep_side"] is None
    assert assistant["keep_side"] == 768


def test_memory_options_are_checked(data, tmp_path):
    run = ["run", "--data", str(data), "--split", "all", "--model", "constant:A",
           "--out", str(tmp_path / "x.jsonl")]  # fmt: skip
    with pytest.raises(SystemExit, match="only applies to --assistant memory"):
        main([*run, "--assistant", "ring", "--encode-once"])
    with pytest.raises(SystemExit, match="Cannot build the assistant: this model cannot encode"):
        main([*run, "--assistant", "memory", "--embedder", "thumb", "--encode-once"])
    with pytest.raises(SystemExit, match="Cannot build the assistant: recent_frames"):
        main([*run, "--assistant", "memory", "--embedder", "thumb", "--frames", "4",
              "--recent-frames", "9"])  # fmt: skip
    with pytest.raises(ValueError, match="unknown embedder spec"):
        main([*run, "--assistant", "memory", "--embedder", "nonsense"])
