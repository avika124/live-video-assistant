# Plan: the same comparison with a stronger model

**Approved by its author on 22 December 2026, before any run with this model.** It adds an
experiment to `analysis-plan.md`; it does not change that plan or the SmolVLM2 results.

## Why

With SmolVLM2-2.2B, content-based memory showed no accuracy benefit on `dev`. An analysis of
the wrong answers, made after seeing those results, points at the model: on 107 of 203
yes/no questions the 12 + 4 memory run answered something else, and on 42 of the 56 questions
about the past it got wrong (strict rule), no run with video was right.

**Question:** does the memory help when the model follows instructions better, and does
encode-once still make answers faster?

## Model

`OpenGVLab/InternVL3_5-4B-HF`, revision `6bd4487402` (the full hash is recorded by each run).

- Apache-2.0. 4.73 billion parameters, so about 9.5 GB of weights in half precision.
- Its library code (Transformers 5.24.1) encodes every video frame separately, into 256
  tokens. That is what `--encode-once` needs. This was read in the code, not run.
- `Qwen/Qwen3.5-4B` was considered. It encodes frames in pairs, which `--encode-once` does
  not support without new code.

Known difference: this model's processor labels frames "Frame1", "Frame2" and drops their
timestamps, which SmolVLM2 receives.

## Runs

All on `dev`, one T4, 16 frames per question, prompts and scoring unchanged:

| # | Stage | Run | Purpose |
|---|---|---|---|
| 1 | 1 | `blind` | Control |
| 2 | 1 | `memory`, 12 + 4, `distinct` / `question` | The method, with the split already chosen |
| 3 | 1 | `recent`, last 8 s | Is memory needed at all? |
| 4 | 2 | `memory`, 12 + 4, `even` / `even` | Is looking at content worth it? Same split as run 2 |
| 5 | 2 | `reread` | Baseline for the past and for speed |
| 6 | 2 | Run 2 with `--encode-once` | Speed |

**Stage 2 runs only if run 2 meets both conditions:**

- it scores above always giving the most common answer (42.3%, official rule); and
- it answers yes or no on at least 90% of the 203 yes/no questions.

If either fails, the experiment stops there and stage 1 is reported as the result.

## Predictions

| # | Prediction | Checked with |
|---|---|---|
| P1 | The model follows the format: under 10% of the 203 yes/no questions get another reply | Run 2 |
| P2 | Run 2 scores above always giving the most common answer (42.3%, official rule) | Run 2 |
| P3 | Content-based memory scores higher than even memory on the past | Runs 2 and 4 |
| P4 | Memory scores no lower than `recent` on the present | Runs 2 and 3 |
| P5 | Memory scores higher than `reread` on the past | Runs 2 and 5 |
| P6 | Encode-once lowers the median answer delay at the same accuracy, by less than the 3.7 times seen with SmolVLM2, because the language model is larger and reads more visual tokens | Runs 2 and 6 |

Each is reported as holding or failing on the task averages, with the exact McNemar p-value
next to P3 to P6. P3, P5 and P6 need stage 2. A difference with p of 0.05 or more is called
"within chance". `dev` has only 100 questions about the past, so P3 and P5 can show a large
effect, not a small one.

## Order, and when to stop

1. **Fit check** on `mini`: does the model load, answer and pass the encode-once check?
   These scores are never quoted.
2. **Speed check** on 20 questions, to estimate the total time before the long runs.
3. Stage 1, then the decision above, then stage 2.

- NaN scores in `float16`: switch every run to `bfloat16` and say so.
- Out of memory at 16 frames: report that it does not fit. Do not lower the frames.
- Encode-once check fails: report the difference it printed and skip run 6. The tolerance
  stays at 0.5.
- A code bug: fix it with a test, and list it here.

## Rules

- No prompt, scoring, split or setting is changed after seeing a score.
- Every run made is reported, whatever it shows, next to the SmolVLM2 results.
- `test` is not touched.

## Deviations

1. **A bug fixed before any `dev` run (22 December 2026).** In the first fit check every
   run with this model failed. Its published video settings resize frames to 384 x 384 with one
   colour normalisation, while its vision encoder is built for 448 x 448. The code now uses
   the model's own image settings for video in that case: 448 x 448 and the matching
   normalisation, as in the authors' video example. The size follows from the model, not from
   any score. SmolVLM2 is not affected. Test: `tests/test_hf_settings.py`.
