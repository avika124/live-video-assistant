A: OpenGVLab/InternVL3_5-4B-HF / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question)
B: OpenGVLab/InternVL3_5-4B-HF / blind, 0 frames

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 52.4 | 28.3 | 246 | 78 | 0.0000 |
| Backward tracing | 100 | 43.0 | 45.0 | 26 | 28 | 0.8919 |
| Real-time perception | 196 | 66.8 | 30.6 | 85 | 14 | 0.0000 |
| Forward responding | 403 | 47.6 | 23.1 | 135 | 36 | 0.0000 |

Answers with exactly the same text: 201 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

