"""Turns results files into tables.

Accuracy is aggregated the way the benchmark does it: per task, then the plain average of
the tasks in a category, then the plain average of the three categories.

Uncertainty:

* per task, a 95% Wilson interval (it treats questions as independent);
* per category and overall, a 95% bootstrap interval that resamples whole videos, because
  several questions about one video rise and fall together. A resample that happens to
  contain no question of some task is left out, so every resample averages the same tasks
  as the number it belongs to.

Each table also shows what always giving the most common answer would score, computed
from the gold answers of the same questions.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Any

from lva.bench import ovo
from lva.metrics import cluster_bootstrap, mcnemar_exact, percentile, wilson_interval
from lva.runner import read_results

Record = dict[str, Any]

# A bootstrap over fewer videos than this says little, so no interval is shown.
MIN_VIDEOS_FOR_INTERVAL = 10


# (task, right answers, questions): the unit every accuracy is computed from.
TaskCount = tuple[str, int, int]


def _accuracy(counts: Iterable[TaskCount]) -> dict[str, float]:
    """Accuracy per task from any number of (task, right, questions) counts."""
    right: Counter[str] = Counter()
    total: Counter[str] = Counter()
    for task, n_right, n in counts:
        right[task] += n_right
        total[task] += n
    return {task: right[task] / total[task] for task in total}


def _category_means(per_task: dict[str, float]) -> dict[str, float]:
    """Plain average of the tasks present in each category."""
    averages = {}
    for category, tasks in ovo.CATEGORIES.items():
        present = [per_task[task] for task in tasks if task in per_task]
        if present:
            averages[category] = sum(present) / len(present)
    return averages


def _mean_of_categories(per_task: dict[str, float]) -> float | None:
    averages = _category_means(per_task)
    return sum(averages.values()) / len(averages) if averages else None


def _mean_of_one_category(category: str) -> Callable[[dict[str, float]], float | None]:
    def value(per_task: dict[str, float]) -> float | None:
        return _category_means(per_task).get(category)

    return value


def _task_accuracy(records: Sequence[Record], key: str) -> dict[str, float]:
    return _accuracy((record["task"], record[key], 1) for record in records)


def category_averages(records: Sequence[Record], key: str) -> dict[str, float]:
    """Average accuracy of the tasks present in each category."""
    return _category_means(_task_accuracy(records, key))


def overall(records: Sequence[Record], key: str) -> float | None:
    """The benchmark's headline number: the mean of the category averages."""
    return _mean_of_categories(_task_accuracy(records, key))


def majority_share(records: Sequence[Record]) -> float:
    """Accuracy of always giving the most common gold answer."""
    counts = Counter(str(record["gold"]) for record in records)
    return max(counts.values()) / len(records)


def summarise(records: Sequence[Record], *, resamples: int = 2000) -> dict[str, Any]:
    """Every number the report shows for one run."""
    by_task: dict[str, list[Record]] = defaultdict(list)
    by_video: dict[str, list[Record]] = defaultdict(list)
    for record in records:
        by_task[record["task"]].append(record)
        by_video[record["video"]].append(record)

    tasks: dict[str, dict[str, Any]] = {}
    for task in ovo.TASKS:
        rows = by_task.get(task)
        if not rows:
            continue
        right = sum(row["official"] for row in rows)
        tasks[task] = {
            "n": len(rows),
            "official": right / len(rows),
            "official_ci": wilson_interval(right, len(rows)),
            "strict": sum(row["strict"] for row in rows) / len(rows),
            "majority": majority_share(rows),
            "errors": sum(1 for row in rows if row.get("error")),
        }

    # For the bootstrap each video is reduced to its counts per task: drawing a video
    # draws all of its questions, and summing counts is much faster than re-reading records.
    per_video: dict[str, list[TaskCount]] = {
        video: [
            (task, sum(row["official"] for row in rows if row["task"] == task), n)
            for task, n in Counter(row["task"] for row in rows).items()
        ]
        for video, rows in by_video.items()
    }

    def interval(
        needed: Sequence[str], statistic: Callable[[dict[str, float]], float | None]
    ) -> tuple[float, float] | None:
        if len(per_video) < MIN_VIDEOS_FOR_INTERVAL:
            return None

        def on_resample(sample: list[TaskCount]) -> float | None:
            per_task = _accuracy(sample)
            if any(task not in per_task for task in needed):
                return None  # a whole task is missing: not the same average
            return statistic(per_task)

        return cluster_bootstrap(per_video, on_resample, resamples=resamples)

    categories: dict[str, dict[str, Any]] = {}
    official, strict = category_averages(records, "official"), category_averages(records, "strict")
    for category in official:
        names = [t for t in ovo.CATEGORIES[category] if t in tasks]
        members = [tasks[t] for t in names]
        categories[category] = {
            "n": sum(m["n"] for m in members),
            "official": official[category],
            "official_ci": interval(names, _mean_of_one_category(category)),
            "strict": strict[category],
            "majority": sum(m["majority"] for m in members) / len(members),
        }

    total = None
    if categories:
        total = {
            "n": len(records),
            "categories": len(categories),
            "official": overall(records, "official"),
            "official_ci": interval(list(tasks), _mean_of_categories),
            "strict": overall(records, "strict"),
            "majority": sum(c["majority"] for c in categories.values()) / len(categories),
        }

    return {
        "n": len(records),
        "videos": len(by_video),
        "errors": sum(1 for record in records if record.get("error")),
        "tasks": tasks,
        "categories": categories,
        "total": total,
        "cost": _cost(records, by_video),
    }


