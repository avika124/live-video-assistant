A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / recent, 16 frames, last 32 s
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 34.0 | 32.8 | 49 | 40 | 0.3966 |
| Backward tracing | 100 | 50.0 | 44.0 | 11 | 5 | 0.2101 |
| Real-time perception | 196 | 61.7 | 61.2 | 12 | 11 | 1.0000 |
| Forward responding | 403 | 16.6 | 16.1 | 26 | 24 | 0.8877 |

Answers with exactly the same text: 493 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

