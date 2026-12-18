"""Prompts and scoring must match the benchmark's released code."""

from __future__ import annotations

import hashlib
import json
import os

import pytest

from conftest import DATA
from lva.bench import ovo


@pytest.fixture(scope="module")
def queries():
    return {q.qid: q for q in ovo.load_queries(DATA / "mini_ovo.json")}


def test_items_expand_to_one_query_per_moment(queries):
    assert list(queries) == ["0", "1", "2_0", "2_1", "3_0", "3_1", "4_0", "4_1"]
    assert [q.category for q in queries.values()] == (["backward", "realtime"] + ["forward"] * 6)
    assert queries["0"].gold == "A" and queries["1"].gold == "B"
    assert queries["2_0"].gold == 0 and queries["2_1"].gold == 1
    assert queries["3_0"].gold == "Yes" and queries["3_1"].gold == "No"
    assert queries["4_0"].gold == "No" and queries["4_1"].gold == "Yes"
    assert queries["2_1"].ask_time == 5.0 and queries["4_1"].ask_time == 8.0


def test_prompts_are_the_benchmark_wording(queries):
    assert queries["1"].prompt == (
        "\nQuestion: Which number is on screen now?\nOptions:\nA. 77; B. 70; C. 83;\n\n"
        "Respond only with the letter corresponding to your chosen option (e.g., A, B, C). \n"
        "Do not include any additional text or explanation in your response.\n"
    )
    assert "Now, answer the following question: How many times did they wave a hand?\n" in (
        queries["2_0"].prompt
    )
    assert "The following is one step from the whole procedures: \npour water\n" in (
        queries["3_1"].prompt
    )
    assert "i.e. the end of the video.\nWhat does the person pick up?\nDecide whether" in (
        queries["4_0"].prompt
    )
    assert "Answer only with “Yes” or “No”." in queries["4_0"].prompt


def test_each_query_carries_its_bare_question(queries):
    # What a memory searches with: no answer options, no instructions.
    assert queries["1"].focus == "Which number is on screen now?"
    assert queries["2_0"].focus == queries["2_1"].focus == "How many times did they wave a hand?"
    assert queries["3_1"].focus == "pour water"
    assert queries["4_0"].focus == "What does the person pick up?"
    assert all(q.focus and q.focus in q.prompt for q in queries.values())


def test_a_gold_answer_outside_the_options_is_rejected():
    item = {"id": 9, "task": "EPM", "video": "v.mp4", "realtime": 1, "question": "?",
            "options": ["x", "y"], "gt": 2}  # fmt: skip
    with pytest.raises(ValueError):
        ovo.expand(item)
    with pytest.raises(ValueError):
        ovo.expand({**item, "task": "XYZ"})


def test_visible_until_follows_the_benchmark_clip_rule():
    assert ovo.visible_until(88.43, 300.0) == 89.0  # cut at the next whole second
    assert ovo.visible_until(88.0, 300.0) == 88.0
    assert ovo.visible_until(299.5, 299.8) == 299.8  # never past the end of the video
    assert ovo.visible_until(88.43, None) == 89.0
    assert ovo.visible_until(88.43, 300.0, "exact") == 88.43
    with pytest.raises(ValueError):
        ovo.visible_until(1.0, 2.0, "floor")


OPTIONS = ("a person with brown shirt", "a person with green shirt",
           "a person with blue shirt", "a person with white shirt")  # fmt: skip


