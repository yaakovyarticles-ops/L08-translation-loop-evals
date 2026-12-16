# A/B test

H0: version B is not better than version A (one-sided; H1: B > A).

pairs: 18 (matched by text, noise, level); paired permutation test, 10000 sign flips, seed 0, p = (hits + 1) / (flips + 1)

unpaired (failed in one version, excluded): t2-char-0.4
- judge_score: mean A 2.389, mean B 2.000, diff -0.389, p = 0.9777, effect size (mean diff / sd diff) = -0.42
- cosine_sim: mean A 0.731, mean B 0.693, diff -0.038, p = 0.8203, effect size (mean diff / sd diff) = -0.22

Conclusion: on the judge score improvement not shown (p = 0.978 >= 0.05; this does not mean B is worse, only that the data do not show it is better); on cosine_sim improvement not shown (p = 0.820 >= 0.05; this does not mean B is worse, only that the data do not show it is better).
