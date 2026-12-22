# `dev` results, SmolVLM2-2.2B-Instruct

One `.jsonl` file per run: a header with every setting, the model revision and the library
versions, then one line for each of the 699 questions with the answer, the frames used, the
answer delay and the GPU memory. Runs were made on 21 and 22 December 2026 on a Kaggle
Tesla T4.

- `report-dev.md`: the output of `lva report` for all 16 runs.
- `compare-*.md`: every paired comparison made with `lva compare`. In the file names,
  `method` is `memory` with 8 + 8 frames, `r12` and `r4` are 12 + 4 and 4 + 12, `m64` is the
  memory of 64 frames, and `once` is 12 + 4 with `--encode-once`.

Rebuild the report, without a GPU or any download:

```bash
pip install -e .
lva report results/published/dev/*.jsonl
```

The headers name code commit `b1bdcc0`. The commit was rewritten before this repository was
made public, to change its author details and message; `2b08f3b` holds the same files.

The correct answers and video names in these files come from
[OVO-Bench](https://github.com/JoeLeelyf/OVO-Bench); its terms apply to them.