def _cost(records: Sequence[Record], by_video: dict[str, list[Record]]) -> dict[str, Any]:
    answered = [record for record in records if not record.get("error")]

    def values(key: str) -> list[float]:
        return [record[key] for record in answered if record.get(key) is not None]

    cost: dict[str, Any] = {}
    delays = values("answer_delay_s")
    if delays:
        cost["delay_p50_s"] = percentile(delays, 50)
        cost["delay_p95_s"] = percentile(delays, 95)
        cost["delay_mean_s"] = sum(delays) / len(delays)
    for key, name in (
        ("n_frames", "frames_mean"),
        ("prompt_tokens", "prompt_tokens_mean"),
        ("visual_tokens", "visual_tokens_mean"),
        ("decode_s", "decode_mean_s"),
    ):
        found = values(key)
        if found:
            cost[name] = sum(found) / len(found)
    # An assistant that works between questions also reports the peak reached while
    # watching; the run's peak is the larger of the two.
    peaks = values("gpu_peak_mb") + [
        extra["gpu_peak_before_mb"]
        for extra in (record.get("extra") or {} for record in records)
        if extra.get("gpu_peak_before_mb") is not None
    ]
    if peaks:
        cost["gpu_peak_mb"] = max(peaks)
    # Share of real time the assistant spends on arriving frames: below 1 it keeps up.
    observe = sum(record.get("observe_s") or 0.0 for record in records)
    watched = sum(max(row["visible_until"] for row in rows) for rows in by_video.values())
    if observe > 0 and watched > 0:
        cost["observe_per_stream_second"] = observe / watched
    frames = sum(record.get("observed_frames") or 0 for record in records)
    if observe > 0 and frames > 0:
        cost["observe_per_frame_s"] = observe / frames
    # What a memory assistant holds on to: it must level off, however long the stream is.
    extras = [record.get("extra") or {} for record in answered]
    for key, name in (("remembered", "remembered_max"), ("held_mb", "held_mb_max")):
        found = [extra[key] for extra in extras if extra.get(key) is not None]
        if found:
            cost[name] = max(found)
    from_memory = [extra["from_memory"] for extra in extras if "from_memory" in extra]
    if from_memory:
        cost["from_memory_mean"] = sum(from_memory) / len(from_memory)
    return cost


# -- rendering ----------------------------------------------------------------------


def _pct(value: float | None) -> str:
    return "n/a" if value is None else f"{100 * value:.1f}"


def _interval(interval: tuple[float, float] | None) -> str:
    return "n/a" if interval is None else f"{100 * interval[0]:.1f} to {100 * interval[1]:.1f}"


