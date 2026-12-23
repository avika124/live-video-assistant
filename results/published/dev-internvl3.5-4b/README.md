# `dev` results, InternVL3.5-4B

The six runs of [`docs/plan-stronger-model.md`](../../../docs/plan-stronger-model.md), made on
22 December 2026 in one session on a Kaggle Tesla T4 with code commit `196e450`. Each
`.jsonl` file holds a header with every setting, then one line for each of the 699 questions.

- `report-dev.md`: the output of `lva report` for the six runs.
- `compare-*.md`: paired comparisons made with `lva compare`. `smart` is `memory` with 12 + 4
  frames, `even` the same with the `even` rules, `once` the same as `smart` with
  `--encode-once`, and `smolvlm2-smart` the same settings with SmolVLM2-2.2B.

Every run used `--data data/ovo --split dev --model hf:OpenGVLab/InternVL3_5-4B-HF` and:

```
--assistant blind
--assistant memory --frames 16 --recent-frames 12
--assistant recent --window 8 --frames 16
--assistant memory --frames 16 --recent-frames 12 --memory-keep even --memory-select even
--assistant reread --frames 16
--assistant memory --frames 16 --recent-frames 12 --encode-once
```

The last three ran only because the second met the plan's two conditions: 53.8% (above 42.3%
was needed) and a yes or no on 203 of the 203 yes/no questions (90% was needed).

The correct answers and video names in these files come from
[OVO-Bench](https://github.com/JoeLeelyf/OVO-Bench); its terms apply to them.
