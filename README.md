# Live video assistant

The goal: an assistant that watches a video stream, remembers what happened, and answers
questions about it while the stream is still running, on one 16 GB GPU and without
training a model.

Think of smart glasses: "where did I put the screwdriver?" has to be answered in about a
second, from something seen four minutes ago, by a system that cannot keep every frame.

**Status: stages 1 to 3 of 4 are built and measured on the `dev` split; the final `test`
split has not been run.** On one T4, encoding each frame once cut the median answer delay
from 1.59 s to 0.43 s with SmolVLM2-2.2B (694 of 699 answers unchanged) and from 3.16 s to
2.38 s with InternVL3.5-4B (all 699 unchanged). The memory itself has not shown an accuracy
benefit over simpler assistants with either model. See [Results](#results).

| Stage | What it adds | State |
|---|---|---|
| 1. Baselines | Simple assistants, and a harness that measures accuracy, answer delay and memory | Built, measured on `dev` |
| 2. Memory | The newest frames kept as they are, older moments in a fixed-size memory searched by question | Built, measured on `dev` |
| 3. Speed | Each frame encoded once as it arrives; no vision work at question time | Built, measured on `dev` |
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

**These are `dev` results, used to choose settings. The `test` split has not been run**, so
nothing here is confirmed yet. Every number is SmolVLM2-2.2B-Instruct in half precision on
one Tesla T4, on the 699 `dev` questions, with 16 frames per question, unless a row or
section says otherwise. No question failed in any run. The analysis plan was still marked as
a draft when the SmolVLM2 runs were made. The raw answers, the full report and every comparison are in
[`results/published/dev`](results/published/dev).

### Encoding each frame once: 3.7 times faster, almost the same answers

The memory assistant with 12 newest and 4 remembered frames, the split the plan's rule
picked on `dev`:

| | Pictures | `--encode-once` |
|---|---:|---:|
| Answer delay, median (s) | 1.59 | **0.43** |
| Answer delay, 95th percentile (s) | 1.77 | **0.53** |
| Frames and vectors held, most at any question (MB) | 340.0 | **85.6** |
| Compute per second of stream while watching (s) | **0.029** | 0.099 |
| Accuracy, official rule (%) | 39.8 | 39.8 |

694 of 699 answers are the same text, and every question was answered faster. The price is
about 3.4 times more work while watching, still about a tenth of a second per second of
stream at one frame a second.

### Accuracy: the memory has not shown a benefit

| Run | Official % | 95% interval | Strict % | Median delay (s) | 95th percentile (s) | Peak GPU (MB) |
|---|---:|---:|---:|---:|---:|---:|
| `memory`, 8 + 8, keeps `even`, picks by `even` | 41.5 | 36.6 to 46.7 | 43.5 | 1.51 | 1.67 | 5583 |
| `recent`, last 32 s | 41.5 | 36.8 to 46.8 | 44.3 | 1.76 | 2.05 | 4836 |
| `recent`, last 8 s | 41.3 | 36.5 to 46.7 | 44.3 | 1.62 | 1.99 | 4836 |
| `reread`, 8 frames | 41.3 | 36.9 to 46.3 | 41.6 | 0.90 | 1.12 | 4617 |
| `ring` | 41.2 | 36.4 to 46.2 | 44.1 | 1.59 | 1.95 | 4836 |
| `memory`, 8 + 8, keeps `distinct`, picks by `even` | 40.8 | 36.0 to 45.9 | 43.0 | 1.49 | 1.58 | 5583 |
| `memory`, 12 + 4, **encode-once** | 39.8 | 35.3 to 44.7 | 42.3 | 0.43 | 0.53 | 5571 |
| `memory`, 12 + 4 | 39.8 | 35.3 to 44.7 | 42.2 | 1.59 | 1.77 | 5583 |
| `memory`, 8 + 8 | 39.1 | 34.5 to 44.2 | 41.2 | 1.50 | 1.68 | 5583 |
| `memory`, 8 + 8, memory of 64 | 39.1 | 34.4 to 44.2 | 40.9 | 1.62 | 1.79 | 5583 |
| `memory`, 8 + 8, keeps `even`, picks by `question` | 38.7 | 34.1 to 43.8 | 41.1 | 1.46 | 1.59 | 5583 |
| `memory`, 4 + 12 | 38.6 | 34.0 to 43.9 | 40.6 | 1.59 | 1.76 | 5583 |
| `reread`, 32 frames | 37.9 | 33.1 to 43.8 | 42.5 | 3.53 | 4.18 | 5281 |
| `reread`, 16 frames | 37.5 | 32.7 to 42.9 | 39.8 | 1.68 | 1.99 | 4836 |
| `reread`, 64 frames | 37.3 | 32.8 to 42.6 | 43.3 | 6.45 | 7.59 | 6166 |
| `blind` | 35.9 | 32.0 to 40.6 | 35.9 | 0.08 | 0.09 | 4389 |

`memory, 12 + 4` means 12 newest and 4 remembered frames. Unless a row says otherwise, the
memory holds 256 frames, keeps `distinct` and picks by `question`.

- **Always giving the most common answer scores 42.3%.** No run beats that under the
  official rule. Under the strict rule some do, by at most 2 points, which is well inside
  the intervals.
- **Most overall differences between the runs with video are within chance.** `reread`
  with 8 frames is the exception. It gets more questions right than the memory assistant
  (38.5% against 33.2% with every question counted equally, p = 0.003, exact McNemar test,
  not corrected for the number of comparisons made).
- **More frames did not help `reread`.** Going from 8 to 64 frames made answers about 7
  times slower and got fewer questions right (30.0% against 38.5%, p < 0.001), mostly on
  the forward questions.

### The claims in the analysis plan, on `dev`

For the 12 + 4 split. Accuracies are task averages.

| Claim | Outcome | Numbers |
|---|---|---|
| Encode-once answers faster than `reread` at the same accuracy, and keeps up with the stream | Holds | 0.43 s against 1.68 s; 39.8% against 37.5%; 0.099 s of compute per second of stream |
| The frames held never exceed the configured size | Holds | 256 at most |
| Memory beats `reread` on the past | Higher, but within chance | 44.5% against 42.6% |
| Memory is no worse than `recent` on the present | Fails, within chance | 63.0% against 65.2% (last 8 s) and 63.3% (last 32 s) |
| Looking at content beats an even spread on the past | Fails, within chance | 44.5% against 47.3% (the even spread uses 8 + 8) |

### Why the forward questions score low

On forward questions the control without video beats the memory assistant (29.3% against
16.1% of questions). 203 of these 403 questions want a yes or no, and with 12 + 4 frames
the model:

- gave something else, such as "man", 107 times;
- gave the right word in lowercase 27 times. The official rule counts "yes" as wrong when
  the answer is "Yes"; the strict rule accepts it.

So part of the low overall score is this small model not following the answer format, not
only which frames it was shown.

### The same comparison with a stronger model

InternVL3.5-4B, with the same prompts, scoring and frame budget. The runs, the predictions
and the rule for going on were [written down](docs/plan-stronger-model.md) before any `dev`
score of this model. One bug was fixed after a first fit check and is listed there. Raw
answers and comparisons are in
[`results/published/dev-internvl3.5-4b`](results/published/dev-internvl3.5-4b).

| Run, 16 frames | Past | Now | Forward | Official % | 95% interval | Median delay (s) | Peak GPU (MB) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `recent`, last 8 s | 49.3 | 71.9 | 45.5 | 55.6 | 51.1 to 60.2 | 3.28 | 10138 |
| `memory`, 12 + 4, keeps `even`, picks by `even` | 45.5 | 67.8 | 50.7 | 54.6 | 50.4 to 59.4 | 3.14 | 10870 |
| `memory`, 12 + 4 | 44.1 | 66.8 | 50.4 | 53.8 | 49.5 to 58.7 | 3.16 | 10870 |
| `memory`, 12 + 4, **encode-once** | 44.1 | 66.8 | 50.4 | 53.8 | 49.5 to 58.7 | 2.38 | 11203 |
| `reread` | 41.4 | 64.7 | 46.1 | 50.8 | 46.8 to 55.2 | 3.33 | 10138 |
| `blind` | 48.4 | 32.3 | 28.3 | 36.3 | 32.6 to 40.5 | 0.12 | 9156 |

The strict scores are the same. Always giving the most common answer scores 42.3%.

| Prediction | Outcome | Numbers |
|---|---|---|
| P1. The model follows the yes/no format | Holds | 203 of 203 |
| P2. Memory beats the most common answer | Holds | 53.8% against 42.3% |
| P3. Content-based memory beats even memory on the past | Fails, within chance | 44.1% against 45.5%, p = 1.00 |
| P4. Memory is no lower than `recent` on the present | Fails | 66.8% against 71.9%, p = 0.023 |
| P5. Memory beats `reread` on the past | Higher, but within chance | 44.1% against 41.4%, p = 0.85 |
| P6. Encode-once is faster at the same accuracy, by less than 3.7 times | Holds | 2.38 s against 3.16 s (1.3 times), all 699 answers the same |

The p-values are exact McNemar tests on pooled questions, not corrected for the number of
comparisons.

- **The model mattered, the choice of frames did not.** With the same frames, the stronger
  model gets 52.4% of questions right against 33.2%. Almost all of the gain is on the forward
  questions (47.6% against 16.1%).
- **On the past, no run with video is clearly better than no video.** The memory got 43 of the
  100 questions right and `blind` 45. These questions do not show that any of these
  assistants remembers.
- **Encode-once helps less here.** The language model takes a larger share of the time, and
  frames take as much room encoded as they do as pictures (336 MB against 340 MB at most).
  Compute per second of stream rises from 0.030 s to 0.078 s.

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

The code is under the MIT licence. This repository holds no benchmark questions or
videos: they are downloaded from their publishers when you run `lva ovo fetch`. The published
result files do hold the benchmark's correct answers and video names. OVO-Bench's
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