def describe_run(header: dict[str, Any] | None) -> str:
    """One line naming the model and assistant of a run."""
    settings = (header or {}).get("settings", {})
    model = settings.get("model", {})
    name = model.get("model_id") or model.get("model") or model.get("text") or model.get("kind")
    assistant = settings.get("assistant", {})
    parts = [str(assistant.get("kind", "?"))]
    if assistant.get("n_frames") is not None:
        parts.append(f"{assistant['n_frames']} frames")
    if assistant.get("window_s"):
        parts.append(f"last {assistant['window_s']:g} s")
    if assistant.get("observe_fps"):
        parts.append(f"{assistant['observe_fps']:g} fps")
    if assistant.get("kind") == "memory":
        parts.append(
            f"{assistant.get('recent_frames')} newest + memory of {assistant.get('capacity')} "
            f"(keeps {assistant.get('keep')}, picks by {assistant.get('select')})"
        )
        if assistant.get("encode_once"):
            parts.append("frames encoded once")
    return f"{name or '?'} / {', '.join(parts)}"


def _scope(benchmark: dict[str, Any]) -> str:
    """The split, and a warning when a run covers only a sample or some tasks of it."""
    scope = str(benchmark.get("split", "?"))
    notes = []
    if benchmark.get("limit"):
        notes.append(f"sample of {benchmark['limit']}")
    tasks = benchmark.get("tasks")
    if isinstance(tasks, list):
        notes.append("only " + " ".join(tasks))
    return scope + (f" ({', '.join(notes)})" if notes else "")


