# Analysis plan

Written on 2026-12-16, before any GPU run; the parts on stages 2 and 3 were added the
same day, also before any GPU run. It fixes what is measured and how, so that results
cannot shape the rules after the fact. Changes after the first run go in the "Deviations"
section at the end, with a date and a reason.

**Confirmed by its author on 22 December 2026, after the `dev` runs and before any `test`
run.** The text was not changed between the `dev` runs and this confirmation. The choices
marked *(choice)* are now fixed.

## 1. Questions

Stage 1 asks: what do simple baselines score, and what do they cost, on one 16 GB GPU?

Stages 2 and 3 are judged against these baselines. Stated before any of them was measured:

- **Memory helps the past.** With the same number of frames per question, the memory
  assistant scores higher than `reread` on the backward-tracing tasks.
- **Memory does not hurt the present.** It scores no lower than `recent` on the real-time
  tasks.
- **Looking at content is worth it.** The memory assistant scores higher on the
  backward-tracing tasks than the same assistant with the `even` rules, which keep and
  return an even spread of frames with no look at content.
- **Speed.** The stage 3 assistant answers with a lower median delay than `reread` at the
  same accuracy, and its compute per second of stream stays below one second, so it keeps
  up with a live stream.
- **Flat memory.** The frames the memory assistant holds never exceed the configured
  size, whatever the length of the stream. (This one is also enforced by a test.)

"The memory assistant" in these claims is the configuration of section 5b. A claim that
fails is reported as failed; the configuration is not changed afterwards to rescue it.

Each claim is first checked on the `dev` split and then confirmed once on `test`. A claim
that holds on `dev` and fails on `test` is reported as failed.

## 2. Data

- Benchmark: OVO-Bench, code repository `JoeLeelyf/OVO-Bench` at commit
  `c34093f9a072d93f9e1c6b923446dfba71f4528e`.
- Question file: `data/ovo_bench_new.json`, SHA-256
  `dc4a90daf26764dc8ab8b228ea4af864ba2ea50c2833ead8c9af6573f78ccf97`. It holds 1,640 items
  on 644 videos, which expand to 3,035 questions (1,468 multiple-choice, 1,567 moments of
  the forward tasks).
- Videos: Hugging Face dataset `JoeLeelyf/OVO-Bench`, revision
  `fec29e3385747b5642d995370143ba92d2819bd2`, the `src_videos` archive.

Splits are by video. A video is in `dev` when the SHA-256 hash of its path, read as a
number, is divisible by 5, and in `mini` when it is divisible by 25. Everything else is
`test`.

| Split | Videos | Questions | Purpose |
|---|---:|---:|---|
| `mini` | 26 | 175 | Checking that a run works. Too small for conclusions. |
| `dev` | 126 | 699 | Choosing settings. |
| `test` | 518 | 2,336 | Reported numbers. Run once per final configuration. |
| `all` | 644 | 3,035 | Comparison with the public leaderboard. |

Numbers on `all` include the `dev` videos that settings were chosen on. They are reported
for comparison with published results and labelled as such; `test` is the clean number.

## 3. Protocol

- **What the model may see.** A question asked at time `t` sees the stream from its start
  to `ceil(t)` seconds, or to the end of the video if that is earlier. This is how the
  benchmark cuts its own clips. It shows up to one second past the question; the `exact`
  setting removes that second and is not comparable with published numbers.
- **One stream per video.** Questions about a video are asked in time order on one
  simulated stream. Questions are independent: an answer may not depend on earlier
  questions or answers.
- **Forward tasks.** They are asked at the moments the benchmark lists, with its yes/no and
  counting prompts. This is the benchmark's offline protocol. It does not test whether an
  assistant decides by itself when to speak.
- **Prompts.** The benchmark's templates, byte for byte.
- **Generation.** Greedy decoding, at most 16 new tokens *(choice; the benchmark's own
  scripts allow 128)*. One throwaway generation before timing starts.
- **Frames.** Sampled at evenly spaced times, both ends included. Each time maps to the
  last frame at or before it, never a later one.

## 4. Models *(choice)*

- Main model: `HuggingFaceTB/SmolVLM2-2.2B-Instruct`. Apache-2.0 licence, trained on video,
  about 4.5 GB of weights in half precision. Whether 32 and 64 frames fit in 16 GB is
  measured by the first runs; a setting that does not fit is reported as not fitting.
