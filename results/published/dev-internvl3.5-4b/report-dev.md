| Run | Split | Questions | Backward | Real-time | Forward | Overall | Strict overall | Delay p50 (s) | Delay p95 (s) | Frames | GPU peak (MB) | Watching (s per stream s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| OpenGVLab/InternVL3_5-4B-HF / blind, 0 frames | dev | 699 | 48.4 | 32.3 | 28.3 | 36.3 | 36.3 | 0.12 | 0.17 | 0.0 | 9156 | n/a |
| OpenGVLab/InternVL3_5-4B-HF / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question) | dev | 699 | 44.1 | 66.8 | 50.4 | 53.8 | 53.8 | 3.16 | 3.33 | 15.3 | 10870 | 0.030 |
| OpenGVLab/InternVL3_5-4B-HF / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question), frames encoded once | dev | 699 | 44.1 | 66.8 | 50.4 | 53.8 | 53.8 | 2.38 | 2.54 | 15.3 | 11203 | 0.078 |
| OpenGVLab/InternVL3_5-4B-HF / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps even, picks by even) | dev | 699 | 45.5 | 67.8 | 50.7 | 54.6 | 54.6 | 3.14 | 3.36 | 15.3 | 10870 | 0.030 |
| OpenGVLab/InternVL3_5-4B-HF / recent, 16 frames, last 8 s | dev | 699 | 49.3 | 71.9 | 45.5 | 55.6 | 55.6 | 3.28 | 3.71 | 15.9 | 10138 | n/a |
| OpenGVLab/InternVL3_5-4B-HF / reread, 16 frames | dev | 699 | 41.4 | 64.7 | 46.1 | 50.8 | 50.8 | 3.33 | 3.81 | 16.0 | 10138 | n/a |

## OpenGVLab/InternVL3_5-4B-HF / blind, 0 frames

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 28.3 | 17.3 to 42.5 | 28.3 | 43.5 |
| ASI Action Sequence Identification | 22 | 54.5 | 34.7 to 73.1 | 54.5 | 36.4 |
| HLD Hallucination Detection | 32 | 62.5 | 45.3 to 77.1 | 62.5 | 46.9 |
| **Backward tracing (task average)** | 100 | **48.4** | 38.9 to 57.8 | **48.4** | 42.2 |
| OCR Optical Character Recognition | 28 | 32.1 | 17.9 to 50.7 | 32.1 | 42.9 |
| ACR Action Recognition | 24 | 33.3 | 18.0 to 53.3 | 33.3 | 41.7 |
| ATR Attribute Recognition | 38 | 26.3 | 15.0 to 42.0 | 26.3 | 34.2 |
| STU Spatial Understanding | 39 | 30.8 | 18.6 to 46.4 | 30.8 | 28.2 |
| FPD Future Prediction | 14 | 42.9 | 21.4 to 67.4 | 42.9 | 28.6 |
| OJR Object Recognition | 53 | 28.3 | 18.0 to 41.6 | 28.3 | 32.1 |
| **Real-time perception (task average)** | 196 | **32.3** | 25.8 to 40.2 | **32.3** | 34.6 |
| REC Repetition Event Count | 200 | 9.5 | 6.2 to 14.4 | 9.5 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 35.4 | 28.4 to 43.2 | 35.4 | 67.1 |
| CRR Clues Reveal Responding | 45 | 40.0 | 27.0 to 54.5 | 40.0 | 60.0 |
| **Forward responding (task average)** | 403 | **28.3** | 26.2 to 30.5 | **28.3** | 50.0 |
| **Overall (average of the three categories)** | 699 | **36.3** | 32.6 to 40.5 | **36.3** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 0.12 |
| Answer delay, 95th percentile (s) | 0.17 |
| Answer delay, mean (s) | 0.13 |
| Frames used, mean | 0.0 |
| Visual tokens, mean | 0 |
| Prompt tokens, mean | 100 |
| Peak GPU memory (MB) | 9156 |
| Video file reading, mean (s, not in the delay) | 0.00 |

