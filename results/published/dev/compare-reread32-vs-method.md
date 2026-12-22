A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 32 frames
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 30.8 | 32.8 | 42 | 56 | 0.1888 |
| Backward tracing | 100 | 45.0 | 44.0 | 7 | 6 | 1.0000 |
| Real-time perception | 196 | 59.7 | 61.2 | 12 | 15 | 0.7011 |
| Forward responding | 403 | 13.2 | 16.1 | 23 | 35 | 0.1480 |

Answers with exactly the same text: 382 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

