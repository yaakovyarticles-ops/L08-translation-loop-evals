# Language check of the translation loops

Rule (letters only; digits, punctuation, markup ignored):

- `he` is **hebrew** if Hebrew letters >= 90% and there are zero Arabic letters; **not_hebrew** if Hebrew < 50%; **mixed** otherwise.
- `fr` and `final` are flagged as wrong script if Latin letters < 90%.
- `final` is flagged as possible commentary if it matches a refusal/preamble phrase or its length is outside 0.5x-1.6x of the original (heuristic, check by eye).

## Version A (18 loops)

- he: hebrew 16, mixed 1, not_hebrew 1
- he containing any Arabic letter: 2
- mixed ids: t1-char-0.4
- not_hebrew ids: t1-none-0.0
- fr in wrong script: none
- final in wrong script: none
- final possible commentary: t4-word-0.4

## Version B (19 loops)

- he: hebrew 17, mixed 1, not_hebrew 1
- he containing any Arabic letter: 0
- mixed ids: t2-word-0.2
- not_hebrew ids: t3-word-0.2
- fr in wrong script: none
- final in wrong script: t1-none-0.0
- final possible commentary: t2-char-0.2, t2-none-0.0, t3-word-0.2
