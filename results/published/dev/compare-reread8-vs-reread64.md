A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 8 frames
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 64 frames

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 38.5 | 30.0 | 102 | 43 | 0.0000 |
| Backward tracing | 100 | 44.0 | 43.0 | 9 | 8 | 1.0000 |
| Real-time perception | 196 | 55.6 | 59.2 | 12 | 19 | 0.2810 |
| Forward responding | 403 | 28.8 | 12.7 | 81 | 16 | 0.0000 |

Answers with exactly the same text: 203 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

