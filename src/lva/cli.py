"""The ``lva`` command.

::

    lva selfcheck                                  check the install (seconds, no downloads)
    lva ovo fetch --data data/ovo --split mini     get the questions and the videos of a split
    lva ovo info  --data data/ovo                  sizes of the splits and what is downloaded
    lva run --data data/ovo --split mini --assistant reread --frames 16 --model hf:<model id>
    lva run --data data/ovo --split mini --assistant memory --frames 16 --model hf:<model id>
    lva report results/a.jsonl [results/b.jsonl ...]
    lva compare results/a.jsonl results/b.jsonl
    lva ask --video my.mp4 --ask 1:35 "Where did I put the screwdriver?" --model hf:<model id>
"""

from __future__ import annotations

import argparse
import re
import sys
import tempfile
import time
import urllib.request
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from lva import __version__
from lva.assistants import ASSISTANTS, Assistant, build_assistant
from lva.bench import ovo, splits
from lva.bench.remote_tar import (
    ConcatFile,
    HttpRangeFile,
    Member,
    fetch_members,
    index_archive,
    load_index,
    save_index,
)
from lva.demo import ask_video, clock, contact_sheet, parse_time
from lva.env import describe_environment
from lva.memory import KEEP_RULES, SELECT_RULES
from lva.models import ConstantModel, FunctionModel, load_model
from lva.models.embed import DEFAULT_EMBEDDER, ThumbnailEmbedder, load_embedder
from lva.report import render_comparison, render_overview, render_run
from lva.runner import ResultsMismatch, RunAborted, run


def _say(message: str) -> None:
    print(message, flush=True)


# -- benchmark data -----------------------------------------------------------------


def _annotation_path(data: Path) -> Path:
    return data / ovo.ANNOTATION_FILE


def _ensure_annotations(data: Path) -> Path:
    path = _annotation_path(data)
    if path.exists() and ovo.file_sha256(path) == ovo.ANNOTATION_SHA256:
        return path
    _say(f"Downloading the questions from github.com/{ovo.CODE_REPO} ...")
    data.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    request = urllib.request.Request(ovo.ANNOTATION_URL, headers={"User-Agent": "lva"})
    with urllib.request.urlopen(request, timeout=120) as response:
        partial.write_bytes(response.read())
    found = ovo.file_sha256(partial)
    if found != ovo.ANNOTATION_SHA256:
        partial.unlink()
        raise SystemExit(
            "The downloaded question file is not the version this code was written for "
            f"(sha256 {found[:12]}..., expected {ovo.ANNOTATION_SHA256[:12]}...)."
        )
    partial.replace(path)
    return path


def _video_source() -> ConcatFile:
    return ConcatFile(
        [HttpRangeFile(ovo.VIDEO_PART_URL.format(part=part)) for part in ovo.VIDEO_PARTS]
    )


def _ensure_index(data: Path) -> dict[str, Member]:
    """Where each video sits in the remote archive; built once, then read from disk."""
    path = data / "src_videos.index.json"
    identity: dict[str, object] = {"revision": ovo.DATASET_REVISION, "parts": list(ovo.VIDEO_PARTS)}
    members = load_index(path, identity)
    if members is None:
        _say("Reading the layout of the remote video archive (about 650 small requests) ...")
        started = time.perf_counter()

        def progress(count: int, name: str) -> None:
            if count % 100 == 0:
                _say(f"  {count} entries read, {time.perf_counter() - started:.0f} s")

        members = index_archive(_video_source(), progress)
        save_index(path, members, identity)
        _say(f"  done: {len(members)} videos, {time.perf_counter() - started:.0f} s")
    prefix = ovo.VIDEO_TAR_PREFIX
    return {m.name[len(prefix) :]: m for m in members if m.name.startswith(prefix)}


def _gigabytes(size: int) -> str:
    return f"{size / 1e9:.2f} GB"


