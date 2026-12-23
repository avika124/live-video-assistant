A: OpenGVLab/InternVL3_5-4B-HF / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps even, picks by even)
B: OpenGVLab/InternVL3_5-4B-HF / recent, 16 frames, last 8 s

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 51.9 | 52.5 | 54 | 58 | 0.7770 |
| Backward tracing | 100 | 44.0 | 48.0 | 8 | 12 | 0.5034 |
| Real-time perception | 196 | 67.3 | 73.0 | 4 | 15 | 0.0192 |
| Forward responding | 403 | 46.4 | 43.7 | 42 | 31 | 0.2416 |

Answers with exactly the same text: 497 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