def render_run(path: str | Path, *, resamples: int = 2000) -> str:
    """A markdown report for one results file."""
    header, records = read_results(path)
    if not records:
        return f"## {Path(path).name}\n\nNo results in this file yet.\n"
    summary = summarise(records, resamples=resamples)
    settings = (header or {}).get("settings", {})
    benchmark = settings.get("benchmark", {})
    planned = (header or {}).get("n_queries")
    lines = [f"## {describe_run(header)}", ""]
    facts = [
        f"split **{_scope(benchmark)}**",
        f"{summary['n']} questions on {summary['videos']} videos",
    ]
    if planned and planned != summary["n"]:
        facts.append(f"**incomplete: {summary['n']} of {planned} answered**")
    if summary["errors"]:
        facts.append(f"**{summary['errors']} questions failed and count as wrong**")
    lines += [", ".join(facts) + ".", ""]
    lines += [
        "| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for category, tasks in ovo.CATEGORIES.items():
        if category not in summary["categories"]:
            continue
        for task in tasks:
            row = summary["tasks"].get(task)
            if row:
                lines.append(
                    f"| {task} {ovo.TASK_NAMES[task]} | {row['n']} | {_pct(row['official'])} | "
                    f"{_interval(row['official_ci'])} | {_pct(row['strict'])} | "
                    f"{_pct(row['majority'])} |"
                )
        row = summary["categories"][category]
        lines.append(
            f"| **{ovo.CATEGORY_NAMES[category]} (task average)** | {row['n']} | "
            f"**{_pct(row['official'])}** | {_interval(row['official_ci'])} | "
            f"**{_pct(row['strict'])}** | {_pct(row['majority'])} |"
        )
    total = summary["total"]
    if total:
        label = "Overall (average of the three categories)"
        if total["categories"] != len(ovo.CATEGORIES):
            label = f"Average of the {total['categories']} categories run"
        lines.append(
            f"| **{label}** | {total['n']} | **{_pct(total['official'])}** | "
            f"{_interval(total['official_ci'])} | **{_pct(total['strict'])}** | "
            f"{_pct(total['majority'])} |"
        )
    cost = summary["cost"]
    lines += ["", "| Cost per question | |", "|---|---:|"]
    names = {
        "delay_p50_s": ("Answer delay, median (s)", "{:.2f}"),
        "delay_p95_s": ("Answer delay, 95th percentile (s)", "{:.2f}"),
        "delay_mean_s": ("Answer delay, mean (s)", "{:.2f}"),
        "frames_mean": ("Frames used, mean", "{:.1f}"),
        "visual_tokens_mean": ("Visual tokens, mean", "{:.0f}"),
        "prompt_tokens_mean": ("Prompt tokens, mean", "{:.0f}"),
        "gpu_peak_mb": ("Peak GPU memory (MB)", "{:.0f}"),
        "decode_mean_s": ("Video file reading, mean (s, not in the delay)", "{:.2f}"),
        "observe_per_stream_second": ("Compute per second of stream while watching (s)", "{:.3f}"),
        "observe_per_frame_s": ("Compute per arriving frame (s)", "{:.3f}"),
        "from_memory_mean": ("Frames taken from memory, mean", "{:.1f}"),
        "remembered_max": ("Frames in memory, most at any question", "{:.0f}"),
        "held_mb_max": ("Frames and vectors held, most at any question (MB)", "{:.1f}"),
    }
    for key, (label, fmt) in names.items():
        if key in cost:
            lines.append(f"| {label} | {fmt.format(cost[key])} |")
    return "\n".join(lines) + "\n"


def render_overview(paths: Sequence[str | Path], *, resamples: int = 2000) -> str:
    """One row per results file, for comparing runs at a glance."""
    lines = [
        "| Run | Split | Questions | Backward | Real-time | Forward | Overall | Strict overall "
        "| Delay p50 (s) | Delay p95 (s) | Frames | GPU peak (MB) | Watching (s per stream s) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for path in paths:
        header, records = read_results(path)
        if not records:
            continue
        summary = summarise(records, resamples=resamples)
        categories, total, cost = summary["categories"], summary["total"], summary["cost"]
        split = _scope((header or {}).get("settings", {}).get("benchmark", {}))

        def cell(name: str, cats: dict[str, Any] = categories) -> str:
            return _pct(cats[name]["official"]) if name in cats else "n/a"

        def number(key: str, fmt: str, found: dict[str, Any] = cost) -> str:
            return fmt.format(found[key]) if key in found else "n/a"

        complete = total is not None and total["categories"] == len(ovo.CATEGORIES)
        planned = (header or {}).get("n_queries")
        count = str(summary["n"])
        if planned and planned != summary["n"]:
            count += f" of {planned}"
        if summary["errors"]:
            count += f" ({summary['errors']} failed)"
        lines.append(
            f"| {describe_run(header)} | {split} | {count} | {cell('backward')} | "
            f"{cell('realtime')} | {cell('forward')} | "
            f"{_pct(total['official']) if complete else 'n/a'} | "
            f"{_pct(total['strict']) if complete else 'n/a'} | "
            f"{number('delay_p50_s', '{:.2f}')} | {number('delay_p95_s', '{:.2f}')} | "
            f"{number('frames_mean', '{:.1f}')} | {number('gpu_peak_mb', '{:.0f}')} | "
            f"{number('observe_per_stream_second', '{:.3f}')} |"
        )
    return "\n".join(lines) + "\n"


def render_comparison(path_a: str | Path, path_b: str | Path) -> str:
    """Paired comparison of two runs on the questions they share (exact McNemar test)."""
    header_a, records_a = read_results(path_a)
    header_b, records_b = read_results(path_b)
    first = {record["qid"]: record for record in records_a}
    second = {record["qid"]: record for record in records_b}
    shared = sorted(set(first) & set(second))
    if not shared:
        return "The two runs share no questions.\n"
    lines = [
        f"A: {describe_run(header_a)}",
        f"B: {describe_run(header_b)}",
        "",
        f"{len(shared)} shared questions. Accuracy here pools questions, so it can differ from "
        "the task-averaged numbers in the reports.",
        "",
        "| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    groups: list[tuple[str, list[str]]] = [("All", shared)]
    for category, tasks in ovo.CATEGORIES.items():
        qids = [qid for qid in shared if first[qid]["task"] in tasks]
        if qids:
            groups.append((ovo.CATEGORY_NAMES[category], qids))
    for label, qids in groups:
        a_right = sum(first[q]["official"] for q in qids)
        b_right = sum(second[q]["official"] for q in qids)
        only_a = sum(1 for q in qids if first[q]["official"] and not second[q]["official"])
        only_b = sum(1 for q in qids if second[q]["official"] and not first[q]["official"])
        lines.append(
            f"| {label} | {len(qids)} | {100 * a_right / len(qids):.1f} | "
            f"{100 * b_right / len(qids):.1f} | {only_a} | {only_b} | "
            f"{mcnemar_exact(only_a, only_b):.4f} |"
        )
    both = [q for q in shared if not first[q].get("error") and not second[q].get("error")]
    same_text = sum(1 for q in both if first[q].get("response") == second[q].get("response"))
    lines += [
        "",
        f"Answers with exactly the same text: {same_text} of {len(both)} "
        "(questions that failed in either run left out).",
        "",
        "The test treats questions as independent. Questions about the same video are not, "
        "so read small p-values with care.",
    ]
    return "\n".join(lines) + "\n"
