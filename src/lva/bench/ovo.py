"""OVO-Bench: questions asked at a moment of a video stream (Li et al., CVPR 2025).

This module turns the benchmark's annotation file into :class:`Query` objects and scores
answers. Prompts and the official scoring rule reproduce the benchmark's released code
(https://github.com/JoeLeelyf/OVO-Bench, MIT licence; see THIRD_PARTY_NOTICES.md) so that
numbers are comparable with the published leaderboard. The annotation file itself is
downloaded at set-up time and never stored in this repository.

Two scoring rules are provided:

* ``official`` is the benchmark's rule. It is lenient: a multiple-choice answer counts as
  right when the gold letter appears anywhere in the response, so "Answer: C" is right
  for both A and C.
* ``strict`` counts an answer only when it names one choice unambiguously.

Report the official number for comparison with other work and the strict one next to it.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# The exact benchmark release these loaders and scorers were written against.
CODE_REPO = "JoeLeelyf/OVO-Bench"
CODE_COMMIT = "c34093f9a072d93f9e1c6b923446dfba71f4528e"
ANNOTATION_FILE = "ovo_bench_new.json"
ANNOTATION_URL = (
    f"https://raw.githubusercontent.com/{CODE_REPO}/{CODE_COMMIT}/data/{ANNOTATION_FILE}"
)
ANNOTATION_SHA256 = "dc4a90daf26764dc8ab8b228ea4af864ba2ea50c2833ead8c9af6573f78ccf97"
DATASET_REPO = "JoeLeelyf/OVO-Bench"
DATASET_REVISION = "fec29e3385747b5642d995370143ba92d2819bd2"
VIDEO_PARTS = tuple(f"src_videos.tar.parta{c}" for c in "abcde")
VIDEO_PART_URL = (
    "https://huggingface.co/datasets/" + DATASET_REPO + "/resolve/" + DATASET_REVISION + "/{part}"
)
VIDEO_TAR_PREFIX = "./src_videos/"

BACKWARD = ("EPM", "ASI", "HLD")
REALTIME = ("OCR", "ACR", "ATR", "STU", "FPD", "OJR")
FORWARD = ("REC", "SSR", "CRR")
CATEGORIES = {"backward": BACKWARD, "realtime": REALTIME, "forward": FORWARD}
TASKS = BACKWARD + REALTIME + FORWARD
TASK_NAMES = {
    "EPM": "Episodic Memory",
    "ASI": "Action Sequence Identification",
    "HLD": "Hallucination Detection",
    "OCR": "Optical Character Recognition",
    "ACR": "Action Recognition",
    "ATR": "Attribute Recognition",
    "STU": "Spatial Understanding",
    "FPD": "Future Prediction",
    "OJR": "Object Recognition",
    "REC": "Repetition Event Count",
    "SSR": "Sequential Steps Recognition",
    "CRR": "Clues Reveal Responding",
}
CATEGORY_NAMES = {
    "backward": "Backward tracing",
    "realtime": "Real-time perception",
    "forward": "Forward responding",
}

# Prompt templates, byte for byte as in the benchmark's constant.py (typos, trailing spaces
# and curly quotes included). Do not tidy them: the wording is part of the benchmark.
_MULTIPLE_CHOICE_PROMPT = (
    "\n"
    "Question: {}\n"
    "Options:\n"
    "{}\n"
    "\n"
    "Respond only with the letter corresponding to your chosen option (e.g., A, B, C). \n"
    "Do not include any additional text or explanation in your response.\n"
)
_REC_PROMPT = (
    "\n"
    "You're watching a video in which people may perform a certain type of action repetively. \n"
    "The person performing this kind of action are referred to as 'they' in the following "
    "statement.\n"
    "You're task is to count how many times have different people in the video perform this "
    "kind of action in total.\n"
    "One complete motion counts as one. \n"
    "Now, answer the following question: {}\n"
    "Provide your answer as a single number (e.g., 0, 1, 2, 3…) indicating the total count.\n"
    "Do not include any additional text or explanation in your response.\n"
)
_SSR_PROMPT = (
    "\n"
    "You're watching a tutorial video which contain a sequential of steps. \n"
    "The following is one step from the whole procedures: \n"
    "{}\n"
    "Your task is to determine if the man or woman in the video is currently performing this "
    "step.\n"
    "Answer only with “Yes” or “No”.\n"
    "Do not include any additional text or explanation in your response.\n"
)
_CRR_PROMPT = (
    "\n"
    "You're responsible of answering questions based on the video content. \n"
    "The following question are relevant to the latest frames, i.e. the end of the video.\n"
    "{}\n"
    "Decide whether existing visual content, especially latest frames, i.e. frames that near "
    "the end of the video, provide enough information for answering the question.\n"
    "Answer only with “Yes” or “No”.\n"
    "Do not include any additional text or explanation in your response.\n"
)


def category_of(task: str) -> str:
    for category, tasks in CATEGORIES.items():
        if task in tasks:
            return category
    raise ValueError(f"unknown task {task!r}")


@dataclass(frozen=True)
class Query:
    """One question asked at one moment of one video stream."""

    qid: str  # unique: the item id, plus "_<n>" for the n-th moment of a forward item
    item_id: int
    task: str
    video: str  # path relative to the video folder
    ask_time: float  # seconds from the start of the stream
    prompt: str
    gold: str | int  # letter for multiple choice, count for REC, "Yes"/"No" for SSR and CRR
    options: tuple[str, ...] = ()
    focus: str = ""  # the bare question, without options or instructions; for memory search

    @property
    def category(self) -> str:
        return category_of(self.task)


def multiple_choice_prompt(question: str, options: list[str] | tuple[str, ...]) -> str:
    formatted = "; ".join(f"{chr(65 + i)}. {option}" for i, option in enumerate(options)) + ";"
    return _MULTIPLE_CHOICE_PROMPT.format(question, formatted)


def expand(item: dict[str, Any]) -> list[Query]:
    """All the queries one annotation item stands for."""
    task = item["task"]
    common = {"item_id": int(item["id"]), "task": task, "video": item["video"]}
    if task in BACKWARD or task in REALTIME:
        options = tuple(item["options"])
        gold_index = int(item["gt"])
        if not 0 <= gold_index < len(options):
            raise ValueError(f"item {item['id']}: gold index {gold_index} is not an option")
        return [
            Query(
                qid=str(item["id"]),
                ask_time=float(item["realtime"]),
                prompt=multiple_choice_prompt(item["question"], options),
                gold=chr(65 + gold_index),
                options=options,
                focus=item["question"],
                **common,
            )
        ]
    if task not in FORWARD:
        raise ValueError(f"item {item['id']}: unknown task {task!r}")
    queries = []
    for n, moment in enumerate(item["test_info"]):
        if task == "REC":
            text = "How many times did they " + item["activity"] + "?"
            prompt = _REC_PROMPT.format(text)
            gold: str | int = int(moment["count"])
        else:
            text = moment["step"] if task == "SSR" else item["question"]
            prompt = (_SSR_PROMPT if task == "SSR" else _CRR_PROMPT).format(text)
            gold = "Yes" if int(moment["type"]) == 1 else "No"
        queries.append(
            Query(
                qid=f"{item['id']}_{n}",
                ask_time=float(moment["realtime"]),
                prompt=prompt,
                gold=gold,
                focus=text,
                **common,
            )
        )
    return queries


def load_queries(path: str | Path) -> list[Query]:
    """Read an annotation file and return every query, in file order."""
    with open(path, encoding="utf-8") as handle:
        items = json.load(handle)
    if not isinstance(items, list):
        raise ValueError(f"{path}: expected a JSON list of annotation items")
    queries: list[Query] = []
    for item in items:
        queries.extend(expand(item))
    qids = [q.qid for q in queries]
    if len(set(qids)) != len(qids):
        raise ValueError(f"{path}: query ids are not unique")
    return queries


def file_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def visible_until(ask_time: float, duration: float | None, rounding: str = "ceil") -> float:
    """The last second of video the model may see for a question asked at ``ask_time``.

    The benchmark cuts each clip at the ask time rounded up to a whole second (and at the
    end of the video), so ``ceil`` is the setting comparable with published numbers.
    ``exact`` stops at the ask time itself.
    """
    if rounding == "ceil":
        end = float(math.ceil(ask_time))
    elif rounding == "exact":
        end = float(ask_time)
    else:
        raise ValueError(f"unknown rounding {rounding!r}")
    if duration is not None and end > duration:
        end = float(duration)
    return end


# -- scoring ------------------------------------------------------------------------


def score_official(task: str, gold: str | int, response: str | None) -> int:
    """1 or 0 under the benchmark's own rule (see OVOBenchScore.py in its repository)."""
    if response is None:
        return 0
    if task == "REC":
        return int("".join(re.findall(r"\d+", response)) == str(gold))
    if task in ("SSR", "CRR"):
        if response == str(gold)[0]:  # a bare "Y" or "N"
            return 1
        return int(str(gold) in response)
    return int(str(gold) in response)


