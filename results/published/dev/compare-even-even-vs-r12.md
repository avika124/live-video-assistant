A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps even, picks by even)
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 34.8 | 33.2 | 40 | 29 | 0.2284 |
| Backward tracing | 100 | 48.0 | 45.0 | 7 | 4 | 0.5488 |
| Real-time perception | 196 | 63.8 | 62.2 | 10 | 7 | 0.6291 |
| Forward responding | 403 | 17.4 | 16.1 | 23 | 18 | 0.5327 |

Answers with exactly the same text: 529 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

