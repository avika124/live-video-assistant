A: OpenGVLab/InternVL3_5-4B-HF / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question)
B: OpenGVLab/InternVL3_5-4B-HF / recent, 16 frames, last 8 s

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 52.4 | 52.5 | 55 | 56 | 1.0000 |
| Backward tracing | 100 | 43.0 | 48.0 | 10 | 15 | 0.4244 |
| Real-time perception | 196 | 66.8 | 73.0 | 6 | 18 | 0.0227 |
| Forward responding | 403 | 47.6 | 43.7 | 39 | 23 | 0.0559 |

Answers with exactly the same text: 497 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