## OpenGVLab/InternVL3_5-4B-HF / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question)

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 50.0 | 36.1 to 63.9 | 50.0 | 43.5 |
| ASI Action Sequence Identification | 22 | 63.6 | 43.0 to 80.3 | 63.6 | 36.4 |
| HLD Hallucination Detection | 32 | 18.8 | 8.9 to 35.3 | 18.8 | 46.9 |
| **Backward tracing (task average)** | 100 | **44.1** | 34.3 to 53.9 | **44.1** | 42.2 |
| OCR Optical Character Recognition | 28 | 92.9 | 77.4 to 98.0 | 92.9 | 42.9 |
| ACR Action Recognition | 24 | 70.8 | 50.8 to 85.1 | 70.8 | 41.7 |
| ATR Attribute Recognition | 38 | 63.2 | 47.3 to 76.6 | 63.2 | 34.2 |
| STU Spatial Understanding | 39 | 61.5 | 45.9 to 75.1 | 61.5 | 28.2 |
| FPD Future Prediction | 14 | 50.0 | 26.8 to 73.2 | 50.0 | 28.6 |
| OJR Object Recognition | 53 | 62.3 | 48.8 to 74.1 | 62.3 | 32.1 |
| **Real-time perception (task average)** | 196 | **66.8** | 58.2 to 75.6 | **66.8** | 34.6 |
| REC Repetition Event Count | 200 | 31.5 | 25.5 to 38.2 | 31.5 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 66.5 | 58.8 to 73.3 | 66.5 | 67.1 |
| CRR Clues Reveal Responding | 45 | 53.3 | 39.1 to 67.1 | 53.3 | 60.0 |
| **Forward responding (task average)** | 403 | **50.4** | 47.1 to 54.9 | **50.4** | 50.0 |
| **Overall (average of the three categories)** | 699 | **53.8** | 49.5 to 58.7 | **53.8** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 3.16 |
| Answer delay, 95th percentile (s) | 3.33 |
| Answer delay, mean (s) | 3.06 |
| Frames used, mean | 15.3 |
| Visual tokens, mean | 3929 |
| Prompt tokens, mean | 4143 |
| Peak GPU memory (MB) | 10870 |
| Video file reading, mean (s, not in the delay) | 0.00 |
| Compute per second of stream while watching (s) | 0.030 |
| Compute per arriving frame (s) | 0.030 |
| Frames taken from memory, mean | 3.6 |
| Frames in memory, most at any question | 256 |
| Frames and vectors held, most at any question (MB) | 340.0 |

## OpenGVLab/InternVL3_5-4B-HF / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question), frames encoded once

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 50.0 | 36.1 to 63.9 | 50.0 | 43.5 |
| ASI Action Sequence Identification | 22 | 63.6 | 43.0 to 80.3 | 63.6 | 36.4 |
| HLD Hallucination Detection | 32 | 18.8 | 8.9 to 35.3 | 18.8 | 46.9 |
| **Backward tracing (task average)** | 100 | **44.1** | 34.3 to 53.9 | **44.1** | 42.2 |
| OCR Optical Character Recognition | 28 | 92.9 | 77.4 to 98.0 | 92.9 | 42.9 |
| ACR Action Recognition | 24 | 70.8 | 50.8 to 85.1 | 70.8 | 41.7 |
| ATR Attribute Recognition | 38 | 63.2 | 47.3 to 76.6 | 63.2 | 34.2 |
| STU Spatial Understanding | 39 | 61.5 | 45.9 to 75.1 | 61.5 | 28.2 |
| FPD Future Prediction | 14 | 50.0 | 26.8 to 73.2 | 50.0 | 28.6 |
| OJR Object Recognition | 53 | 62.3 | 48.8 to 74.1 | 62.3 | 32.1 |
| **Real-time perception (task average)** | 196 | **66.8** | 58.2 to 75.6 | **66.8** | 34.6 |
| REC Repetition Event Count | 200 | 31.5 | 25.5 to 38.2 | 31.5 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 66.5 | 58.8 to 73.3 | 66.5 | 67.1 |
| CRR Clues Reveal Responding | 45 | 53.3 | 39.1 to 67.1 | 53.3 | 60.0 |
| **Forward responding (task average)** | 403 | **50.4** | 47.1 to 54.9 | **50.4** | 50.0 |
| **Overall (average of the three categories)** | 699 | **53.8** | 49.5 to 58.7 | **53.8** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 2.38 |
| Answer delay, 95th percentile (s) | 2.54 |
| Answer delay, mean (s) | 2.30 |
| Frames used, mean | 15.3 |
| Visual tokens, mean | 3929 |
| Prompt tokens, mean | 4143 |
| Peak GPU memory (MB) | 11203 |
| Video file reading, mean (s, not in the delay) | 0.00 |
| Compute per second of stream while watching (s) | 0.078 |
| Compute per arriving frame (s) | 0.078 |
| Frames taken from memory, mean | 3.6 |
| Frames in memory, most at any question | 256 |
| Frames and vectors held, most at any question (MB) | 335.8 |