- `SmolVLM2-256M-Video-Instruct` and `SmolVLM2-500M-Video-Instruct` only for checking that
  the pipeline runs.

The exact model revision, the library versions and the GPU are written into every results
file.

## 5. Runs for stage 1 *(choice)*

All on `dev`, then the same on `test`:

| Run | Assistant | Frames per question |
|---|---|---|
| Control | `blind` | 0 |
| Baseline | `reread` | 8, 16, 32, 64 |
| Baseline | `recent`, last 8 s and last 32 s | 16 |
| Baseline | `ring` at 1 frame a second | 16 |

A constant answer ("A", "Yes") can be run as a second control with `--model constant:A`.

## 5b. The memory assistant and its runs (stage 2) *(choice)*

How it works, fixed before any measurement:

- It is fed the stream at 1 frame a second.
- The newest frames sit in a buffer. A frame that leaves the buffer is offered to a
  memory of at most 256 frames.
- Rule `distinct`: when the memory is over its size, the two neighbouring frames whose
  vectors are most alike are found, and of those two the one that is also more like its
  other neighbour is forgotten. The first frame of the stream is never forgotten.
- Rule `question`: the remembered frames whose vectors are closest to the vector of the
  question are used. The text searched with is the bare question (for the yes/no tasks,
  the step or question the prompt asks about), without answer options or instructions.
- Vectors come from `google/siglip2-base-patch16-224` (Apache-2.0), image tower for
  frames and text tower for questions, with the text lower-cased as in its training.
- A question uses at most 16 frames, the newest ones first in the budget, in time order,
  each with its timestamp, exactly as the baselines pass frames to the model.
- A frame wider or taller than 768 pixels is shrunk to 768 on its longer side before it is
  kept, so that 256 remembered frames fit in memory whatever the source resolution. The
  baselines keep frames at source size. Passed as video frames, which is how every run
  in this plan passes them, the models used here work on at most 512 pixels a side, so
  this is expected to change little; it is still a difference and is stated with the
  results. Vectors are computed from the frame as kept.

All at 16 frames per question, on `dev`, then the chosen ones once on `test`:

| Run | Newest frames | From memory | Memory keeps | Question gets |
|---|---:|---:|---|---|
| The method | 8 | 8 | `distinct` | `question` |
| Comparison | 8 | 8 | `even` | `even` |
| What each rule adds | 8 | 8 | `distinct` | `even` |
| What each rule adds | 8 | 8 | `even` | `question` |
| Split of the budget | 4 and 12 | 12 and 4 | `distinct` | `question` |
| A smaller memory | 8 | 8, from 64 | `distinct` | `question` |

The split of the budget (4 + 12, 8 + 8 or 12 + 4) is chosen on `dev` by overall accuracy;
ties go to 8 + 8. Nothing else is tuned.

Baselines for these runs: `reread`, `recent` (last 8 s) and `ring`, all at 16 frames, from
section 5.

## 5c. Encoding each frame once (stage 3) *(choice)*

The chosen stage 2 configuration is run again with `--encode-once`: each frame goes
through the language model's vision encoder when it arrives, and the result is stored in
place of the picture. Nothing else changes, so the language model receives the same
inputs up to rounding (frames are encoded one at a time instead of together).

Reported for the pair of runs:

- how many answers have exactly the same text, and accuracy of both;
- answer delay of both (median, 95th percentile, mean);
- compute per arriving frame and per second of stream;
- megabytes held for frames and vectors.

The command refuses to start an `--encode-once` run when, on three test frames, the
scores of the first answer token differ from the picture route by more than 0.5 or pick
another token.

How many streams one GPU can watch is estimated as one divided by the compute per second
of stream. It is an estimate from one stream at a time, not a measurement of several
streams at once, and is labelled so.

## 6. What is reported

Accuracy:

