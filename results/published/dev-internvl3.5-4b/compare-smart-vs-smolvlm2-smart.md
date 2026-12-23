A: OpenGVLab/InternVL3_5-4B-HF / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question)
B: HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question)

699 shared questions. Accuracy here pools questions, so it can differ from the task-averaged numbers in the reports.

| Questions | n | A % | B % | Only A right | Only B right | p (exact McNemar) |
|---|---:|---:|---:|---:|---:|---:|
| All | 699 | 52.4 | 33.2 | 202 | 68 | 0.0000 |
| Backward tracing | 100 | 43.0 | 45.0 | 19 | 21 | 0.8746 |
| Real-time perception | 196 | 66.8 | 62.2 | 31 | 22 | 0.2717 |
| Forward responding | 403 | 47.6 | 16.1 | 152 | 25 | 0.0000 |

Answers with exactly the same text: 189 of 699 (questions that failed in either run left out).

The test treats questions as independent. Questions about the same video are not, so read small p-values with care.

