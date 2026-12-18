from __future__ import annotations

import pytest

from lva.bench import splits
from lva.bench.ovo import Query
from lva.metrics import cluster_bootstrap, mcnemar_exact, percentile, wilson_interval


def _query(video: str, task: str = "EPM") -> Query:
    return Query(qid=video, item_id=0, task=task, video=video, ask_time=1.0, prompt="", gold="A")


def test_splits_are_fixed_nested_and_complete():
    videos = [f"source/{n}.mp4" for n in range(2000)]
    mini = {v for v in videos if splits.in_split(v, "mini")}
    dev = {v for v in videos if splits.in_split(v, "dev")}
    test = {v for v in videos if splits.in_split(v, "test")}
    assert mini < dev  # mini is inside dev
    assert dev.isdisjoint(test) and dev | test == set(videos)
    assert all(splits.in_split(v, "all") for v in videos)
    assert 0.15 < len(dev) / len(videos) < 0.25
    assert 0.02 < len(mini) / len(videos) < 0.06
    # The rule is a hash of the path, so these never change between machines or versions.
    # (Values checked independently with sha256sum.)
    assert [splits.bucket(v, 25) for v in ("a.mp4", "b.mp4", "c.mp4")] == [23, 15, 7]
    with pytest.raises(ValueError):
        splits.in_split("a.mp4", "train")


def test_select_filters_by_split_and_task():
    queries = [_query(f"v{n}.mp4", "EPM" if n % 2 else "OCR") for n in range(200)]
    chosen = splits.select(queries, "dev", ["OCR"])
    assert chosen and all(q.task == "OCR" and splits.in_split(q.video, "dev") for q in chosen)
    assert len(splits.select(queries, "all")) == 200


def test_wilson_interval():
    assert wilson_interval(5, 10) == pytest.approx((0.2366, 0.7634), abs=1e-4)
    assert wilson_interval(0, 10) == pytest.approx((0.0, 0.2775), abs=1e-4)
    assert wilson_interval(10, 10) == pytest.approx((0.7225, 1.0), abs=1e-4)
    assert wilson_interval(0, 0) == (0.0, 1.0)


def test_percentile():
    assert percentile([1, 2, 3, 4], 50) == 2.5
    assert percentile([5], 95) == 5
    assert percentile([4, 1, 3, 2], 0) == 1 and percentile([4, 1, 3, 2], 100) == 4
    assert percentile(list(range(101)), 95) == 95
    with pytest.raises(ValueError):
        percentile([], 50)


def test_mcnemar_exact():
    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(4, 4) == 1.0
    assert mcnemar_exact(0, 5) == pytest.approx(0.0625)
    assert mcnemar_exact(9, 1) == pytest.approx(22 / 1024)
    assert mcnemar_exact(1, 9) == mcnemar_exact(9, 1)


def test_cluster_bootstrap_resamples_whole_clusters():
    def mean(sample):
        return sum(sample) / len(sample) if sample else None

    same = {f"v{n}": [1, 1, 0, 0] for n in range(10)}
    assert cluster_bootstrap(same, mean, resamples=200) == (0.5, 0.5)  # clusters are identical
    mixed = {f"v{n}": [n % 2] * 4 for n in range(10)}
    low, high = cluster_bootstrap(mixed, mean, resamples=500, seed=1)
    assert low < 0.5 < high and low >= 0 and high <= 1
    assert cluster_bootstrap(mixed, mean, resamples=500, seed=1) == (low, high)  # repeatable
    assert cluster_bootstrap({}, mean) is None
    assert cluster_bootstrap(mixed, lambda sample: None, resamples=10) is None
    # A statistic defined on too few resamples gives no interval.
    rare = iter(range(10**6))
    assert cluster_bootstrap(mixed, lambda s: 0.5 if next(rare) % 20 == 0 else None) is None
    often = iter(range(10**6))
    assert cluster_bootstrap(mixed, lambda s: 0.5 if next(often) % 2 == 0 else None) == (0.5, 0.5)