## OpenGVLab/InternVL3_5-4B-HF / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps even, picks by even)

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 47.8 | 34.1 to 61.9 | 47.8 | 43.5 |
| ASI Action Sequence Identification | 22 | 63.6 | 43.0 to 80.3 | 63.6 | 36.4 |
| HLD Hallucination Detection | 32 | 25.0 | 13.3 to 42.1 | 25.0 | 46.9 |
| **Backward tracing (task average)** | 100 | **45.5** | 36.6 to 55.2 | **45.5** | 42.2 |
| OCR Optical Character Recognition | 28 | 100.0 | 87.9 to 100.0 | 100.0 | 42.9 |
| ACR Action Recognition | 24 | 70.8 | 50.8 to 85.1 | 70.8 | 41.7 |
| ATR Attribute Recognition | 38 | 65.8 | 49.9 to 78.8 | 65.8 | 34.2 |
| STU Spatial Understanding | 39 | 61.5 | 45.9 to 75.1 | 61.5 | 28.2 |
| FPD Future Prediction | 14 | 50.0 | 26.8 to 73.2 | 50.0 | 28.6 |
| OJR Object Recognition | 53 | 58.5 | 45.1 to 70.7 | 58.5 | 32.1 |
| **Real-time perception (task average)** | 196 | **67.8** | 59.5 to 76.0 | **67.8** | 34.6 |
| REC Repetition Event Count | 200 | 29.0 | 23.2 to 35.6 | 29.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 65.2 | 57.5 to 72.2 | 65.2 | 67.1 |
| CRR Clues Reveal Responding | 45 | 57.8 | 43.3 to 71.0 | 57.8 | 60.0 |
| **Forward responding (task average)** | 403 | **50.7** | 47.0 to 55.4 | **50.7** | 50.0 |
| **Overall (average of the three categories)** | 699 | **54.6** | 50.4 to 59.4 | **54.6** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 3.14 |
| Answer delay, 95th percentile (s) | 3.36 |
| Answer delay, mean (s) | 3.05 |
| Frames used, mean | 15.3 |
| Visual tokens, mean | 3929 |
| Prompt tokens, mean | 4143 |
| Peak GPU memory (MB) | 10870 |
| Video file reading, mean (s, not in the delay) | 0.00 |
| Compute per second of stream while watching (s) | 0.030 |
| Compute per arriving frame (s) | 0.030 |
| Frames taken from memory, mean | 3.6 |
| Frames in memory, most at any question | 256 |
| Frames and vectors held, most at any question (MB) | 340.0 |

