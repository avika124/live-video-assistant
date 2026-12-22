A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / ring, 16 frames, 1 fps
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 34.9 | 32.8 | 41 | 26 | 0.0864 |
| Backward tracing | 100 | 48.0 | 44.0 | 7 | 3 | 0.3438 |
| Real-time perception | 196 | 61.7 | 61.2 | 9 | 8 | 1.0000 |
| Forward responding | 403 | 18.6 | 16.1 | 25 | 15 | 0.1539 |

Answers with exactly the same text: 512 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

