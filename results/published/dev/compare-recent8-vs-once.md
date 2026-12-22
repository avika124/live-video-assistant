A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / recent, 16 frames, last 8 s
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question), frames encoded once

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 34.6 | 33.2 | 50 | 40 | 0.3428 |
| Backward tracing | 100 | 49.0 | 45.0 | 10 | 6 | 0.4545 |
| Real-time perception | 196 | 64.8 | 62.2 | 10 | 5 | 0.3018 |
| Forward responding | 403 | 16.4 | 16.1 | 30 | 29 | 1.0000 |

Answers with exactly the same text: 465 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

