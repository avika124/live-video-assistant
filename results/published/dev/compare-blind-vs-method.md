A: HuggingFaceTB/SmolVLM2-2.2B-Instruct / blind, 0 frames
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 31.5 | 32.8 | 123 | 132 | 0.6165 |
| Backward tracing | 100 | 38.0 | 44.0 | 14 | 20 | 0.3915 |
| Real-time perception | 196 | 32.7 | 61.2 | 16 | 72 | 0.0000 |
| Forward responding | 403 | 29.3 | 16.1 | 93 | 40 | 0.0000 |

Answers with exactly the same text: 147 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

