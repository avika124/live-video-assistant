"""The memory must stay a fixed size, keep what is distinct, and hand back what was asked for."""

from __future__ import annotations

import itertools

import numpy as np
import pytest
from PIL import Image

from lva.assistants import MemoryAssistant, build_assistant, item_bytes
from lva.bench import ovo
from lva.memory import FrameMemory
from lva.models import ConstantModel, FunctionModel
from lva.models.base import EncodedFrame, Generation
from lva.models.embed import ThumbnailEmbedder, load_embedder, unit_rows
from lva.runner import read_results, run
from lva.testing import frame_picture, read_frame_number
from lva.video import Frame

FPS = 10
SCENE_SECONDS = 5  # the synthetic stream changes "scene" every five seconds
SETTINGS = {"benchmark": {"name": "test", "split": "test"}}


def direction(index: int, size: int = 8) -> np.ndarray:
    vector = np.zeros(size, dtype=np.float32)
    vector[index] = 1.0
    return vector


# -- the store ----------------------------------------------------------------------


def fill(memory: FrameMemory, scenes: list[int]) -> None:
    """Offer one frame a second; frame t belongs to scene ``scenes[t]``."""
    for t, scene in enumerate(scenes):
        memory.add(f"frame {t}", float(t), direction(scene))


def test_distinct_rule_shrinks_stretches_where_nothing_changes():
    # 20 s of scene 0, one second of scene 1, 20 s of scene 2, one second of scene 3.
    scenes = [0] * 20 + [1] + [2] * 20 + [3]
    memory = FrameMemory(6, keep="distinct")
    fill(memory, scenes)
    kept = [moment.t for moment in memory.moments]
    assert len(memory) == 6 and memory.offered == 42
    assert kept[0] == 0.0 and kept[-1] == 41.0  # the first and the newest frame always stay
    assert 20.0 in kept  # the one-second scene survived 40 look-alike neighbours
    assert sorted({scenes[int(t)] for t in kept}) == [0, 1, 2, 3]


def test_every_offered_frame_is_stood_for_by_a_kept_one():
    rng = np.random.default_rng(7)
    for rule in ("distinct", "even"):
        memory = FrameMemory(9, keep=rule)
        for t in range(500):
            memory.add(t, float(t), unit_rows(rng.standard_normal((1, 16)))[0])
            assert len(memory) <= 9  # never over capacity, however long the stream
        moments = memory.moments
        assert sum(moment.count for moment in moments) == memory.offered == 500
        assert moments[0].start == 0.0 and moments[-1].end == 499.0
        for earlier, later in itertools.pairwise(moments):
            assert earlier.start <= earlier.t <= earlier.end < later.start
        assert memory.vector_bytes == (9 + 1) * 16 * 4  # allocated once, never grows


def test_even_rule_keeps_frames_evenly_spread_over_the_stream():
    memory = FrameMemory(8, keep="even")
    fill(memory, [0] * 100)
    kept = [moment.t for moment in memory.moments]
    assert kept == [0.0, 16.0, 32.0, 48.0, 64.0, 80.0, 96.0]
    assert all(m.count == 16 for m in memory.moments[:-1]) and memory.moments[-1].count == 4
    # the vectors move with their frames
    varied = FrameMemory(4, keep="even")
    fill(varied, [0, 1, 2, 3, 4, 5, 6])
    assert [m.t for m in varied.moments] == [0.0, 2.0, 4.0, 6.0]
    picked = varied.select(1, how="question", query=direction(4))
    assert [m.t for m in picked] == [4.0]


def test_select_by_question_returns_the_closest_moments_in_time_order():
    memory = FrameMemory(10)
    fill(memory, [0, 1, 2, 1, 3, 1, 4])
    assert [m.t for m in memory.select(3, query=direction(1))] == [1.0, 3.0, 5.0]
    assert [m.t for m in memory.select(2, query=direction(1))] == [1.0, 3.0]  # ties: the older
    assert [m.item for m in memory.select(1, query=direction(4))] == ["frame 6"]
    assert len(memory.select(99, query=direction(1))) == 7  # more than it holds: everything
    assert memory.select(0, query=direction(1)) == [] and FrameMemory(4).select(3) == []
    # a query between two scenes prefers the nearer one
    blend = unit_rows((0.9 * direction(2) + 0.4 * direction(3))[None, :])[0]
    assert [m.t for m in memory.select(2, query=blend)] == [2.0, 4.0]
    assert [m.t for m in memory.select(1, query=blend)] == [2.0]


