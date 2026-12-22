A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 4 newest + memory of 256 (keeps distinct, picks by question)
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 32.5 | 32.8 | 17 | 19 | 0.8679 |
| Backward tracing | 100 | 44.0 | 44.0 | 3 | 3 | 1.0000 |
| Real-time perception | 196 | 61.2 | 61.2 | 5 | 5 | 1.0000 |
| Forward responding | 403 | 15.6 | 16.1 | 9 | 11 | 0.8238 |

Answers with exactly the same text: 610 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