- **Official rule** (the benchmark's): a multiple-choice answer is right when the gold
  letter appears anywhere in the response; a count is right when all digits in the
  response, joined, equal the count; yes/no is right when the gold word appears in the
  response. This is the number comparable with other work.
- **Strict rule**: right only when the response names one answer unambiguously. Shown next
  to the official number, because the official rule also rewards some wrong answers.
- **Most-common-answer baseline**: what always giving the most frequent gold answer would
  score on the same questions.
- Aggregation as in the benchmark: accuracy per task, the plain average of the tasks in a
  group, then the plain average of the three groups.

Cost, per question:

- **Answer delay**: wall-clock time from the question to the complete answer, minus the
  time spent reading frames from the video file. Median, 95th percentile and mean.
- Frames used, visual tokens, prompt tokens.
- Peak GPU memory during the answer.
- For assistants that watch the stream: compute spent per second of stream. Below one
  second, the assistant keeps up with a live stream. Also compute per arriving frame.
- For the memory assistant: frames in memory and megabytes held (frames plus vectors) at
  each question; the report shows the largest value of the run. Embedding the question is
  part of the answer delay. Peak GPU memory counts everything on the GPU, both models and
  stored frames included, and for this assistant it also covers the watching between
  questions, not only the answers.

A question whose answer fails (for example by running out of memory) counts as wrong and
is counted in the report. Running the same command again asks failed questions once
more; whatever still fails stays wrong.

## 7. Statistics

- Per task: 95% Wilson interval. It treats questions as independent.
- Per group and overall: 95% bootstrap interval that resamples whole videos (2,000
  resamples, fixed seed), because questions about one video are not independent. A
  resample that contains no question of some task is left out, so every resample
  averages the same tasks. Not shown for fewer than 10 videos, or when fewer than a
  tenth of the resamples are left.
- Two runs on the same questions: exact McNemar test on the questions where they disagree,
  overall and per group. It treats questions as independent, so small p-values are read
  with care. The number of answers with exactly the same text is shown as well.
- No correction for multiple comparisons is planned; every comparison made is reported.

## 8. Rules

1. Settings are chosen on `dev` only.
2. Every run is kept and reported, including the ones that look bad.
3. Any number quoted elsewhere names the split, the model, the frames per question and the
   GPU it came from.
4. A result on `mini` is never quoted as a result.

## 9. Known limits

- Timing comes from a simulated stream read from a file, not from a camera.
- The frames-per-question budget is not the only cost; an assistant that looks at fewer
  frames but calls a second model is compared on answer delay and memory too.
- The benchmark's questions come from several datasets with different styles; group
  averages weight tasks equally, not questions.
- The memory assistant is a system built from known parts (a frame buffer, similarity
  merging, retrieval by an image-text model), not a new method. Published methods such as
  ReKV and HERMES keep the language model's own cache for each frame; this project keeps
  vision features and re-reads them, which is simpler and costs more at question time.
- Searching by the question's wording cannot help questions whose wording does not name
  what to look for ("what is happening now?"). The even comparison shows how often that
  matters.
- Encode-once was checked on a CPU in full precision, where answers were identical. On a
  GPU in half precision small differences are possible; the count of identical answers
  measures them.

## Deviations

Decided on 22 December 2026, after the `dev` results were known and before any `test` run:

1. **The plan was confirmed late.** It was still marked as a draft when `dev` was run.
2. **Fewer runs on `test`.** Section 5 repeats every stage 1 run on `test`. To fit the free
   GPU time, only the six runs that the claims of section 1 need are made, at 16 frames per
   question: `blind`; `reread`; `recent`, last 8 s; `memory` 12 + 4; `memory` 12 + 4 with the
   `even` rules; `memory` 12 + 4 with `--encode-once`.
3. **The even comparison uses 12 + 4 on `test`.** On `dev` it was only run with 8 + 8. Using
   the split chosen on `dev` for both means the two runs differ only in the rules.
4. **The model on `test` is InternVL3.5-4B.** Section 4 names SmolVLM2-2.2B as the main model.
   After both models were measured on `dev`, the six runs on `test` are made with
   `OpenGVLab/InternVL3_5-4B-HF`, revision `6bd4487402`, in half precision: it scores higher and
   follows the benchmark's answer format, so its answers say more about the frames it was
   shown. This choice uses `dev` scores only. All settings, the 12 + 4 split included, stay as
   they are. SmolVLM2 has no `test` result, and its `dev` numbers are not presented as one.
   The claims of section 1 are judged on these six runs. On `dev`, with this model, the speed
   and flat memory claims held, memory was within chance of `reread` on the past, and the
   other two claims failed.
