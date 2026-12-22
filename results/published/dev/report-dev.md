| Run | Split | Questions | Backward | Real-time | Forward | Overall | Strict overall | Delay p50 (s) | Delay p95 (s) | Frames | GPU peak (MB) | Watching (s per stream s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / blind, 0 frames | dev | 699 | 39.1 | 32.8 | 35.7 | 35.9 | 35.9 | 0.08 | 0.09 | 0.0 | 4389 | n/a |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question), frames encoded once | dev | 699 | 44.5 | 63.0 | 11.8 | 39.8 | 42.3 | 0.43 | 0.53 | 15.3 | 5571 | 0.099 |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question) | dev | 699 | 44.5 | 63.0 | 11.8 | 39.8 | 42.2 | 1.59 | 1.77 | 15.3 | 5583 | 0.029 |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 4 newest + memory of 256 (keeps distinct, picks by question) | dev | 699 | 42.6 | 61.8 | 11.4 | 38.6 | 40.6 | 1.59 | 1.76 | 15.3 | 5583 | 0.029 |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by even) | dev | 699 | 45.2 | 64.7 | 12.5 | 40.8 | 43.0 | 1.49 | 1.58 | 15.3 | 5583 | 0.029 |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question) | dev | 699 | 43.1 | 62.2 | 11.9 | 39.1 | 41.2 | 1.50 | 1.68 | 15.3 | 5583 | 0.029 |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps even, picks by even) | dev | 699 | 47.3 | 64.7 | 12.5 | 41.5 | 43.5 | 1.51 | 1.67 | 15.3 | 5583 | 0.029 |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps even, picks by question) | dev | 699 | 42.4 | 61.9 | 11.9 | 38.7 | 41.1 | 1.46 | 1.59 | 15.3 | 5583 | 0.029 |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 64 (keeps distinct, picks by question) | dev | 699 | 44.2 | 61.3 | 11.7 | 39.1 | 40.9 | 1.62 | 1.79 | 15.3 | 5583 | 0.029 |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / recent, 16 frames, last 32 s | dev | 699 | 49.4 | 63.3 | 11.9 | 41.5 | 44.3 | 1.76 | 2.05 | 16.0 | 4836 | n/a |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / recent, 16 frames, last 8 s | dev | 699 | 47.2 | 65.2 | 11.5 | 41.3 | 44.3 | 1.62 | 1.99 | 15.9 | 4836 | n/a |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 16 frames | dev | 699 | 42.6 | 57.6 | 12.2 | 37.5 | 39.8 | 1.68 | 1.99 | 16.0 | 4836 | n/a |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 32 frames | dev | 699 | 44.0 | 60.7 | 8.8 | 37.9 | 42.5 | 3.53 | 4.18 | 31.9 | 5281 | n/a |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 64 frames | dev | 699 | 41.6 | 60.6 | 9.6 | 37.3 | 43.3 | 6.45 | 7.59 | 63.7 | 6166 | n/a |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 8 frames | dev | 699 | 43.6 | 56.5 | 23.8 | 41.3 | 41.6 | 0.90 | 1.12 | 8.0 | 4617 | n/a |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct / ring, 16 frames, 1 fps | dev | 699 | 47.3 | 62.8 | 13.4 | 41.2 | 44.1 | 1.59 | 1.95 | 15.3 | 4836 | 0.000 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / blind, 0 frames

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 26.1 | 15.6 to 40.3 | 26.1 | 43.5 |
| ASI Action Sequence Identification | 22 | 31.8 | 16.4 to 52.7 | 31.8 | 36.4 |
| HLD Hallucination Detection | 32 | 59.4 | 42.3 to 74.5 | 59.4 | 46.9 |
| **Backward tracing (task average)** | 100 | **39.1** | 29.4 to 48.8 | **39.1** | 42.2 |
| OCR Optical Character Recognition | 28 | 46.4 | 29.5 to 64.2 | 46.4 | 42.9 |
| ACR Action Recognition | 24 | 25.0 | 12.0 to 44.9 | 25.0 | 41.7 |
| ATR Attribute Recognition | 38 | 26.3 | 15.0 to 42.0 | 26.3 | 34.2 |
| STU Spatial Understanding | 39 | 46.2 | 31.6 to 61.4 | 46.2 | 28.2 |
| FPD Future Prediction | 14 | 28.6 | 11.7 to 54.6 | 28.6 | 28.6 |
| OJR Object Recognition | 53 | 24.5 | 14.9 to 37.6 | 24.5 | 32.1 |
| **Real-time perception (task average)** | 196 | **32.8** | 26.3 to 40.5 | **32.8** | 34.6 |
| REC Repetition Event Count | 200 | 21.0 | 15.9 to 27.2 | 21.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 32.9 | 26.1 to 40.6 | 32.9 | 67.1 |
| CRR Clues Reveal Responding | 45 | 53.3 | 39.1 to 67.1 | 53.3 | 60.0 |
| **Forward responding (task average)** | 403 | **35.7** | 33.3 to 39.8 | **35.7** | 50.0 |
| **Overall (average of the three categories)** | 699 | **35.9** | 32.0 to 40.6 | **35.9** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 0.08 |
| Answer delay, 95th percentile (s) | 0.09 |
| Answer delay, mean (s) | 0.07 |
| Frames used, mean | 0.0 |
| Visual tokens, mean | 0 |
| Prompt tokens, mean | 109 |
| Peak GPU memory (MB) | 4389 |
| Video file reading, mean (s, not in the delay) | 0.00 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question), frames encoded once

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 45.7 | 32.2 to 59.8 | 45.7 | 43.5 |
| ASI Action Sequence Identification | 22 | 40.9 | 23.3 to 61.3 | 40.9 | 36.4 |
| HLD Hallucination Detection | 32 | 46.9 | 30.9 to 63.6 | 43.8 | 46.9 |
| **Backward tracing (task average)** | 100 | **44.5** | 35.4 to 53.5 | **43.4** | 42.2 |
| OCR Optical Character Recognition | 28 | 89.3 | 72.8 to 96.3 | 89.3 | 42.9 |
| ACR Action Recognition | 24 | 50.0 | 31.4 to 68.6 | 50.0 | 41.7 |
| ATR Attribute Recognition | 38 | 57.9 | 42.2 to 72.1 | 57.9 | 34.2 |
| STU Spatial Understanding | 39 | 56.4 | 41.0 to 70.7 | 56.4 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 60.4 | 46.9 to 72.4 | 60.4 | 32.1 |
| **Real-time perception (task average)** | 196 | **63.0** | 53.0 to 72.6 | **63.0** | 34.6 |
| REC Repetition Event Count | 200 | 22.0 | 16.8 to 28.2 | 22.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 13.3 | 8.9 to 19.5 | 27.8 | 67.1 |
| CRR Clues Reveal Responding | 45 | 0.0 | 0.0 to 7.9 | 11.1 | 60.0 |
| **Forward responding (task average)** | 403 | **11.8** | 7.9 to 16.9 | **20.3** | 50.0 |
| **Overall (average of the three categories)** | 699 | **39.8** | 35.3 to 44.7 | **42.3** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 0.43 |
| Answer delay, 95th percentile (s) | 0.53 |
| Answer delay, mean (s) | 0.42 |
| Frames used, mean | 15.3 |
| Visual tokens, mean | 1243 |
| Prompt tokens, mean | 1581 |
| Peak GPU memory (MB) | 5571 |
| Video file reading, mean (s, not in the delay) | 0.00 |
| Compute per second of stream while watching (s) | 0.099 |
| Compute per arriving frame (s) | 0.099 |
| Frames taken from memory, mean | 3.6 |
| Frames in memory, most at any question | 256 |
| Frames and vectors held, most at any question (MB) | 85.6 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 12 newest + memory of 256 (keeps distinct, picks by question)

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 45.7 | 32.2 to 59.8 | 45.7 | 43.5 |
| ASI Action Sequence Identification | 22 | 40.9 | 23.3 to 61.3 | 40.9 | 36.4 |
| HLD Hallucination Detection | 32 | 46.9 | 30.9 to 63.6 | 43.8 | 46.9 |
| **Backward tracing (task average)** | 100 | **44.5** | 35.4 to 53.5 | **43.4** | 42.2 |
| OCR Optical Character Recognition | 28 | 89.3 | 72.8 to 96.3 | 89.3 | 42.9 |
| ACR Action Recognition | 24 | 50.0 | 31.4 to 68.6 | 50.0 | 41.7 |
| ATR Attribute Recognition | 38 | 57.9 | 42.2 to 72.1 | 57.9 | 34.2 |
| STU Spatial Understanding | 39 | 56.4 | 41.0 to 70.7 | 56.4 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 60.4 | 46.9 to 72.4 | 60.4 | 32.1 |
| **Real-time perception (task average)** | 196 | **63.0** | 53.0 to 72.6 | **63.0** | 34.6 |
| REC Repetition Event Count | 200 | 21.5 | 16.4 to 27.7 | 21.5 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 13.9 | 9.4 to 20.2 | 27.8 | 67.1 |
| CRR Clues Reveal Responding | 45 | 0.0 | 0.0 to 7.9 | 11.1 | 60.0 |
| **Forward responding (task average)** | 403 | **11.8** | 7.8 to 16.9 | **20.2** | 50.0 |
| **Overall (average of the three categories)** | 699 | **39.8** | 35.3 to 44.7 | **42.2** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 1.59 |
| Answer delay, 95th percentile (s) | 1.77 |
| Answer delay, mean (s) | 1.55 |
| Frames used, mean | 15.3 |
| Visual tokens, mean | 1243 |
| Prompt tokens, mean | 1581 |
| Peak GPU memory (MB) | 5583 |
| Video file reading, mean (s, not in the delay) | 0.00 |
| Compute per second of stream while watching (s) | 0.029 |
| Compute per arriving frame (s) | 0.029 |
| Frames taken from memory, mean | 3.6 |
| Frames in memory, most at any question | 256 |
| Frames and vectors held, most at any question (MB) | 340.0 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 4 newest + memory of 256 (keeps distinct, picks by question)

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 47.8 | 34.1 to 61.9 | 47.8 | 43.5 |
| ASI Action Sequence Identification | 22 | 36.4 | 19.7 to 57.0 | 36.4 | 36.4 |
| HLD Hallucination Detection | 32 | 43.8 | 28.2 to 60.7 | 40.6 | 46.9 |
| **Backward tracing (task average)** | 100 | **42.6** | 32.7 to 53.0 | **41.6** | 42.2 |
| OCR Optical Character Recognition | 28 | 78.6 | 60.5 to 89.8 | 78.6 | 42.9 |
| ACR Action Recognition | 24 | 54.2 | 35.1 to 72.1 | 54.2 | 41.7 |
| ATR Attribute Recognition | 38 | 52.6 | 37.3 to 67.5 | 52.6 | 34.2 |
| STU Spatial Understanding | 39 | 59.0 | 43.4 to 72.9 | 59.0 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 62.3 | 48.8 to 74.1 | 62.3 | 32.1 |
| **Real-time perception (task average)** | 196 | **61.8** | 51.5 to 71.7 | **61.8** | 34.6 |
| REC Repetition Event Count | 200 | 21.0 | 15.9 to 27.2 | 21.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 13.3 | 8.9 to 19.5 | 27.8 | 67.1 |
| CRR Clues Reveal Responding | 45 | 0.0 | 0.0 to 7.9 | 6.7 | 60.0 |
| **Forward responding (task average)** | 403 | **11.4** | 7.4 to 16.1 | **18.5** | 50.0 |
| **Overall (average of the three categories)** | 699 | **38.6** | 34.0 to 43.9 | **40.6** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 1.59 |
| Answer delay, 95th percentile (s) | 1.76 |
| Answer delay, mean (s) | 1.55 |
| Frames used, mean | 15.3 |
| Visual tokens, mean | 1243 |
| Prompt tokens, mean | 1581 |
| Peak GPU memory (MB) | 5583 |
| Video file reading, mean (s, not in the delay) | 0.00 |
| Compute per second of stream while watching (s) | 0.029 |
| Compute per arriving frame (s) | 0.029 |
| Frames taken from memory, mean | 11.4 |
| Frames in memory, most at any question | 256 |
| Frames and vectors held, most at any question (MB) | 329.8 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by even)

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 47.8 | 34.1 to 61.9 | 47.8 | 43.5 |
| ASI Action Sequence Identification | 22 | 40.9 | 23.3 to 61.3 | 40.9 | 36.4 |
| HLD Hallucination Detection | 32 | 46.9 | 30.9 to 63.6 | 43.8 | 46.9 |
| **Backward tracing (task average)** | 100 | **45.2** | 35.7 to 55.1 | **44.2** | 42.2 |
| OCR Optical Character Recognition | 28 | 96.4 | 82.3 to 99.4 | 96.4 | 42.9 |
| ACR Action Recognition | 24 | 50.0 | 31.4 to 68.6 | 50.0 | 41.7 |
| ATR Attribute Recognition | 38 | 63.2 | 47.3 to 76.6 | 63.2 | 34.2 |
| STU Spatial Understanding | 39 | 53.8 | 38.6 to 68.4 | 53.8 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 60.4 | 46.9 to 72.4 | 60.4 | 32.1 |
| **Real-time perception (task average)** | 196 | **64.7** | 54.5 to 74.6 | **64.7** | 34.6 |
| REC Repetition Event Count | 200 | 26.0 | 20.4 to 32.5 | 26.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 11.4 | 7.3 to 17.3 | 23.4 | 67.1 |
| CRR Clues Reveal Responding | 45 | 0.0 | 0.0 to 7.9 | 11.1 | 60.0 |
| **Forward responding (task average)** | 403 | **12.5** | 8.2 to 17.8 | **20.2** | 50.0 |
| **Overall (average of the three categories)** | 699 | **40.8** | 36.0 to 45.9 | **43.0** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 1.49 |
| Answer delay, 95th percentile (s) | 1.58 |
| Answer delay, mean (s) | 1.43 |
| Frames used, mean | 15.3 |
| Visual tokens, mean | 1243 |
| Prompt tokens, mean | 1581 |
| Peak GPU memory (MB) | 5583 |
| Video file reading, mean (s, not in the delay) | 0.00 |
| Compute per second of stream while watching (s) | 0.029 |
| Compute per arriving frame (s) | 0.029 |
| Frames taken from memory, mean | 7.4 |
| Frames in memory, most at any question | 256 |
| Frames and vectors held, most at any question (MB) | 334.9 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps distinct, picks by question)

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 47.8 | 34.1 to 61.9 | 47.8 | 43.5 |
| ASI Action Sequence Identification | 22 | 40.9 | 23.3 to 61.3 | 40.9 | 36.4 |
| HLD Hallucination Detection | 32 | 40.6 | 25.5 to 57.7 | 37.5 | 46.9 |
| **Backward tracing (task average)** | 100 | **43.1** | 33.8 to 52.8 | **42.1** | 42.2 |
| OCR Optical Character Recognition | 28 | 89.3 | 72.8 to 96.3 | 89.3 | 42.9 |
| ACR Action Recognition | 24 | 50.0 | 31.4 to 68.6 | 50.0 | 41.7 |
| ATR Attribute Recognition | 38 | 52.6 | 37.3 to 67.5 | 52.6 | 34.2 |
| STU Spatial Understanding | 39 | 56.4 | 41.0 to 70.7 | 56.4 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 60.4 | 46.9 to 72.4 | 60.4 | 32.1 |
| **Real-time perception (task average)** | 196 | **62.2** | 51.7 to 72.4 | **62.2** | 34.6 |
| REC Repetition Event Count | 200 | 20.0 | 15.0 to 26.1 | 20.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 15.8 | 11.0 to 22.3 | 29.1 | 67.1 |
| CRR Clues Reveal Responding | 45 | 0.0 | 0.0 to 7.9 | 8.9 | 60.0 |
| **Forward responding (task average)** | 403 | **11.9** | 7.9 to 16.7 | **19.3** | 50.0 |
| **Overall (average of the three categories)** | 699 | **39.1** | 34.5 to 44.2 | **41.2** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 1.50 |
| Answer delay, 95th percentile (s) | 1.68 |
| Answer delay, mean (s) | 1.46 |
| Frames used, mean | 15.3 |
| Visual tokens, mean | 1243 |
| Prompt tokens, mean | 1581 |
| Peak GPU memory (MB) | 5583 |
| Video file reading, mean (s, not in the delay) | 0.00 |
| Compute per second of stream while watching (s) | 0.029 |
| Compute per arriving frame (s) | 0.029 |
| Frames taken from memory, mean | 7.4 |
| Frames in memory, most at any question | 256 |
| Frames and vectors held, most at any question (MB) | 334.9 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps even, picks by even)

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 47.8 | 34.1 to 61.9 | 47.8 | 43.5 |
| ASI Action Sequence Identification | 22 | 40.9 | 23.3 to 61.3 | 40.9 | 36.4 |
| HLD Hallucination Detection | 32 | 53.1 | 36.4 to 69.1 | 50.0 | 46.9 |
| **Backward tracing (task average)** | 100 | **47.3** | 37.6 to 57.6 | **46.2** | 42.2 |
| OCR Optical Character Recognition | 28 | 96.4 | 82.3 to 99.4 | 96.4 | 42.9 |
| ACR Action Recognition | 24 | 50.0 | 31.4 to 68.6 | 50.0 | 41.7 |
| ATR Attribute Recognition | 38 | 60.5 | 44.7 to 74.4 | 60.5 | 34.2 |
| STU Spatial Understanding | 39 | 56.4 | 41.0 to 70.7 | 56.4 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 60.4 | 46.9 to 72.4 | 60.4 | 32.1 |
| **Real-time perception (task average)** | 196 | **64.7** | 54.2 to 74.4 | **64.7** | 34.6 |
| REC Repetition Event Count | 200 | 26.0 | 20.4 to 32.5 | 26.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 11.4 | 7.3 to 17.3 | 23.4 | 67.1 |
| CRR Clues Reveal Responding | 45 | 0.0 | 0.0 to 7.9 | 8.9 | 60.0 |
| **Forward responding (task average)** | 403 | **12.5** | 8.2 to 17.8 | **19.4** | 50.0 |
| **Overall (average of the three categories)** | 699 | **41.5** | 36.6 to 46.7 | **43.5** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 1.51 |
| Answer delay, 95th percentile (s) | 1.67 |
| Answer delay, mean (s) | 1.46 |
| Frames used, mean | 15.3 |
| Visual tokens, mean | 1243 |
| Prompt tokens, mean | 1581 |
| Peak GPU memory (MB) | 5583 |
| Video file reading, mean (s, not in the delay) | 0.00 |
| Compute per second of stream while watching (s) | 0.029 |
| Compute per arriving frame (s) | 0.029 |
| Frames taken from memory, mean | 7.4 |
| Frames in memory, most at any question | 256 |
| Frames and vectors held, most at any question (MB) | 326.0 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 256 (keeps even, picks by question)

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 45.7 | 32.2 to 59.8 | 45.7 | 43.5 |
| ASI Action Sequence Identification | 22 | 40.9 | 23.3 to 61.3 | 40.9 | 36.4 |
| HLD Hallucination Detection | 32 | 40.6 | 25.5 to 57.7 | 37.5 | 46.9 |
| **Backward tracing (task average)** | 100 | **42.4** | 33.2 to 52.4 | **41.4** | 42.2 |
| OCR Optical Character Recognition | 28 | 85.7 | 68.5 to 94.3 | 85.7 | 42.9 |
| ACR Action Recognition | 24 | 50.0 | 31.4 to 68.6 | 50.0 | 41.7 |
| ATR Attribute Recognition | 38 | 52.6 | 37.3 to 67.5 | 52.6 | 34.2 |
| STU Spatial Understanding | 39 | 56.4 | 41.0 to 70.7 | 56.4 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 62.3 | 48.8 to 74.1 | 62.3 | 32.1 |
| **Real-time perception (task average)** | 196 | **61.9** | 51.6 to 71.9 | **61.9** | 34.6 |
| REC Repetition Event Count | 200 | 20.0 | 15.0 to 26.1 | 20.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 15.8 | 11.0 to 22.3 | 29.1 | 67.1 |
| CRR Clues Reveal Responding | 45 | 0.0 | 0.0 to 7.9 | 11.1 | 60.0 |
| **Forward responding (task average)** | 403 | **11.9** | 7.9 to 16.7 | **20.1** | 50.0 |
| **Overall (average of the three categories)** | 699 | **38.7** | 34.1 to 43.8 | **41.1** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 1.46 |
| Answer delay, 95th percentile (s) | 1.59 |
| Answer delay, mean (s) | 1.42 |
| Frames used, mean | 15.3 |
| Visual tokens, mean | 1243 |
| Prompt tokens, mean | 1581 |
| Peak GPU memory (MB) | 5583 |
| Video file reading, mean (s, not in the delay) | 0.00 |
| Compute per second of stream while watching (s) | 0.029 |
| Compute per arriving frame (s) | 0.029 |
| Frames taken from memory, mean | 7.4 |
| Frames in memory, most at any question | 256 |
| Frames and vectors held, most at any question (MB) | 326.0 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / memory, 16 frames, 1 fps, 8 newest + memory of 64 (keeps distinct, picks by question)

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 47.8 | 34.1 to 61.9 | 47.8 | 43.5 |
| ASI Action Sequence Identification | 22 | 40.9 | 23.3 to 61.3 | 40.9 | 36.4 |
| HLD Hallucination Detection | 32 | 43.8 | 28.2 to 60.7 | 40.6 | 46.9 |
| **Backward tracing (task average)** | 100 | **44.2** | 34.5 to 54.1 | **43.1** | 42.2 |
| OCR Optical Character Recognition | 28 | 82.1 | 64.4 to 92.1 | 82.1 | 42.9 |
| ACR Action Recognition | 24 | 50.0 | 31.4 to 68.6 | 50.0 | 41.7 |
| ATR Attribute Recognition | 38 | 50.0 | 34.8 to 65.2 | 50.0 | 34.2 |
| STU Spatial Understanding | 39 | 59.0 | 43.4 to 72.9 | 59.0 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 62.3 | 48.8 to 74.1 | 62.3 | 32.1 |
| **Real-time perception (task average)** | 196 | **61.3** | 51.0 to 71.4 | **61.3** | 34.6 |
| REC Repetition Event Count | 200 | 20.0 | 15.0 to 26.1 | 20.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 15.2 | 10.4 to 21.6 | 27.8 | 67.1 |
| CRR Clues Reveal Responding | 45 | 0.0 | 0.0 to 7.9 | 6.7 | 60.0 |
| **Forward responding (task average)** | 403 | **11.7** | 7.7 to 16.4 | **18.2** | 50.0 |
| **Overall (average of the three categories)** | 699 | **39.1** | 34.4 to 44.2 | **40.9** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 1.62 |
| Answer delay, 95th percentile (s) | 1.79 |
| Answer delay, mean (s) | 1.59 |
| Frames used, mean | 15.3 |
| Visual tokens, mean | 1243 |
| Prompt tokens, mean | 1581 |
| Peak GPU memory (MB) | 5583 |
| Video file reading, mean (s, not in the delay) | 0.00 |
| Compute per second of stream while watching (s) | 0.029 |
| Compute per arriving frame (s) | 0.029 |
| Frames taken from memory, mean | 7.4 |
| Frames in memory, most at any question | 64 |
| Frames and vectors held, most at any question (MB) | 91.3 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / recent, 16 frames, last 32 s

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 47.8 | 34.1 to 61.9 | 47.8 | 43.5 |
| ASI Action Sequence Identification | 22 | 40.9 | 23.3 to 61.3 | 40.9 | 36.4 |
| HLD Hallucination Detection | 32 | 59.4 | 42.3 to 74.5 | 56.2 | 46.9 |
| **Backward tracing (task average)** | 100 | **49.4** | 39.1 to 60.5 | **48.3** | 42.2 |
| OCR Optical Character Recognition | 28 | 96.4 | 82.3 to 99.4 | 96.4 | 42.9 |
| ACR Action Recognition | 24 | 54.2 | 35.1 to 72.1 | 54.2 | 41.7 |
| ATR Attribute Recognition | 38 | 55.3 | 39.7 to 69.9 | 55.3 | 34.2 |
| STU Spatial Understanding | 39 | 51.3 | 36.2 to 66.1 | 51.3 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 58.5 | 45.1 to 70.7 | 58.5 | 32.1 |
| **Real-time perception (task average)** | 196 | **63.3** | 53.9 to 72.5 | **63.3** | 34.6 |
| REC Repetition Event Count | 200 | 25.0 | 19.5 to 31.4 | 25.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 10.8 | 6.8 to 16.6 | 23.4 | 67.1 |
| CRR Clues Reveal Responding | 45 | 0.0 | 0.0 to 7.9 | 15.6 | 60.0 |
| **Forward responding (task average)** | 403 | **11.9** | 8.0 to 17.3 | **21.3** | 50.0 |
| **Overall (average of the three categories)** | 699 | **41.5** | 36.8 to 46.8 | **44.3** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 1.76 |
| Answer delay, 95th percentile (s) | 2.05 |
| Answer delay, mean (s) | 1.75 |
| Frames used, mean | 16.0 |
| Visual tokens, mean | 1295 |
| Prompt tokens, mean | 1641 |
| Peak GPU memory (MB) | 4836 |
| Video file reading, mean (s, not in the delay) | 1.63 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / recent, 16 frames, last 8 s

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 52.2 | 38.1 to 65.9 | 52.2 | 43.5 |
| ASI Action Sequence Identification | 22 | 36.4 | 19.7 to 57.0 | 36.4 | 36.4 |
| HLD Hallucination Detection | 32 | 53.1 | 36.4 to 69.1 | 50.0 | 46.9 |
| **Backward tracing (task average)** | 100 | **47.2** | 36.7 to 57.5 | **46.2** | 42.2 |
| OCR Optical Character Recognition | 28 | 92.9 | 77.4 to 98.0 | 92.9 | 42.9 |
| ACR Action Recognition | 24 | 54.2 | 35.1 to 72.1 | 54.2 | 41.7 |
| ATR Attribute Recognition | 38 | 57.9 | 42.2 to 72.1 | 57.9 | 34.2 |
| STU Spatial Understanding | 39 | 53.8 | 38.6 to 68.4 | 53.8 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 67.9 | 54.5 to 78.9 | 67.9 | 32.1 |
| **Real-time perception (task average)** | 196 | **65.2** | 55.1 to 74.6 | **65.2** | 34.6 |
| REC Repetition Event Count | 200 | 27.0 | 21.3 to 33.5 | 27.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 7.6 | 4.4 to 12.8 | 26.6 | 67.1 |
| CRR Clues Reveal Responding | 45 | 0.0 | 0.0 to 7.9 | 11.1 | 60.0 |
| **Forward responding (task average)** | 403 | **11.5** | 8.1 to 16.5 | **21.6** | 50.0 |
| **Overall (average of the three categories)** | 699 | **41.3** | 36.5 to 46.7 | **44.3** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 1.62 |
| Answer delay, 95th percentile (s) | 1.99 |
| Answer delay, mean (s) | 1.65 |
| Frames used, mean | 15.9 |
| Visual tokens, mean | 1285 |
| Prompt tokens, mean | 1629 |
| Peak GPU memory (MB) | 4836 |
| Video file reading, mean (s, not in the delay) | 0.43 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 16 frames

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 37.0 | 24.5 to 51.4 | 37.0 | 43.5 |
| ASI Action Sequence Identification | 22 | 40.9 | 23.3 to 61.3 | 40.9 | 36.4 |
| HLD Hallucination Detection | 32 | 50.0 | 33.6 to 66.4 | 46.9 | 46.9 |
| **Backward tracing (task average)** | 100 | **42.6** | 32.9 to 54.0 | **41.6** | 42.2 |
| OCR Optical Character Recognition | 28 | 71.4 | 52.9 to 84.7 | 71.4 | 42.9 |
| ACR Action Recognition | 24 | 54.2 | 35.1 to 72.1 | 54.2 | 41.7 |
| ATR Attribute Recognition | 38 | 47.4 | 32.5 to 62.7 | 47.4 | 34.2 |
| STU Spatial Understanding | 39 | 53.8 | 38.6 to 68.4 | 53.8 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 54.7 | 41.5 to 67.3 | 54.7 | 32.1 |
| **Real-time perception (task average)** | 196 | **57.6** | 47.6 to 68.2 | **57.6** | 34.6 |
| REC Repetition Event Count | 200 | 27.0 | 21.3 to 33.5 | 27.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 9.5 | 5.8 to 15.1 | 17.7 | 67.1 |
| CRR Clues Reveal Responding | 45 | 0.0 | 0.0 to 7.9 | 15.6 | 60.0 |
| **Forward responding (task average)** | 403 | **12.2** | 7.8 to 18.0 | **20.1** | 50.0 |
| **Overall (average of the three categories)** | 699 | **37.5** | 32.7 to 42.9 | **39.8** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 1.68 |
| Answer delay, 95th percentile (s) | 1.99 |
| Answer delay, mean (s) | 1.69 |
| Frames used, mean | 16.0 |
| Visual tokens, mean | 1295 |
| Prompt tokens, mean | 1641 |
| Peak GPU memory (MB) | 4836 |
| Video file reading, mean (s, not in the delay) | 1.50 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 32 frames

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 45.7 | 32.2 to 59.8 | 45.7 | 43.5 |
| ASI Action Sequence Identification | 22 | 36.4 | 19.7 to 57.0 | 36.4 | 36.4 |
| HLD Hallucination Detection | 32 | 50.0 | 33.6 to 66.4 | 46.9 | 46.9 |
| **Backward tracing (task average)** | 100 | **44.0** | 33.4 to 56.2 | **43.0** | 42.2 |
| OCR Optical Character Recognition | 28 | 75.0 | 56.6 to 87.3 | 75.0 | 42.9 |
| ACR Action Recognition | 24 | 54.2 | 35.1 to 72.1 | 54.2 | 41.7 |
| ATR Attribute Recognition | 38 | 55.3 | 39.7 to 69.9 | 55.3 | 34.2 |
| STU Spatial Understanding | 39 | 59.0 | 43.4 to 72.9 | 59.0 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 56.6 | 43.3 to 69.0 | 54.7 | 32.1 |
| **Real-time perception (task average)** | 196 | **60.7** | 50.8 to 70.7 | **60.4** | 34.6 |
| REC Repetition Event Count | 200 | 26.5 | 20.9 to 33.0 | 26.5 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 0.0 | 0.0 to 2.4 | 27.8 | 67.1 |
| CRR Clues Reveal Responding | 45 | 0.0 | 0.0 to 7.9 | 17.8 | 60.0 |
| **Forward responding (task average)** | 403 | **8.8** | 5.1 to 14.7 | **24.0** | 50.0 |
| **Overall (average of the three categories)** | 699 | **37.9** | 33.1 to 43.8 | **42.5** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 3.53 |
| Answer delay, 95th percentile (s) | 4.18 |
| Answer delay, mean (s) | 3.52 |
| Frames used, mean | 31.9 |
| Visual tokens, mean | 2586 |
| Prompt tokens, mean | 3142 |
| Peak GPU memory (MB) | 5281 |
| Video file reading, mean (s, not in the delay) | 2.70 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 64 frames

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 47.8 | 34.1 to 61.9 | 47.8 | 43.5 |
| ASI Action Sequence Identification | 22 | 36.4 | 19.7 to 57.0 | 36.4 | 36.4 |
| HLD Hallucination Detection | 32 | 40.6 | 25.5 to 57.7 | 37.5 | 46.9 |
| **Backward tracing (task average)** | 100 | **41.6** | 32.2 to 52.6 | **40.6** | 42.2 |
| OCR Optical Character Recognition | 28 | 78.6 | 60.5 to 89.8 | 78.6 | 42.9 |
| ACR Action Recognition | 24 | 54.2 | 35.1 to 72.1 | 54.2 | 41.7 |
| ATR Attribute Recognition | 38 | 55.3 | 39.7 to 69.9 | 55.3 | 34.2 |
| STU Spatial Understanding | 39 | 56.4 | 41.0 to 70.7 | 56.4 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 54.7 | 41.5 to 67.3 | 54.7 | 32.1 |
| **Real-time perception (task average)** | 196 | **60.6** | 51.5 to 70.5 | **60.6** | 34.6 |
| REC Repetition Event Count | 200 | 24.5 | 19.1 to 30.9 | 24.5 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 0.0 | 0.0 to 2.4 | 22.2 | 67.1 |
| CRR Clues Reveal Responding | 45 | 4.4 | 1.2 to 14.8 | 40.0 | 60.0 |
| **Forward responding (task average)** | 403 | **9.6** | 6.1 to 15.0 | **28.9** | 50.0 |
| **Overall (average of the three categories)** | 699 | **37.3** | 32.8 to 42.6 | **43.3** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 6.45 |
| Answer delay, 95th percentile (s) | 7.59 |
| Answer delay, mean (s) | 6.37 |
| Frames used, mean | 63.7 |
| Visual tokens, mean | 5164 |
| Prompt tokens, mean | 6133 |
| Peak GPU memory (MB) | 6166 |
| Video file reading, mean (s, not in the delay) | 5.25 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / reread, 8 frames

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 41.3 | 28.3 to 55.7 | 41.3 | 43.5 |
| ASI Action Sequence Identification | 22 | 36.4 | 19.7 to 57.0 | 36.4 | 36.4 |
| HLD Hallucination Detection | 32 | 53.1 | 36.4 to 69.1 | 50.0 | 46.9 |
| **Backward tracing (task average)** | 100 | **43.6** | 33.8 to 53.9 | **42.6** | 42.2 |
| OCR Optical Character Recognition | 28 | 64.3 | 45.8 to 79.3 | 64.3 | 42.9 |
| ACR Action Recognition | 24 | 58.3 | 38.8 to 75.5 | 58.3 | 41.7 |
| ATR Attribute Recognition | 38 | 50.0 | 34.8 to 65.2 | 50.0 | 34.2 |
| STU Spatial Understanding | 39 | 56.4 | 41.0 to 70.7 | 56.4 | 28.2 |
| FPD Future Prediction | 14 | 57.1 | 32.6 to 78.6 | 57.1 | 28.6 |
| OJR Object Recognition | 53 | 52.8 | 39.7 to 65.6 | 52.8 | 32.1 |
| **Real-time perception (task average)** | 196 | **56.5** | 48.3 to 65.5 | **56.5** | 34.6 |
| REC Repetition Event Count | 200 | 26.0 | 20.4 to 32.5 | 26.0 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 38.6 | 31.4 to 46.4 | 39.9 | 67.1 |
| CRR Clues Reveal Responding | 45 | 6.7 | 2.3 to 17.9 | 11.1 | 60.0 |
| **Forward responding (task average)** | 403 | **23.8** | 18.7 to 29.1 | **25.7** | 50.0 |
| **Overall (average of the three categories)** | 699 | **41.3** | 36.9 to 46.3 | **41.6** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 0.90 |
| Answer delay, 95th percentile (s) | 1.12 |
| Answer delay, mean (s) | 0.93 |
| Frames used, mean | 8.0 |
| Visual tokens, mean | 648 |
| Prompt tokens, mean | 890 |
| Peak GPU memory (MB) | 4617 |
| Video file reading, mean (s, not in the delay) | 0.77 |

