# Confusion matrices vs human labels

Positive = meaning kept. n = 10.

| predictor | TP | FP | FN | TN | acc | prec | rec |
|---|---|---|---|---|---|---|---|
| judge agent | 3 | 0 | 3 | 4 | 0.70 | 1.00 | 0.50 |
| cosine >= 0.85 | 4 | 1 | 2 | 3 | 0.70 | 0.80 | 0.67 |

Agrees more with the humans: tie (equal accuracy).
