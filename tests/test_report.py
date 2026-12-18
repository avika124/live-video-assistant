"""Aggregation must follow the benchmark: task accuracy, category average, mean of categories."""

from __future__ import annotations

import json

import pytest

from lva.report import (
    category_averages,
    majority_share,
    overall,
    render_comparison,
    render_overview,
    render_run,
    summarise,
)


def record(qid, task, right, *, video="v1.mp4", gold="A", strict=None, delay=1.0, **extra):
    return {
        "type": "result", "qid": qid, "task": task, "video": video, "gold": gold,
        "official": right, "strict": right if strict is None else strict,
        "visible_until": 10.0, "n_frames": 8, "answer_delay_s": delay, "decode_s": 0.2,
        "prompt_tokens": 600, "error": None, **extra,
    }  # fmt: skip


RECORDS = (
    # backward: EPM 3/4, HLD 0/1  -> average 37.5
    [record(f"e{n}", "EPM", int(n < 3), video=f"v{n}.mp4", gold="AABC"[n]) for n in range(4)]
    + [record("h0", "HLD", 0, video="v0.mp4")]
    # real-time: OCR 1/2 -> 50
    + [record("o0", "OCR", 1, strict=0, video="v1.mp4"), record("o1", "OCR", 0, video="v2.mp4")]
    # forward: REC 1/4, SSR 2/2 -> average 62.5
    + [record(f"r{n}", "REC", int(n == 0), video="v3.mp4", gold=n % 2) for n in range(4)]
    + [record(f"s{n}", "SSR", 1, video="v4.mp4", gold="Yes") for n in range(2)]
)


def write(path, records, **settings):
    header = {"type": "header", "n_queries": len(records), "settings": settings}
    path.write_text("\n".join(json.dumps(line) for line in [header, *records]) + "\n")
    return path


def test_aggregation_matches_hand_computed_numbers():
    assert category_averages(RECORDS, "official") == {
        "backward": pytest.approx(0.375),
        "realtime": pytest.approx(0.5),
        "forward": pytest.approx(0.625),
    }
    assert overall(RECORDS, "official") == pytest.approx(0.5)
    assert overall(RECORDS, "strict") == pytest.approx((0.375 + 0.0 + 0.625) / 3)
    assert overall([], "official") is None
    assert majority_share([r for r in RECORDS if r["task"] == "EPM"]) == 0.5  # A is gold twice
    assert majority_share([r for r in RECORDS if r["task"] == "REC"]) == 0.5


def test_summary_has_counts_intervals_and_costs():
    summary = summarise(RECORDS, resamples=200)
    assert summary["n"] == 13 and summary["videos"] == 5 and summary["errors"] == 0
    assert summary["tasks"]["EPM"]["n"] == 4 and summary["tasks"]["EPM"]["official"] == 0.75
    low, high = summary["tasks"]["EPM"]["official_ci"]
    assert low < 0.75 < high
    assert list(summary["categories"]) == ["backward", "realtime", "forward"]
    assert summary["total"]["official"] == pytest.approx(0.5)
    assert summary["total"]["categories"] == 3
    assert summary["total"]["official_ci"] is None  # five videos are too few for an interval
    spread = [dict(r, video=f"{r['video']}-{n}") for n in range(4) for r in RECORDS]
    low, high = summarise(spread, resamples=200)["total"]["official_ci"]
    assert 0 <= low < 0.5 < high <= 1
    assert summary["cost"]["delay_p50_s"] == 1.0 and summary["cost"]["frames_mean"] == 8
    assert "gpu_peak_mb" not in summary["cost"]  # nothing measured, nothing invented


def test_intervals_only_use_resamples_that_keep_every_task():
    # 12 videos carry OCR questions that are always right; one video carries the only ACR
    # question, which is wrong. Real-time average: (1.0 + 0.0) / 2 = 0.5.
    rows = [record(f"o{n}", "OCR", 1, video=f"v{n}.mp4") for n in range(12)]
    rows.append(record("a0", "ACR", 0, video="rare.mp4"))
    summary = summarise(rows, resamples=400)
    assert summary["categories"]["realtime"]["official"] == pytest.approx(0.5)
    # A resample without rare.mp4 would average OCR alone and say 1.0. Those are left
    # out, so every estimate is (1.0 + 0.0) / 2 and the interval does not reach 1.0.
    assert summary["categories"]["realtime"]["official_ci"] == pytest.approx((0.5, 0.5))
    assert summary["total"]["official_ci"] == pytest.approx((0.5, 0.5))