## HuggingFaceTB/SmolVLM2-2.2B-Instruct / ring, 16 frames, 1 fps

split **dev**, 699 questions on 126 videos.

| Task | Questions | Accuracy % | 95% interval | Strict % | Most-common-answer % |
|---|---:|---:|---:|---:|---:|
| EPM Episodic Memory | 46 | 47.8 | 34.1 to 61.9 | 47.8 | 43.5 |
| ASI Action Sequence Identification | 22 | 40.9 | 23.3 to 61.3 | 40.9 | 36.4 |
| HLD Hallucination Detection | 32 | 53.1 | 36.4 to 69.1 | 50.0 | 46.9 |
| **Backward tracing (task average)** | 100 | **47.3** | 37.4 to 57.3 | **46.2** | 42.2 |
| OCR Optical Character Recognition | 28 | 96.4 | 82.3 to 99.4 | 96.4 | 42.9 |
| ACR Action Recognition | 24 | 50.0 | 31.4 to 68.6 | 50.0 | 41.7 |
| ATR Attribute Recognition | 38 | 57.9 | 42.2 to 72.1 | 57.9 | 34.2 |
| STU Spatial Understanding | 39 | 46.2 | 31.6 to 61.4 | 46.2 | 28.2 |
| FPD Future Prediction | 14 | 64.3 | 38.8 to 83.7 | 64.3 | 28.6 |
| OJR Object Recognition | 53 | 62.3 | 48.8 to 74.1 | 62.3 | 32.1 |
| **Real-time perception (task average)** | 196 | **62.8** | 52.6 to 72.1 | **62.8** | 34.6 |
| REC Repetition Event Count | 200 | 27.5 | 21.8 to 34.1 | 27.5 | 23.0 |
| SSR Sequential Steps Recognition | 158 | 12.7 | 8.3 to 18.7 | 29.1 | 67.1 |
| CRR Clues Reveal Responding | 45 | 0.0 | 0.0 to 7.9 | 13.3 | 60.0 |
| **Forward responding (task average)** | 403 | **13.4** | 9.9 to 18.2 | **23.3** | 50.0 |
| **Overall (average of the three categories)** | 699 | **41.2** | 36.4 to 46.2 | **44.1** | 42.3 |

| Cost per question | |
|---|---:|
| Answer delay, median (s) | 1.59 |
| Answer delay, 95th percentile (s) | 1.95 |
| Answer delay, mean (s) | 1.57 |
| Frames used, mean | 15.3 |
| Visual tokens, mean | 1243 |
| Prompt tokens, mean | 1581 |
| Peak GPU memory (MB) | 4836 |
| Video file reading, mean (s, not in the delay) | 0.00 |
| Compute per second of stream while watching (s) | 0.000 |
| Compute per arriving frame (s) | 0.000 |
