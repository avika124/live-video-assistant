A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 16 frames
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 31.6 | 32.8 | 47 | 55 | 0.4884 |
| Backward tracing | 100 | 42.0 | 44.0 | 6 | 8 | 0.7905 |
| Real-time perception | 196 | 56.1 | 61.2 | 8 | 18 | 0.0755 |
| Forward responding | 403 | 17.1 | 16.1 | 33 | 29 | 0.7035 |

Answers with exactly the same text: 452 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