def test_bootstrap_counts_agree_with_the_plain_aggregation():
    from lva.report import _accuracy, _category_means, _mean_of_categories

    counts = [(r["task"], r["official"], 1) for r in RECORDS]
    assert _category_means(_accuracy(counts)) == category_averages(RECORDS, "official")
    assert _mean_of_categories(_accuracy(counts)) == overall(RECORDS, "official")
    merged = [("EPM", 3, 4), ("HLD", 0, 1), ("OCR", 1, 2), ("REC", 1, 4), ("SSR", 2, 2)]
    assert _mean_of_categories(_accuracy(merged)) == pytest.approx(0.5)
    assert _mean_of_categories({}) is None


def test_costs_ignore_failed_questions_and_report_watch_time():
    rows = [
        record("a", "OCR", 1, delay=1.0, observe_s=2.0, gpu_peak_mb=900.0),
        record("b", "OCR", 1, delay=3.0, observe_s=1.0, gpu_peak_mb=1200.0),
        {**record("c", "OCR", 0, delay=99.0), "error": "RuntimeError: boom"},
    ]
    summary = summarise(rows, resamples=50)
    assert summary["errors"] == 1 and summary["tasks"]["OCR"]["errors"] == 1
    assert summary["cost"]["delay_p50_s"] == 2.0  # the failed question's time is left out
    assert summary["cost"]["gpu_peak_mb"] == 1200.0
    assert summary["cost"]["observe_per_stream_second"] == pytest.approx(3.0 / 10.0)


def test_rendered_report_shows_the_numbers(tmp_path):
    path = write(
        tmp_path / "a.jsonl", RECORDS,
        benchmark={"split": "dev"},
        model={"kind": "transformers", "model_id": "org/tiny-vlm"},
        assistant={"kind": "reread", "n_frames": 8, "window_s": None},
    )  # fmt: skip
    text = render_run(path, resamples=100)
    assert "## org/tiny-vlm / reread, 8 frames" in text
    assert "split **dev**, 13 questions on 5 videos." in text
    assert "| EPM Episodic Memory | 4 | 75.0 |" in text
    assert "| **Backward tracing (task average)** | 5 | **37.5** |" in text
    assert "| **Overall (average of the three categories)** | 13 | **50.0** |" in text
    assert "| Answer delay, median (s) | 1.00 |" in text
    assert "GPU" not in text
    assert "No results" in render_run(write(tmp_path / "empty.jsonl", []))


def test_report_flags_partial_and_failed_runs(tmp_path):
    rows = [record("a", "OCR", 1), {**record("b", "OCR", 0), "error": "ValueError: x"}]
    path = tmp_path / "p.jsonl"
    header = {"type": "header", "n_queries": 10, "settings": {"benchmark": {"split": "mini"}}}
    path.write_text("\n".join(json.dumps(line) for line in [header, *rows]) + "\n")
    text = render_run(path, resamples=50)
    assert "incomplete: 2 of 10 answered" in text
    assert "1 questions failed and count as wrong" in text
    assert "Average of the 1 categories run" in text  # not called "overall"


