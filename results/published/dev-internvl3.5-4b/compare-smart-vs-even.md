A: OpenGVLab/InternVL3_5-4B-HF / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question)
B: OpenGVLab/InternVL3_5-4B-HF / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps even, picks by even)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 52.4 | 51.9 | 41 | 38 | 0.8221 |
| Backward tracing | 100 | 43.0 | 44.0 | 7 | 8 | 1.0000 |
| Real-time perception | 196 | 66.8 | 67.3 | 8 | 9 | 1.0000 |
| Forward responding | 403 | 47.6 | 46.4 | 26 | 21 | 0.5601 |

Answers with exactly the same text: 543 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

