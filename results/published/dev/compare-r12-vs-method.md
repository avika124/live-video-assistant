A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question)
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 33.2 | 32.8 | 16 | 13 | 0.7111 |
| Backward tracing | 100 | 45.0 | 44.0 | 2 | 1 | 1.0000 |
| Real-time perception | 196 | 62.2 | 61.2 | 8 | 6 | 0.7905 |
| Forward responding | 403 | 16.1 | 16.1 | 6 | 6 | 1.0000 |

Answers with exactly the same text: 596 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