def cmd_ovo_fetch(args: argparse.Namespace) -> int:
    data = Path(args.data)
    queries = ovo.load_queries(_ensure_annotations(data))
    _say(f"Questions ready: {len(queries)} in {_annotation_path(data)}")
    if args.annotations_only:
        return 0
    wanted = sorted({q.video for q in splits.select(queries, args.split, args.tasks)})
    index = _ensure_index(data)
    unknown = [video for video in wanted if video not in index]
    if unknown:
        raise SystemExit(f"{len(unknown)} videos are not in the archive, e.g. {unknown[0]}")
    root = data / "videos"
    jobs = [
        (index[video], root / video)
        for video in wanted
        if not ((root / video).exists() and (root / video).stat().st_size == index[video].size)
    ]
    total = sum(index[video].size for video in wanted)
    todo = sum(member.size for member, _ in jobs)
    _say(
        f"Split {args.split}: {len(wanted)} videos, {_gigabytes(total)}. "
        f"To download: {len(jobs)} videos, {_gigabytes(todo)}."
    )
    if args.dry_run or not jobs:
        return 0
    started = time.perf_counter()

    def progress(files: int, n_files: int, done: int, n_bytes: int) -> None:
        if files % 5 == 0 or files == n_files:
            _say(
                f"  {files}/{n_files} videos, {_gigabytes(done)} of {_gigabytes(n_bytes)}, "
                f"{time.perf_counter() - started:.0f} s"
            )

    fetch_members(_video_source, jobs, workers=args.workers, progress=progress)
    _say(f"Videos are in {root}")
    return 0


def cmd_ovo_info(args: argparse.Namespace) -> int:
    data = Path(args.data)
    path = _annotation_path(data)
    if not path.exists():
        raise SystemExit(f"No question file in {data}. Run: lva ovo fetch --data {data}")
    queries = ovo.load_queries(path)
    index_file = data / "src_videos.index.json"
    index = _ensure_index(data) if index_file.exists() else {}
    root = data / "videos"
    _say("| Split | Videos | Questions | Backward | Real-time | Forward | Size | Downloaded |")
    _say("|---|---:|---:|---:|---:|---:|---:|---:|")
    for split in splits.SPLITS:
        chosen = splits.select(queries, split)
        videos = sorted({q.video for q in chosen})
        per = Counter(q.category for q in chosen)
        size = _gigabytes(sum(index[v].size for v in videos)) if index else "unknown"
        have = sum(1 for v in videos if (root / v).is_file())
        _say(
            f"| {split} | {len(videos)} | {len(chosen)} | {per['backward']} | {per['realtime']} | "
            f"{per['forward']} | {size} | {have}/{len(videos)} |"
        )
    return 0


