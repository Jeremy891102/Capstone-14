# HD-EPIC: how video gain changes with k across four models

Status (2026-12-02): complete. Models: Gemini 4 Argon, Qwen3.5-122B-A10B (GPTQ-Int4), Qwen3-VL-32B, Qwen3-VL-8B.

## Conclusions

1. **All four models lose video gain from k=8 to k=32**: Argon −10.7, 122B −4.2, 32B −2.7, 8B −2.6 pp. The CIs exclude 0 for the first three and include 0 for 8B. Over this range, no-video accuracy stays flat or rises, so the loss is on the video side. Losing video's contribution at large k is not specific to Argon.
2. **Larger models get more from video**: at k=1, the video gain is 33.5 / 18.0 / 11.3 / 6.0 pp.
3. **The large models hold their video gain up to k=8, while the smaller ones lose it from k=1**: 32B drops −3.2 pp from k=1 to k=8, CI excludes 0.
4. **For 8B, video gain is indistinguishable from 0 at k≥16.**

![Video gain](figs/hd_epic_video_gain_en.png)

![Accuracy with and without video, by model](figs/hd_epic_accuracy_by_model_en.png)

## Numbers

73 videos × 32 questions = 2,336 questions, 5-way multiple choice (chance 20%), with the same questions at every k. 95% CIs come from bootstrapping over videos.

Video gain (pp):

| Model | k=1 | k=4 | k=8 | k=16 | k=32 |
| --- | --- | --- | --- | --- | --- |
| Argon | 33.5 [30.2, 36.7] | 34.0 | 34.2 [30.7, 37.6] | 29.9 | 23.5 [20.5, 26.4] |
| Qwen3.5-122B | 18.0 [15.2, 20.7] | 18.8 | 18.3 [15.8, 21.0] | 16.6 | 14.2 [11.8, 16.8] |
| Qwen3-VL-32B | 11.3 [9.1, 13.6] | 9.8 | 8.1 [5.5, 10.7] | 6.1 | 5.5 [3.3, 7.7] |
| Qwen3-VL-8B | 6.0 [3.4, 8.6] | 4.6 | 4.2 [1.7, 6.9] | 2.1 | 1.5 [−1.0, 3.9] |

Change between k values (pp):

| Model | k=1→8 video | no video | gain change | k=8→32 video | no video | gain change |
| --- | --- | --- | --- | --- | --- | --- |
| Argon | +6.4 | +5.7 | +0.7 [−2.2, +3.6] | −5.2 | +5.5 | **−10.7 [−13.7, −7.7]** |
| Qwen3.5-122B | +1.8 | +1.4 | +0.3 [−2.4, +3.2] | −3.3 | +0.9 | **−4.2 [−6.8, −1.5]** |
| Qwen3-VL-32B | −0.3 | +2.9 | −3.2 [−6.1, −0.4] | −3.0 | −0.3 | **−2.7 [−5.2, −0.1]** |
| Qwen3-VL-8B | +0.1 | +1.9 | −1.8 [−4.5, +0.9] | −3.4 | −0.8 | −2.6 [−5.6, +0.3] |

Accuracy (%, with video / no video):

| Model | k=1 | k=4 | k=8 | k=16 | k=32 |
| --- | --- | --- | --- | --- | --- |
| Argon | 60.0 / 26.5 | 65.0 / 31.0 | 66.4 / 32.3 | 65.3 / 35.4 | 61.3 / 37.8 |
| Qwen3.5-122B | 40.1 / 22.1 | 41.9 / 23.1 | 41.8 / 23.5 | 39.9 / 23.3 | 38.5 / 24.4 |
| Qwen3-VL-32B | 32.9 / 21.6 | 33.5 / 23.7 | 32.6 / 24.4 | 30.0 / 23.9 | 29.6 / 24.1 |
| Qwen3-VL-8B | 27.0 / 21.0 | 27.6 / 22.9 | 27.1 / 22.9 | 25.3 / 23.2 | 23.7 / 22.1 |
