A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 64 frames
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 30.0 | 32.8 | 41 | 60 | 0.0728 |
| Backward tracing | 100 | 43.0 | 44.0 | 6 | 7 | 1.0000 |
| Real-time perception | 196 | 59.2 | 61.2 | 12 | 16 | 0.5716 |
| Forward responding | 403 | 12.7 | 16.1 | 23 | 37 | 0.0925 |

Answers with exactly the same text: 299 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

