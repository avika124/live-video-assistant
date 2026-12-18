# Live video assistant

The goal: an assistant that watches a video stream, remembers what happened, and answers
questions about it while the stream is still running, on one 16 GB GPU and without
training a model.

Think of smart glasses: "where did I put the screwdriver?" has to be answered in about a
second, from something seen four minutes ago, by a system that cannot keep every frame.

**Status: stages 1 to 3 of 4 are built and tested on a CPU. Nothing has been measured on a
GPU yet**, so there is no accuracy or speed number to report; the results section below is
empty until the first runs are in. One notebook runs all of it on a free T4.

| Stage | What it adds | State |
|---|---|---|
| 1. Baselines | Simple assistants, and a harness that measures accuracy, answer delay and memory | Built, not yet measured |
| 2. Memory | The newest frames kept as they are, older moments in a fixed-size memory searched by question | Built, not yet measured |
| 3. Speed | Each frame encoded once as it arrives; no vision work at question time | Built, not yet measured |
| 4. Release | Results anyone can rerun, a demo, the benchmark contributed to lmms-eval | Not started |

## What is here

Four baseline assistants. They mark out what the memory assistant has to beat:

| Assistant | What it looks at for each question | Weakness |
|---|---|---|
| `reread` | Frames sampled evenly from the whole stream so far | Keeps the whole video; re-encodes its frames for every question |
| `recent` | Frames from the last few seconds only | Blind to anything earlier |
| `ring` | The newest frames of a fixed-size buffer, fed live | Same, with memory use that never grows |
| `blind` | Nothing | A control: what the wording of the questions gives away |

The memory assistant (`memory`), which is what the project is about:

- **It watches, it does not re-read.** Frames arrive at one a second. The newest few stay
  in a small buffer; each frame that leaves the buffer is offered to a long-term memory.
- **The memory has a fixed size.** When it is full, it finds the two neighbouring frames
  that look most alike and forgets one of them (`--memory-keep distinct`). Minutes in
  which nothing changes shrink to a frame or two; short moments that look different stay.
  "Look alike" is the similarity of vectors from an image-text model (SigLIP 2 by default).
- **A question searches it.** The question's wording is turned into a vector by the same
  model, and the remembered frames closest to it are handed to the language model together
  with the newest frames (`--memory-select question`). The total stays within the same
  frames-per-question budget as the baselines, so the comparison is like for like.
- **The honest comparison is built in.** `--memory-keep even --memory-select even` keeps
  and returns an even spread with no look at content. If the method does not beat that,
  looking at content was not worth its cost.
- **Each frame is encoded once** (`--encode-once`). The frame goes through the language
  model's vision encoder when it arrives and only the result is kept. A question then
  needs no image processing and no vision encoder. Before a run starts the command checks
  that this reproduces what pictures give, and refuses to run if it does not. On a CPU,
  with both SmolVLM2 models, the answers were the same text in every case tried.
- **What it holds stays bounded.** Frames wider or taller than 768 pixels are shrunk
  before they are kept (`--memory-side`), so the frames held do not depend on the camera's
  resolution, and the report shows how many megabytes were held at most.

A harness built so the numbers can be trusted:

- **No peeking at the future.** An assistant reaches the video only through a clock the
  runner owns. Asking for a frame later than the question raises an error and stops the run.
- **The right frame, exactly.** Tests use synthetic videos in which every frame encodes its
  own number, so a seek that lands one frame off fails a test. Reordered frames, sparse
  keyframes, variable frame rate, late-starting streams and sideways phone video are covered.