_BRACKETS = r"[\(\[]?"
_LONE = re.compile(_BRACKETS + r"([A-Za-z])[\)\]]?[.:;,]?")
_LEADING = re.compile(_BRACKETS + r"([A-Z])(?:[\)\]][.:;,]?|[.:;,])(?=\s|$)")
_STATED = re.compile(
    r"\b(?i:answer|option|choice)\s*(?i:is)?\s*[:\-]?\s*"
    + _BRACKETS
    + r"([A-Z])(?=[\)\].:;,]|\s*$)"
)


def parse_choice(response: str, options: tuple[str, ...] | list[str]) -> str | None:
    """The single option letter a response clearly picks, or None.

    Accepted forms:

    * a letter alone, or alone on the first line: "B", "b", "(B)", "B."
    * a capital letter and punctuation, then anything: "B. unload the wheel", "(B) ..."
    * a stated choice: "Answer: B", "The answer is B."
    * the exact text of one option

    A capital A followed by a word ("A person in a blue shirt") is not a choice, and a
    response that names two different letters is ambiguous.
    """
    letters = [chr(65 + i) for i in range(len(options))]
    text = response.strip()
    if not text:
        return None
    picks: set[str] = set()
    lone = _LONE.fullmatch(text.splitlines()[0].strip())
    if lone:
        picks.add(lone.group(1).upper())
    else:
        leading = _LEADING.match(text)
        if leading:
            picks.add(leading.group(1))
            rest = text[leading.end() :].strip()
            second = _LONE.fullmatch(rest) or _LEADING.match(rest)
            if second:  # "A, B" names two choices
                picks.add(second.group(1).upper())
    picks.update(match.group(1) for match in _STATED.finditer(text))
    if picks:
        if len(picks) == 1 and next(iter(picks)) in letters:
            return next(iter(picks))
        return None
    normalised = text.rstrip(".;").strip().casefold()
    matches = [
        letters[i]
        for i, option in enumerate(options)
        if option.rstrip(".;").strip().casefold() == normalised
    ]
    return matches[0] if len(matches) == 1 else None


def parse_yes_no(response: str) -> str | None:
    """ "Yes" or "No" when the response starts with that word (or is a bare Y / N)."""
    word = re.match(r"[^A-Za-z]*([A-Za-z]+)", response)
    if not word:
        return None
    first = word.group(1).casefold()
    if first in ("yes", "no"):
        return first.capitalize()
    bare = re.fullmatch(r"[^A-Za-z]*([YyNn])[^A-Za-z]*", response)
    if bare:
        return "Yes" if bare.group(1) in "Yy" else "No"
    return None


def parse_count(response: str) -> int | None:
    """The number in a response that contains exactly one number."""
    numbers = re.findall(r"\d+", response)
    return int(numbers[0]) if len(numbers) == 1 else None


def score_strict(
    task: str, gold: str | int, response: str | None, options: tuple[str, ...] | list[str] = ()
) -> int:
    """1 only when the response names the right answer unambiguously."""
    if response is None:
        return 0
    if task == "REC":
        return int(parse_count(response) == int(gold))
    if task in ("SSR", "CRR"):
        return int(parse_yes_no(response) == gold)
    return int(parse_choice(response, options) == gold)