def test_select_evenly_spreads_over_what_is_remembered():
    memory = FrameMemory(20)
    fill(memory, list(range(8)) + [0] * 3)  # 11 moments, t = 0 .. 10
    assert [m.t for m in memory.select(3, how="even")] == [0.0, 5.0, 10.0]
    assert [m.t for m in memory.select(1, how="even")] == [10.0]
    assert [m.t for m in memory.select(6, how="even")] == [0.0, 2.0, 4.0, 6.0, 8.0, 10.0]
    assert len(memory.select(10, how="even")) == 10


def test_memory_rejects_bad_use():
    with pytest.raises(ValueError):
        FrameMemory(1)
    with pytest.raises(ValueError):
        FrameMemory(8, keep="everything")
    memory = FrameMemory(4)
    memory.add("a", 1.0, direction(0))
    with pytest.raises(ValueError, match="time order"):
        memory.add("b", 1.0, direction(0))
    with pytest.raises(ValueError, match="same length"):
        memory.add("b", 2.0, np.ones(3))
    memory.add("b", 2.0, direction(1))
    with pytest.raises(ValueError, match="question's vector"):
        memory.select(1)
    with pytest.raises(ValueError, match="unknown rule"):
        memory.select(1, how="newest")


# -- embedders ----------------------------------------------------------------------


def test_thumbnail_embedder_tells_pictures_apart():
    embedder = ThumbnailEmbedder()
    pictures = [frame_picture(n) for n in (1, 1, 2, 3000)]
    vectors = embedder.embed_images(pictures)
    assert vectors.shape == (4, 64) and vectors.dtype == np.float32
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-5)
    assert vectors[0] @ vectors[1] == pytest.approx(1.0, abs=1e-5)
    assert vectors[0] @ vectors[2] < 0.99 and vectors[0] @ vectors[3] < 0.99
    plain = embedder.embed_images([Image.new("RGB", (40, 30), "gray")])
    assert np.isfinite(plain).all() and np.linalg.norm(plain[0]) == pytest.approx(1.0, abs=1e-5)
    first, again = embedder.embed_text("where is the cup"), embedder.embed_text("where is the cup")
    assert np.array_equal(first, again) and np.linalg.norm(first) == pytest.approx(1.0, abs=1e-5)
    assert not np.array_equal(first, embedder.embed_text("where is the knife"))
    assert embedder.describe() == {"kind": "thumbnail", "side": 8}


def test_embedder_specs_and_bad_vectors():
    assert isinstance(load_embedder("thumb"), ThumbnailEmbedder)
    with pytest.raises(ValueError, match="unknown embedder spec"):
        load_embedder("clip")
    with pytest.raises(FloatingPointError):
        unit_rows(np.array([[1.0, float("nan")]]))
    assert np.allclose(unit_rows(np.zeros((1, 4))), 0.5)


# -- the assistant on a stream ------------------------------------------------------


