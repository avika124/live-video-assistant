A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 8 frames
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 38.5 | 32.8 | 92 | 52 | 0.0011 |
| Backward tracing | 100 | 44.0 | 44.0 | 7 | 7 | 1.0000 |
| Real-time perception | 196 | 55.6 | 61.2 | 14 | 25 | 0.1081 |
| Forward responding | 403 | 28.8 | 16.1 | 71 | 20 | 0.0000 |

Answers with exactly the same text: 356 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