def test_overview_and_comparison(tmp_path):
    first = write(tmp_path / "a.jsonl", RECORDS, benchmark={"split": "dev"},
                  model={"model_id": "m"}, assistant={"kind": "reread", "n_frames": 8})  # fmt: skip
    flipped = [dict(r, official=1 if r["task"] == "REC" else r["official"]) for r in RECORDS]
    second = write(tmp_path / "b.jsonl", flipped, benchmark={"split": "dev"},
                   model={"model_id": "m"}, assistant={"kind": "ring", "n_frames": 8,
                                                       "observe_fps": 1.0})  # fmt: skip
    overview = render_overview([first, second], resamples=50)
    assert "| m / reread, 8 frames | dev | 13 | 37.5 | 50.0 | 62.5 | 50.0 |" in overview
    assert "| m / ring, 8 frames, 1 fps | dev | 13 | 37.5 | 50.0 | 100.0 | 62.5 |" in overview
    comparison = render_comparison(first, second)
    assert "13 shared questions" in comparison
    # three REC questions flipped from wrong to right: p = 2 * (1/2)^3
    assert "| All | 13 | 53.8 | 76.9 | 0 | 3 | 0.2500 |" in comparison
    assert "| Forward responding | 6 | 50.0 | 100.0 | 0 | 3 | 0.2500 |" in comparison
    other = write(tmp_path / "c.jsonl", [record("zz", "OCR", 1)])
    assert "share no questions" in render_comparison(first, other)


def test_comparison_counts_identical_answers_and_reports_memory_costs(tmp_path):
    def answered(qid, text, **more):
        return {**record(qid, "OCR", 1), "response": text, **more}

    extra = {"from_memory": 8, "from_buffer": 8, "remembered": 200, "offered": 900, "held_mb": 61.5}
    fuller = {**extra, "remembered": 256}
    plain = write(
        tmp_path / "plain.jsonl",
        [answered("1", "A"), answered("2", "B"), answered("3", "C", error="RuntimeError: x")],
    )
    memory = write(
        tmp_path / "memory.jsonl",
        [
            answered("1", "A", extra=extra, observe_s=3.0, observed_frames=100),
            answered("2", "B.", extra=fuller, observe_s=1.0, observed_frames=100),
            answered("3", "C", extra=extra),
        ],
        assistant={"kind": "memory", "n_frames": 16, "observe_fps": 1.0, "recent_frames": 8,
                   "capacity": 256, "keep": "distinct", "select": "question", "encode_once": True},
    )  # fmt: skip
    text = render_comparison(plain, memory)
    assert "Answers with exactly the same text: 1 of 2 (questions that failed" in text
    report = render_run(memory, resamples=50)
    assert (
        "memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question)"
        in (report)
    )
    assert "frames encoded once" in report
    assert "| Frames in memory, most at any question | 256 |" in report
    assert "| Frames and vectors held, most at any question (MB) | 61.5 |" in report
    assert "| Frames taken from memory, mean | 8.0 |" in report
    assert "| Compute per arriving frame (s) | 0.020 |" in report
    # watching between questions can set the peak, not only answering
    watched = [
        answered("1", "A", gpu_peak_mb=5000.0, extra={**extra, "gpu_peak_before_mb": 5600.0})
    ]
    assert "| Peak GPU memory (MB) | 5600 |" in render_run(write(tmp_path / "g.jsonl", watched))


def test_a_sample_or_a_task_subset_is_labelled(tmp_path):
    path = write(
        tmp_path / "s.jsonl", RECORDS,
        benchmark={"split": "dev", "limit": 13, "tasks": ["EPM", "OCR"]},
    )  # fmt: skip
    assert "split **dev (sample of 13, only EPM OCR)**, 13 questions" in render_run(
        path, resamples=50
    )
    assert "| dev (sample of 13, only EPM OCR) | 13 |" in render_overview([path], resamples=50)
    whole = write(tmp_path / "w.jsonl", RECORDS, benchmark={"split": "dev", "tasks": "all"})
    assert "split **dev**, 13 questions" in render_run(whole, resamples=50)


def test_overview_flags_failed_and_unfinished_runs(tmp_path):
    rows = [record("a", "OCR", 1), {**record("b", "OCR", 0), "error": "ValueError: x"}]
    path = tmp_path / "p.jsonl"
    header = {"type": "header", "n_queries": 10, "settings": {"benchmark": {"split": "mini"}}}
    path.write_text("\n".join(json.dumps(line) for line in [header, *rows]) + "\n")
    assert "| mini | 2 of 10 (1 failed) | n/a | 50.0 | n/a | n/a |" in render_overview([path])
