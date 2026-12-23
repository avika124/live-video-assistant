A: OpenGVLab/InternVL3_5-4B-HF / recent, 16 frames, last 8 s
B: OpenGVLab/InternVL3_5-4B-HF / reread, 16 frames

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 52.5 | 51.1 | 82 | 72 | 0.4684 |
| Backward tracing | 100 | 48.0 | 41.0 | 18 | 11 | 0.2649 |
| Real-time perception | 196 | 73.0 | 64.3 | 24 | 7 | 0.0033 |
| Forward responding | 403 | 43.7 | 47.1 | 40 | 54 | 0.1797 |

Answers with exactly the same text: 418 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