- **The benchmark's own rules.** Prompts are byte-identical to the released
  [OVO-Bench](https://github.com/JoeLeelyf/OVO-Bench) code and scoring follows its rule.
  That rule is lenient (a multiple-choice answer counts when the gold letter appears
  anywhere in the reply, so "Answer: C" is also right for A), so every table shows a strict
  score next to it, and what always giving the most common answer would get.
- **Cost, not only accuracy.** Each question records answer delay, frames and tokens used,
  and peak GPU memory. Time spent reading the video file is measured separately, because a
  live system gets frames from a camera.
- **Runs that survive.** Results are written question by question. A stopped run continues
  with the same command, a question that failed is asked again, and a results file cannot
  silently mix two settings. A video that cannot be read fails its own questions, not
  the run, and the report says how many failed.
- **A 46 GB benchmark on a small disk.** The videos ship as one split tar archive. The
  downloader reads the archive's layout with HTTP range requests and fetches only the
  videos a split needs.

## Try it in a minute

No GPU and no download needed:

```bash
pip install -e ".[dev]"
lva selfcheck
pytest
```

`lva selfcheck` runs every assistant on a synthetic video whose frames show the time, and
checks that each one saw exactly the frames it should have.

The tests pass on Python 3.10, 3.12 and 3.13, with PyAV 15 to 19, Pillow 10 to 13 and
NumPy 1.26 to 2.5. Model runs were developed with PyTorch 2.15 and Transformers 5.27, on
a CPU.

Two more tests check real models (frames encoded ahead must give the same answers as
pictures; the embedder must return unit vectors in one space). They download weights, so
they run only when asked:

```bash
LVA_TEST_MODEL=HuggingFaceTB/SmolVLM2-256M-Video-Instruct \
LVA_TEST_EMBEDDER=google/siglip2-base-patch16-224 pytest tests/test_real_models.py
```

## Ask your own video

```bash
pip install -e ".[hf]"
lva ask --video kitchen.mp4 --model hf:HuggingFaceTB/SmolVLM2-2.2B-Instruct \
    --ask 2:10 "Where did I put the screwdriver?" \
    --ask 4:30 "What did I pick up after that?" --sheet sheets/kitchen
```

The video is played once as a live stream. Each question is asked at its moment and sees
nothing later. `--sheet` saves one picture per question with the frames the assistant
used, marked as newest or from memory, so you can see what the memory brought back. It
uses the memory assistant unless `--assistant` says otherwise.

## Run on a GPU

```bash
pip install -e ".[hf]"
lva ovo fetch --data data/ovo --split mini
lva run --data data/ovo --split mini --assistant reread --frames 16 \
    --model hf:HuggingFaceTB/SmolVLM2-2.2B-Instruct
lva run --data data/ovo --split mini --assistant memory --frames 16 --encode-once \
    --model hf:HuggingFaceTB/SmolVLM2-2.2B-Instruct
lva report results/*.jsonl
lva compare results/<one run>.jsonl results/<another run>.jsonl
```

[`notebooks/run_on_t4.ipynb`](notebooks/run_on_t4.ipynb) runs all three stages on a free
Colab or Kaggle T4: the control, the baselines, the memory assistant, its comparison, and
the encode-once variant, then the report and the paired comparisons.

Any image-text-to-text model on the Hugging Face hub can be passed with `hf:<model id>`. A
model behind an OpenAI-compatible server (vLLM, or a hosted API) works with
`--model openai:<name> --base-url <address>`.

## The benchmark and the splits

[OVO-Bench](https://arxiv.org/abs/2501.05510) (CVPR 2025) asks questions at a moment of a
video stream, in three groups: about the past (backward tracing), about now (real-time
perception), and questions that can only be answered once more has happened (forward
responding). The released question file holds 1,640 items on 644 videos, which expand to
3,035 questions: 1,468 multiple-choice ones and 1,567 moments of the forward tasks.

Videos are assigned to splits by a hash of their path, so the splits are the same everywhere:

| Split | Videos | Questions | Download | Used for |
|---|---:|---:|---:|---|
| `mini` | 26 | 175 | 1.8 GB | Checking that a run works |
| `dev` | 126 | 699 | 9.5 GB | Choosing settings |
| `test` | 518 | 2,336 | 36.8 GB | Reported numbers |
| `all` | 644 | 3,035 | 46.3 GB | Comparison with the public leaderboard |

`mini` is part of `dev`. `dev` and `test` share no video.

## How a run is measured

[`docs/analysis-plan.md`](docs/analysis-plan.md) fixes the protocol before any result
exists: what the model may see, how answers are scored, which statistics are reported, and
what will count as memory helping. In short:

- A question asked at second 88.43 sees the stream up to second 89, as in the benchmark's
  own clips.
- Accuracy is averaged per task, then per group, then over the three groups.
- Answer delay is the wall-clock time from the question to the full answer, without the
  time spent reading the video file.
- Intervals are 95%: Wilson per task, and a bootstrap over whole videos for the averages.

## Results

None yet. This section will hold the output of `lva report` for every run, with the model,
the split, the number of frames and the GPU named next to every number.

## Layout

```
src/lva/video.py          frame-accurate reading, and the clock that hides the future
src/lva/assistants.py     the baseline assistants and the memory assistant
src/lva/memory.py         the fixed-size memory: what it keeps, what a question gets
src/lva/runner.py         plays streams, asks questions, records answers and costs
src/lva/report.py         tables, intervals, paired comparison of two runs
src/lva/demo.py           questions on one video of your own, and the frames behind each answer
src/lva/bench/ovo.py      OVO-Bench questions, prompts and scoring
src/lva/bench/splits.py   the fixed splits
src/lva/bench/remote_tar.py   single files out of a remote tar archive
src/lva/models/           model adapters: in-process, HTTP, and controls
src/lva/models/embed.py   embedders, which turn frames and questions into vectors
src/lva/testing.py        synthetic videos whose frames say which frame they are
tests/                    the test suite
```

## Data and licences

The code is under the MIT licence. This repository holds no benchmark data: questions and
videos are downloaded from their publishers when you run `lva ovo fetch`. OVO-Bench's
repository states CC BY-NC-SA 4.0 for the benchmark and its dataset page states
CC BY-SA 4.0; its videos come from other datasets (Ego4D, COIN, YouCook2 and others) that
have their own terms. Check those terms before using or sharing the data.

The prompt wording in `src/lva/bench/ovo.py` is taken from OVO-Bench's code (MIT); see
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

If you use the benchmark, cite it:

```bibtex
@misc{li2025ovobenchfarvideollmsrealworld,
      title={OVO-Bench: How Far is Your Video-LLMs from Real-World Online Video Understanding?},
      author={Yifei Li and Junbo Niu and Ziyang Miao and Chunjiang Ge and Yuanhang Zhou and Qihao He and Xiaoyi Dong and Haodong Duan and Shuangrui Ding and Rui Qian and Pan Zhang and Yuhang Zang and Yuhang Cao and Conghui He and Jiaqi Wang},
      year={2025},
      eprint={2501.05510},
      archivePrefix={arXiv},
      primaryClass={cs.CV},
      url={https://arxiv.org/abs/2501.05510},
}
```
