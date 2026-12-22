A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / ring, 16 frames, 1 fps
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question), frames encoded once

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 34.9 | 33.2 | 36 | 24 | 0.1550 |
| Backward tracing | 100 | 48.0 | 45.0 | 6 | 3 | 0.5078 |
| Real-time perception | 196 | 61.7 | 62.2 | 7 | 8 | 1.0000 |
| Forward responding | 403 | 18.6 | 16.1 | 23 | 13 | 0.1325 |

Answers with exactly the same text: 538 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

