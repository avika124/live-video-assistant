A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps even, picks by even)
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 34.8 | 32.8 | 40 | 26 | 0.1089 |
| Backward tracing | 100 | 48.0 | 44.0 | 7 | 3 | 0.3438 |
| Real-time perception | 196 | 63.8 | 61.2 | 8 | 3 | 0.2266 |
| Forward responding | 403 | 17.4 | 16.1 | 25 | 20 | 0.5515 |

Answers with exactly the same text: 542 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

