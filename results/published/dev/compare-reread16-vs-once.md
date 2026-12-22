A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 16 frames
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question), frames encoded once

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 31.6 | 33.2 | 46 | 57 | 0.3245 |
| Backward tracing | 100 | 42.0 | 45.0 | 5 | 8 | 0.5811 |
| Real-time perception | 196 | 56.1 | 62.2 | 9 | 21 | 0.0428 |
| Forward responding | 403 | 17.1 | 16.1 | 32 | 28 | 0.6989 |

Answers with exactly the same text: 446 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