## OpenGVLab/InternVL3_5-4B-HF / recent, 16 frames, last 8 s

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 50.0 | 36.1 to 63.9 | 50.0 | 43.5 |
| ASI Action Sequence Identification | 22 | 63.6 | 43.0 to 80.3 | 63.6 | 36.4 |
| HLD Hallucination Detection | 32 | 34.4 | 20.4 to 51.7 | 34.4 | 46.9 |
| **Backward tracing (task average)** | 100 | **49.3** | 39.6 to 59.5 | **49.3** | 42.2 |
| OCR Optical Character Recognition | 28 | 100.0 | 87.9 to 100.0 | 100.0 | 42.9 |
| ACR Action Recognition | 24 | 75.0 | 55.1 to 88.0 | 75.0 | 41.7 |
| ATR Attribute Recognition | 38 | 68.4 | 52.5 to 80.9 | 68.4 | 34.2 |
| STU Spatial Understanding | 39 | 64.1 | 48.4 to 77.3 | 64.1 | 28.2 |
| FPD Future Prediction | 14 | 50.0 | 26.8 to 73.2 | 50.0 | 28.6 |
| OJR Object Recognition | 53 | 73.6 | 60.4 to 83.6 | 73.6 | 32.1 |
| **Real-time perception (task average)** | 196 | **71.9** | 64.0 to 80.4 | **71.9** | 34.6 |
| REC Repetition Event Count | 200 | 25.0 | 19.5 to 31.4 | 25.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 67.1 | 59.4 to 73.9 | 67.1 | 67.1 |
| CRR Clues Reveal Responding | 45 | 44.4 | 30.9 to 58.8 | 44.4 | 60.0 |
| **Forward responding (task average)** | 403 | **45.5** | 42.3 to 49.3 | **45.5** | 50.0 |
| **Overall (average of the three categories)** | 699 | **55.6** | 51.1 to 60.2 | **55.6** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 3.28 |
| Answer delay, 95th percentile (s) | 3.71 |
| Answer delay, mean (s) | 3.28 |
| Frames used, mean | 15.9 |
| Visual tokens, mean | 4060 |
| Prompt tokens, mean | 4278 |
| Peak GPU memory (MB) | 10138 |
| Video file reading, mean (s, not in the delay) | 0.45 |

## OpenGVLab/InternVL3_5-4B-HF / reread, 16 frames

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 47.8 | 34.1 to 61.9 | 47.8 | 43.5 |
| ASI Action Sequence Identification | 22 | 54.5 | 34.7 to 73.1 | 54.5 | 36.4 |
| HLD Hallucination Detection | 32 | 21.9 | 11.0 to 38.8 | 21.9 | 46.9 |
| **Backward tracing (task average)** | 100 | **41.4** | 32.2 to 50.7 | **41.4** | 42.2 |
| OCR Optical Character Recognition | 28 | 85.7 | 68.5 to 94.3 | 85.7 | 42.9 |
| ACR Action Recognition | 24 | 58.3 | 38.8 to 75.5 | 58.3 | 41.7 |
| ATR Attribute Recognition | 38 | 71.1 | 55.2 to 83.0 | 71.1 | 34.2 |
| STU Spatial Understanding | 39 | 61.5 | 45.9 to 75.1 | 61.5 | 28.2 |
| FPD Future Prediction | 14 | 57.1 | 32.6 to 78.6 | 57.1 | 28.6 |
| OJR Object Recognition | 53 | 54.7 | 41.5 to 67.3 | 54.7 | 32.1 |
| **Real-time perception (task average)** | 196 | **64.7** | 57.8 to 72.8 | **64.7** | 34.6 |
| REC Repetition Event Count | 200 | 39.5 | 33.0 to 46.4 | 39.5 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 58.9 | 51.1 to 66.2 | 58.9 | 67.1 |
| CRR Clues Reveal Responding | 45 | 40.0 | 27.0 to 54.5 | 40.0 | 60.0 |
| **Forward responding (task average)** | 403 | **46.1** | 42.3 to 51.0 | **46.1** | 50.0 |
| **Overall (average of the three categories)** | 699 | **50.8** | 46.8 to 55.2 | **50.8** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 3.33 |
| Answer delay, 95th percentile (s) | 3.81 |
| Answer delay, mean (s) | 3.35 |
| Frames used, mean | 16.0 |
| Visual tokens, mean | 4093 |
| Prompt tokens, mean | 4312 |
| Peak GPU memory (MB) | 10138 |
| Video file reading, mean (s, not in the delay) | 1.57 |
