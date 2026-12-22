A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / recent, 16 frames, last 8 s
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 34.6 | 32.8 | 56 | 43 | 0.2276 |
| Backward tracing | 100 | 49.0 | 44.0 | 11 | 6 | 0.3323 |
| Real-time perception | 196 | 64.8 | 61.2 | 12 | 5 | 0.1435 |
| Forward responding | 403 | 16.4 | 16.1 | 33 | 32 | 1.0000 |

Answers with exactly the same text: 436 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