# -- running ------------------------------------------------------------------------


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _default_out(args: argparse.Namespace) -> Path:
    name = args.assistant
    if args.assistant != "blind":
        name += f"{args.frames}f"
    if args.assistant == "recent":
        name += f"-w{args.window:g}"
    if args.assistant in ("ring", "memory"):
        name += f"-{args.observe_fps:g}fps"
    if args.assistant == "memory":
        recent = args.recent_frames if args.recent_frames is not None else max(1, args.frames // 2)
        name += f"-r{recent}-m{args.memory_size}-{args.memory_keep}-{args.memory_select}"
        if args.encode_once:
            name += "-once"
        if args.memory_side != 768:
            name += f"-side{args.memory_side}"
    model = _slug(args.model.partition(":")[2].split("/")[-1]) or "model"
    return Path("results") / f"ovo-{args.split}-{name}-{model}.jsonl"


def _build_assistant(args: argparse.Namespace) -> Assistant:
    """Load the model (and the embedder, for 'memory') and make the assistant asked for."""
    _say(f"Loading the model {args.model} ...")
    model = load_model(
        args.model,
        device=args.device,
        dtype=args.dtype,
        frames_as=args.frames_as,
        base_url=args.base_url,
        label_times=args.label_times or None,
    )
    embedder = None
    if args.encode_once and args.assistant != "memory":
        raise SystemExit("--encode-once only applies to --assistant memory")
    if args.assistant == "memory":
        _say(f"Loading the embedder {args.embedder} ...")
        embedder = load_embedder(args.embedder, device=args.device, dtype=args.embedder_dtype)
    try:
        assistant = build_assistant(
            args.assistant,
            model,
            n_frames=args.frames,
            window_s=args.window,
            observe_fps=args.observe_fps,
            max_new_tokens=args.max_new_tokens,
            embedder=embedder,
            recent_frames=args.recent_frames,
            capacity=args.memory_size,
            keep=args.memory_keep,
            select=args.memory_select,
            encode_once=args.encode_once,
            keep_side=args.memory_side or None,
        )
        verify = getattr(model, "verify_encoding", None)
        if args.encode_once and callable(verify):
            # Refuse to run if frames encoded ahead do not reproduce what pictures give.
            difference = verify()
            _say(f"Encoded frames reproduce pictures (first-token scores within {difference:.4f}).")
    except (ValueError, RuntimeError) as problem:
        raise SystemExit(f"Cannot build the assistant: {problem}") from None
    return assistant


def cmd_run(args: argparse.Namespace) -> int:
    data = Path(args.data)
    path = _annotation_path(data)
    if not path.exists():
        raise SystemExit(f"No question file in {data}. Run: lva ovo fetch --data {data}")
    queries = splits.select(ovo.load_queries(path), args.split, args.tasks)
    queries.sort(key=lambda q: (q.video, q.ask_time, q.qid))
    if not queries:
        raise SystemExit("No questions match this split and these tasks.")
    if args.limit is not None:
        if args.limit <= 0:
            raise SystemExit("--limit must be a positive number")
        if args.limit < len(queries):
            # Evenly spread, not the first N: those can all be about one video and one task.
            step = len(queries) / args.limit
            queries = [queries[int(n * step)] for n in range(args.limit)]

    assistant = _build_assistant(args)
    settings = {
        "benchmark": {
            "name": "ovo-bench",
            "code_commit": ovo.CODE_COMMIT,
            "annotation_sha256": ovo.file_sha256(path),
            "split": args.split,
            "tasks": sorted(args.tasks) if args.tasks else "all",
            "limit": args.limit,
            "rounding": args.rounding,
        },
        "max_side": args.max_side,
    }
    out = Path(args.out) if args.out else _default_out(args)
    _say(f"{len(queries)} questions, results in {out}")
    try:
        summary = run(
            queries,
            assistant,
            data / "videos",
            out,
            settings=settings,
            environment=describe_environment(),
            rounding=args.rounding,
            max_side=args.max_side,
            log=_say,
        )
    except (ResultsMismatch, RunAborted) as problem:
        raise SystemExit(f"Stopped: {problem}") from None
    except FileNotFoundError as problem:
        raise SystemExit(
            f"{problem} Run: lva ovo fetch --data {data} --split {args.split}"
        ) from None
    _say(
        f"Answered {summary.asked} questions ({summary.skipped} were already done, "
        f"{summary.errors} failed)."
    )
    _say("")
    _say(render_run(out))
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    video = Path(args.video)
    if not video.is_file():
        raise SystemExit(f"No such video: {video}")
    try:
        questions = [(parse_time(when), text) for when, text in args.ask]
    except ValueError as problem:
        raise SystemExit(str(problem)) from None
    assistant = _build_assistant(args)
    _say(f"Playing {video.name} to the '{args.assistant}' assistant ...")
    asked = ask_video(video, questions, assistant, max_side=args.max_side)
    for number, item in enumerate(asked, start=1):
        from_memory = item.extra.get("from_memory")
        _say("")
        _say(f"[{clock(item.at)}] {item.question}")
        _say(f"  {item.answer}")
        used = f"{len(item.frame_times)} frames"
        if from_memory is not None:
            used += f" ({from_memory} from memory, {item.extra.get('from_buffer')} newest)"
        _say(f"  answered in {item.answer_delay_s:.2f} s from {used}")
        if item.frame_times:
            _say("  frames at " + " ".join(clock(t) for t in item.frame_times))
        if item.observed_frames:
            _say(
                f"  watched {item.observed_frames} new frames before this question, "
                f"{item.observe_s / item.observed_frames:.3f} s each"
            )
        if args.sheet and item.frame_times:
            target = Path(f"{args.sheet}-{number}.jpg")
            target.parent.mkdir(parents=True, exist_ok=True)
            newest = item.extra.get("from_buffer")
            contact_sheet(video, item.frame_times, newest=newest).save(target, quality=88)
            _say(f"  the frames it used: {target}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    parts = []
    if len(args.results) > 1:
        parts.append(render_overview(args.results, resamples=args.resamples))
    parts.extend(render_run(path, resamples=args.resamples) for path in args.results)
    text = "\n".join(parts)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        _say(f"Report written to {args.out}")
    else:
        _say(text)
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    _say(render_comparison(args.first, args.second))
    return 0


# -- self-check ---------------------------------------------------------------------


def cmd_selfcheck(args: argparse.Namespace) -> int:
    """Run every assistant on a synthetic video whose frames say what time it is."""
    from lva.testing import read_frame_number, write_test_video

    fps, seconds = 10, 12

    def oracle(frames: Sequence, prompt: str) -> str:
        """Reads the number on the newest frame and picks the option that shows it."""
        if not frames:
            return "A"
        number = read_frame_number(frames[-1].image)
        options = dict(re.findall(r"([A-D])\. (\d+);", prompt))
        for letter, text in options.items():
            if int(text) == number:
                return letter
        return "none of the options shows the frame I see"

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        write_test_video(root / "videos" / "clock.mp4", seconds=seconds, fps=fps)
        queries = []
        for n, (ask, slot) in enumerate([(2.5, 2), (5.0, 0), (9.0, 3), (10.2, 1)]):
            # The clip is cut at the ask time rounded up, so the newest frame is that second's.
            shown = int(ovo.visible_until(ask, float(seconds), "ceil") * fps)
            options = [str(shown + d) for d in (7, 13, 21, 34)]
            options[slot] = str(shown)
            queries.append(
                ovo.Query(
                    qid=str(n),
                    item_id=n,
                    task="OCR",
                    video="clock.mp4",
                    ask_time=ask,
                    prompt=ovo.multiple_choice_prompt("Which number is on screen?", options),
                    gold=chr(65 + slot),
                    options=tuple(options),
                )
            )
        failures = []
        for kind, model, expect in (
            ("reread", FunctionModel(oracle), 1.0),
            ("recent", FunctionModel(oracle), 1.0),
            ("ring", FunctionModel(oracle), 1.0),
            ("memory", FunctionModel(oracle), 1.0),
            ("blind", ConstantModel("A"), None),
        ):
            assistant = build_assistant(
                kind,
                model,
                n_frames=4,
                window_s=2.0,
                observe_fps=1.0,
                embedder=ThumbnailEmbedder(),
                recent_frames=2,
                capacity=4,
            )
            out = root / f"{kind}.jsonl"
            run(
                queries,
                assistant,
                root / "videos",
                out,
                settings={"benchmark": {"name": "selfcheck", "split": "selfcheck"}},
                log=lambda message: None,
            )
            from lva.runner import read_results

            _, records = read_results(out)
            share = sum(record["strict"] for record in records) / len(records)
            verdict = "ok" if expect is None or share == expect else "FAILED"
            _say(f"  {kind:<7} {len(records)} questions, {100 * share:.0f}% right  {verdict}")
            if verdict != "ok":
                failures.append(kind)
        if failures:
            _say("Self-check failed for: " + ", ".join(failures))
            return 1
    _say(f"Self-check passed (live-video-assistant {__version__}).")
    return 0


# -- argument parsing ---------------------------------------------------------------


def _add_assistant_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--assistant", choices=ASSISTANTS, default="reread")
    parser.add_argument("--frames", type=int, default=16, help="frames per question")
    parser.add_argument("--window", type=float, help="seconds of history for 'recent'")
    parser.add_argument(
        "--observe-fps", type=float, default=1.0, help="frames a second fed to 'ring' and 'memory'"
    )
    memory = parser.add_argument_group("the 'memory' assistant")
    memory.add_argument(
        "--recent-frames", type=int, help="newest frames always used (default: half of --frames)"
    )
    memory.add_argument("--memory-size", type=int, default=256, help="frames the memory can hold")
    memory.add_argument(
        "--memory-keep", choices=KEEP_RULES, default="distinct", help="what a full memory keeps"
    )
    memory.add_argument(
        "--memory-select", choices=SELECT_RULES, default="question", help="what a question gets"
    )
    memory.add_argument(
        "--embedder", default=DEFAULT_EMBEDDER, help="hf:<image-text model id>, or thumb"
    )
    memory.add_argument("--embedder-dtype", help="float16 or float32 (default: by device)")
    memory.add_argument(
        "--memory-side",
        type=int,
        default=768,
        help="keep frames at most this many pixels on the longer side (0: as they arrive)",
    )
    memory.add_argument(
        "--encode-once",
        action="store_true",
        help="encode each frame for the model as it arrives, never at question time",
    )
    parser.add_argument("--model", required=True, help="hf:<id>, openai:<name> or constant:<text>")
    parser.add_argument("--device", help="cuda or cpu (default: cuda when available)")
    parser.add_argument("--dtype", help="float16, bfloat16 or float32 (default: by device)")
    parser.add_argument("--frames-as", choices=("auto", "video", "images"), default="auto")
    parser.add_argument("--base-url", help="server address for an openai: model")
    parser.add_argument("--label-times", action="store_true", help="openai: caption each frame")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lva", description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("selfcheck", help="check the install on a synthetic video").set_defaults(
        handler=cmd_selfcheck
    )

    ovo_parser = commands.add_parser("ovo", help="OVO-Bench data")
    ovo_commands = ovo_parser.add_subparsers(dest="ovo_command", required=True)
    fetch = ovo_commands.add_parser("fetch", help="download questions and a split's videos")
    fetch.add_argument("--data", required=True, help="folder for benchmark data")
    fetch.add_argument("--split", choices=splits.SPLITS, default="mini")
    fetch.add_argument("--tasks", nargs="+", choices=ovo.TASKS, help="only these tasks' videos")
    fetch.add_argument("--annotations-only", action="store_true", help="questions only")
    fetch.add_argument("--dry-run", action="store_true", help="show sizes, download no video")
    fetch.add_argument("--workers", type=int, default=4, help="parallel downloads")
    fetch.set_defaults(handler=cmd_ovo_fetch)
    info = ovo_commands.add_parser("info", help="sizes of the splits")
    info.add_argument("--data", required=True)
    info.set_defaults(handler=cmd_ovo_info)

    runner = commands.add_parser("run", help="run an assistant on a split")
    runner.add_argument("--data", required=True, help="folder holding the benchmark data")
    runner.add_argument("--split", choices=splits.SPLITS, default="mini")
    runner.add_argument("--tasks", nargs="+", choices=ovo.TASKS, help="only these tasks")
    runner.add_argument(
        "--limit", type=int, help="only N questions, spread evenly over the split (a quick look)"
    )
    _add_assistant_options(runner)
    runner.add_argument("--max-new-tokens", type=int, default=16)
    runner.add_argument("--max-side", type=int, help="downsize frames to this longer side")
    runner.add_argument("--rounding", choices=("ceil", "exact"), default="ceil")
    runner.add_argument("--out", help="results file (default: named after the settings)")
    runner.set_defaults(handler=cmd_run)

    ask = commands.add_parser("ask", help="ask questions about a video file of your own")
    ask.add_argument("--video", required=True, help="the video file")
    ask.add_argument(
        "--ask",
        nargs=2,
        action="append",
        required=True,
        metavar=("TIME", "QUESTION"),
        help="a moment (seconds or minutes:seconds) and a question; repeat for more",
    )
    _add_assistant_options(ask)
    ask.add_argument("--max-new-tokens", type=int, default=48)
    ask.add_argument("--max-side", type=int, help="downsize frames to this longer side")
    ask.add_argument("--sheet", help="save the frames each answer used as <SHEET>-<n>.jpg")
    ask.set_defaults(handler=cmd_ask, assistant="memory")

    report = commands.add_parser("report", help="tables from results files")
    report.add_argument("results", nargs="+")
    report.add_argument("--out", help="write the report to this file")
    report.add_argument("--resamples", type=int, default=2000, help="bootstrap resamples")
    report.set_defaults(handler=cmd_report)

    compare = commands.add_parser("compare", help="paired comparison of two runs")
    compare.add_argument("first")
    compare.add_argument("second")
    compare.set_defaults(handler=cmd_compare)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if getattr(args, "assistant", None) == "recent" and args.window is None:
        raise SystemExit("--assistant recent needs --window SECONDS")
    return int(args.handler(args))


if __name__ == "__main__":
    sys.exit(main())