class SceneEmbedder:
    """Knows which scene a synthetic frame belongs to, and reads "scene N" in a question."""

    def __init__(self) -> None:
        self.text_calls: list[str] = []
        self.image_calls = 0

    def embed_images(self, images):
        self.image_calls += len(images)
        scenes = [read_frame_number(image) // (FPS * SCENE_SECONDS) for image in images]
        return np.stack([direction(scene) for scene in scenes])

    def embed_text(self, text):
        self.text_calls.append(text)
        return direction(int(text.rsplit("scene ", 1)[1].split()[0].rstrip("?")))

    def describe(self):
        return {"kind": "scene"}


def scene_question(qid: str, ask: float, scene: int, video: str = "long.mp4") -> ovo.Query:
    text = f"What happened in scene {scene}?"
    return ovo.Query(
        qid=qid, item_id=int(qid), task="EPM", video=video, ask_time=ask,
        prompt=ovo.multiple_choice_prompt(text, ["this", "that"]), gold="A",
        options=("this", "that"), focus=text,
    )  # fmt: skip


def seen_seconds(frames, prompt):
    """A model that answers with the second each frame it was given comes from."""
    return " ".join(str(read_frame_number(frame.image) // FPS) for frame in frames)


@pytest.fixture
def long_video(make_video):
    """40 seconds, eight scenes of five seconds each."""
    return make_video("long.mp4", seconds=40, fps=FPS).parent


def go(assistant, videos, out, queries):
    return run(queries, assistant, videos, out, settings=SETTINGS, log=lambda message: None)


def test_a_question_gets_the_newest_frames_and_the_remembered_ones_that_match(long_video, tmp_path):
    embedder = SceneEmbedder()
    assistant = MemoryAssistant(
        FunctionModel(seen_seconds), embedder, n_frames=6, recent_frames=2, capacity=64
    )
    queries = [scene_question("0", 30.0, scene=1), scene_question("1", 38.0, scene=4)]
    go(assistant, long_video, tmp_path / "m.jsonl", queries)
    header, records = read_results(tmp_path / "m.jsonl")
    first, second = records
    # Scene 1 is seconds 5 to 9. Four of them from memory, then the two newest frames.
    assert first["response"] == "5 6 7 8 29 30"
    assert first["frame_times"] == [5.0, 6.0, 7.0, 8.0, 29.0, 30.0]
    assert first["extra"] == {
        "from_memory": 4, "from_buffer": 2, "remembered": 29, "offered": 29,
        "held_mb": first["extra"]["held_mb"], "gpu_peak_before_mb": None,  # no GPU here
    }  # fmt: skip
    assert second["response"] == "20 21 22 23 37 38"  # scene 4 is seconds 20 to 24
    assert all(max(r["frame_times"]) <= r["visible_until"] for r in records)
    assert all(r["n_frames"] == 6 and r["error"] is None for r in records)
    assert embedder.text_calls == ["What happened in scene 1?", "What happened in scene 4?"]
    assert embedder.image_calls == 39  # every arriving frame embedded once, seconds 0 to 38
    assert sum(r["observed_frames"] for r in records) == 39
    described = header["settings"]["assistant"]
    assert described["kind"] == "memory" and described["embedder"] == {"kind": "scene"}
    assert (described["recent_frames"], described["capacity"]) == (2, 64)
    assert (described["keep"], described["select"]) == ("distinct", "question")


def test_a_young_stream_uses_what_there_is_without_searching(long_video, tmp_path):
    embedder = SceneEmbedder()
    assistant = MemoryAssistant(
        FunctionModel(seen_seconds), embedder, n_frames=6, recent_frames=2, capacity=64
    )
    go(assistant, long_video, tmp_path / "y.jsonl", [scene_question("0", 4.0, scene=0)])
    record = read_results(tmp_path / "y.jsonl")[1][0]
    assert record["response"] == "0 1 2 3 4"  # five seconds old: all of it fits the budget
    assert embedder.text_calls == []  # nothing to choose between, so no search


def test_a_full_memory_stays_flat_and_still_finds_an_early_scene(long_video, tmp_path):
    assistant = MemoryAssistant(
        FunctionModel(seen_seconds), SceneEmbedder(), n_frames=4, recent_frames=2, capacity=8
    )
    queries = [scene_question(str(n), ask, scene=0) for n, ask in enumerate([12.0, 25.0, 39.0])]
    go(assistant, long_video, tmp_path / "flat.jsonl", queries)
    records = read_results(tmp_path / "flat.jsonl")[1]
    assert [r["extra"]["remembered"] for r in records] == [8, 8, 8]  # capacity, not stream length
    assert [r["extra"]["offered"] for r in records] == [11, 24, 38]
    sizes = [r["extra"]["held_mb"] for r in records]
    assert sizes[0] == sizes[1] == sizes[2] > 0
    # Eight scenes went by; with room for eight frames, scene 0 is still there to be found.
    last = [int(second) for second in records[-1]["response"].split()]
    assert last[-2:] == [38, 39] and any(second < 5 for second in last[:-2])


def test_even_rules_give_a_bounded_version_of_rereading(long_video, tmp_path):
    assistant = build_assistant(
        "memory", FunctionModel(seen_seconds), n_frames=5, recent_frames=1, capacity=8,
        keep="even", select="even", embedder=SceneEmbedder(),
    )  # fmt: skip
    go(assistant, long_video, tmp_path / "even.jsonl", [scene_question("0", 39.0, scene=3)])
    record = read_results(tmp_path / "even.jsonl")[1][0]
    assert record["response"] == "0 8 24 32 39"  # spread over the past, plus the newest frame
    assert record["extra"]["remembered"] == 5


def test_each_video_starts_with_an_empty_memory(make_video, tmp_path):
    videos = make_video("long.mp4", seconds=40, fps=FPS).parent
    make_video("other.mp4", seconds=12, fps=FPS)
    assistant = MemoryAssistant(
        FunctionModel(seen_seconds), SceneEmbedder(), n_frames=6, recent_frames=2, capacity=64
    )
    queries = [scene_question("0", 30.0, 1), scene_question("1", 3.0, 0, video="other.mp4")]
    go(assistant, videos, tmp_path / "two.jsonl", queries)
    by_video = {r["video"]: r for r in read_results(tmp_path / "two.jsonl")[1]}
    assert by_video["other.mp4"]["response"] == "0 1 2 3"
    assert by_video["other.mp4"]["extra"]["offered"] == 2


class EncodingModel:
    """A model that can encode frames ahead of time, and says which form it was given."""

    def __init__(self) -> None:
        self.encoded: list[float] = []

    def encode(self, frame: Frame) -> EncodedFrame:
        self.encoded.append(frame.t)
        return EncodedFrame(t=frame.t, features=read_frame_number(frame.image), nbytes=1000)

    def generate(self, frames, prompt, max_new_tokens=16):
        kinds = {type(frame).__name__ for frame in frames}
        seconds = " ".join(str(frame.features // FPS) for frame in frames)
        return Generation(text=f"{'+'.join(sorted(kinds))}: {seconds}", seconds=0.0)

    def describe(self):
        return {"kind": "encoding"}


def test_encode_once_keeps_encoded_frames_and_no_pictures(long_video, tmp_path):
    model = EncodingModel()
    assistant = MemoryAssistant(
        model, SceneEmbedder(), n_frames=4, recent_frames=2, capacity=8, encode_once=True
    )
    queries = [scene_question("0", 12.0, scene=0), scene_question("1", 30.0, scene=0)]
    go(assistant, long_video, tmp_path / "once.jsonl", queries)
    records = read_results(tmp_path / "once.jsonl")[1]
    # Scene 0 (seconds 0 to 4) has shrunk to its first and last frame by now.
    assert records[0]["response"] == "EncodedFrame: 0 4 11 12"
    assert model.encoded == [float(second) for second in range(31)]  # each frame exactly once
    # 8 remembered + 2 in the buffer, 1000 bytes each, plus their small vectors
    assert records[1]["extra"]["held_mb"] == pytest.approx(10_000 / 2**20, abs=0.002)
    assert item_bytes(EncodedFrame(0.0, None, 1234)) == 1234
    assert item_bytes(Frame(0.0, Image.new("RGB", (10, 4)))) == 120
    with pytest.raises(ValueError, match="cannot encode frames"):
        MemoryAssistant(ConstantModel("A"), SceneEmbedder(), n_frames=4, encode_once=True)


def test_pictures_are_kept_small_enough_to_hold_hundreds(make_video, tmp_path):
    videos = make_video("long.mp4", seconds=12, fps=FPS, size=(384, 256)).parent
    sizes = []

    def note_sizes(frames, prompt):
        sizes.append({frame.image.size for frame in frames})
        return seen_seconds(frames, prompt)

    for side, expected in ((96, (96, 64)), (None, (384, 256)), (768, (384, 256))):
        assistant = MemoryAssistant(
            FunctionModel(note_sizes), SceneEmbedder(), n_frames=4, capacity=8, keep_side=side
        )
        go(assistant, videos, tmp_path / f"side{side}.jsonl", [scene_question("0", 9.0, 0)])
        record = read_results(tmp_path / f"side{side}.jsonl")[1][0]
        assert sizes[-1] == {expected}  # smaller than asked for is left alone
        assert record["response"].split()[-2:] == ["8", "9"]  # still the right frames
        held = 10 * expected[0] * expected[1] * 3 / 2**20  # 8 remembered + 2 in the buffer
        assert record["extra"]["held_mb"] == pytest.approx(held, rel=0.02)
        assert (
            read_results(tmp_path / f"side{side}.jsonl")[0]["settings"]["assistant"]["keep_side"]
            == side
        )
    with pytest.raises(ValueError, match="keep_side"):
        MemoryAssistant(ConstantModel("A"), ThumbnailEmbedder(), n_frames=4, keep_side=0)


def test_memory_settings_are_checked():
    model, embedder = ConstantModel("A"), ThumbnailEmbedder()
    with pytest.raises(ValueError, match="needs an embedder"):
        build_assistant("memory", model)
    for bad in (
        {"n_frames": 0},
        {"n_frames": 4, "recent_frames": 5},
        {"n_frames": 4, "recent_frames": -1},
        {"n_frames": 4, "observe_fps": 0},
        {"n_frames": 4, "keep": "all"},
        {"n_frames": 4, "select": "random"},
        {"n_frames": 4, "capacity": 1},
    ):
        with pytest.raises(ValueError):
            MemoryAssistant(model, embedder, **bad)
    assert MemoryAssistant(model, embedder, n_frames=16).recent_frames == 8  # half by default
    assert MemoryAssistant(model, embedder, n_frames=1).recent_frames == 1