@pytest.mark.parametrize(
    ("task", "gold", "response", "expected"),
    [
        # multiple choice: the gold letter anywhere in the response counts
        ("EPM", "B", "B", 1),
        ("EPM", "B", "The answer is B.", 1),
        ("EPM", "B", "C", 0),
        ("EPM", "A", "Answer: C", 1),  # the A of "Answer"
        ("EPM", "D", "ABCD", 1),
        ("EPM", "B", "b", 0),  # case matters
        ("EPM", "B", "", 0),
        ("EPM", "B", None, 0),
        # counting: all digits in the response, joined, must equal the count
        ("REC", 3, "3", 1),
        ("REC", 3, "3 times", 1),
        ("REC", 3, "2 or 3", 0),  # joins to "23"
        ("REC", 10, "1 0", 1),  # joins to "10"
        ("REC", 0, "none", 0),
        ("REC", 3, None, 0),
        # yes / no: the gold word as written, or a bare Y / N
        ("SSR", "Yes", "Yes", 1),
        ("SSR", "Yes", "Yes.", 1),
        ("SSR", "Yes", "yes", 0),  # case matters
        ("SSR", "Yes", "Y", 1),
        ("SSR", "No", "N", 1),
        ("CRR", "No", "No, not yet", 1),
        ("CRR", "No", "Not sure", 1),  # the No of "Not"
        ("CRR", "No", "Maybe", 0),
        ("CRR", "Yes", "No. Yes", 1),
        ("CRR", "Yes", None, 0),
    ],
)
def test_official_rule(task, gold, response, expected):
    assert ovo.score_official(task, gold, response) == expected


@pytest.mark.parametrize(
    ("response", "choice"),
    [
        ("B", "B"), ("b", "B"), ("(B)", "B"), ("B.", "B"), (" B \n", "B"),
        ("B\n\nBecause the shirt is green.", "B"),
        ("B. a person with green shirt", "B"),
        ("(C) a person with blue shirt", "C"),
        ("C: blue", "C"),
        ("Answer: C", "C"),
        ("The answer is B.", "B"),
        ("the correct answer is (D)", "D"),
        ("Option A", "A"),
        ("I think the answer is C.", "C"),
        ("A person with blue shirt", "C"),  # the text of option C, not the letter A
        ("a person with white shirt.", "D"),
        ("B. A person with green shirt", "B"),
        ("A person is talking", None),
        ("A or B", None),
        ("A, B", None),
        ("B. C.", None),
        ("E", None),  # not one of the four options
        ("ABCD", None),
        ("Based on the video, C", None),
        ("The answer is A person in blue", None),
        ("I cannot tell", None),
        ("", None),
    ],
)  # fmt: skip
def test_strict_choice_parser(response, choice):
    assert ovo.parse_choice(response, OPTIONS) == choice


def test_strict_rule():
    assert ovo.score_strict("EPM", "C", "Answer: C", OPTIONS) == 1
    assert ovo.score_strict("EPM", "A", "Answer: C", OPTIONS) == 0  # official gives 1 here
    assert ovo.score_strict("EPM", "D", "ABCD", OPTIONS) == 0
    assert ovo.score_strict("EPM", "D", None, OPTIONS) == 0
    assert ovo.score_strict("REC", 3, "I count 3.") == 1
    assert ovo.score_strict("REC", 3, "2 or 3") == 0
    assert ovo.score_strict("REC", 10, "1 0") == 0
    assert ovo.score_strict("SSR", "Yes", "yes, they are") == 1
    assert ovo.score_strict("SSR", "Yes", "“Yes”") == 1
    assert ovo.score_strict("SSR", "No", "N.") == 1
    assert ovo.score_strict("CRR", "Yes", "No. Yes") == 0  # first word decides
    assert ovo.score_strict("CRR", "No", "Not sure") == 0
    assert ovo.score_strict("CRR", "No", "N/A") == 0


def test_the_released_question_file_is_the_one_this_code_expects():
    """Runs when LVA_OVO_ANNOTATIONS points at the downloaded question file."""
    path = os.environ.get("LVA_OVO_ANNOTATIONS")
    if not path:
        pytest.skip("set LVA_OVO_ANNOTATIONS to the downloaded ovo_bench_new.json")
    assert ovo.file_sha256(path) == ovo.ANNOTATION_SHA256
    queries = ovo.load_queries(path)
    assert len(queries) == 3035
    assert len({q.video for q in queries}) == 644
    digest = hashlib.sha256()
    for q in queries:
        digest.update(f"{q.qid}\0{q.prompt}\0{q.gold}\n".encode())
    # Computed after checking the four prompt templates byte for byte against constant.py
    # of the benchmark's repository at CODE_COMMIT.
    assert digest.hexdigest() == (
        "66eadcbc833640ae2df70b129ab5e076cc8d3cd81fb1f4ce50724455ab572c0f"
    )
    with open(path, encoding="utf-8") as handle:
        assert len(json.load(handle)) == 1640
