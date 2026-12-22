A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 8 frames
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question), frames encoded once

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 38.5 | 33.2 | 91 | 54 | 0.0027 |
| Backward tracing | 100 | 44.0 | 45.0 | 6 | 7 | 1.0000 |
| Real-time perception | 196 | 55.6 | 62.2 | 12 | 25 | 0.0470 |
| Forward responding | 403 | 28.8 | 16.1 | 73 | 22 | 0.0000 |

Answers with exactly the same text: 334 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

