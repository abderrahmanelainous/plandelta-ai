# PlanDelta offline evaluation

45 independent synthetic comparisons · test · 1.0.0

| Stratum | Pairs | Detection TP/FP/FN | Change TP/FP/FN | Change F1 | p50/p95 ms |
|---|---:|---:|---:|---:|---:|
| vector | 36 | 1344/0/0 | 36/0/0 | 1.0 | 153.4 / 250.8 |
| ambiguous | 6 | 280/0/0 | 0/0/6 | 0.0 | 191.6 / 278.5 |
| scan | 3 | 0/0/112 | 0/0/3 | 0.0 | 154.1 / 170.2 |

Detection requires the exact visible ID, correct class and revision page. Change scoring requires the same ID and action. Abstentions count as misses. Geometry is checked separately in unit tests.

| Stratum | Unit | Measured / eligible | MAE | WAPE |
|---|---|---:|---:|---:|
| vector | m | 66 / 72 | 1.0765799026668185e-15 | 1.3907123145699918e-17 |
| vector | ea | 144 / 144 | 0.0 | 0.0 |
| ambiguous | m | 0 / 12 | None | None |
| ambiguous | ea | 0 / 24 | None | None |
| scan | m | 0 / 6 | None | None |
| scan | ea | 0 / 12 | None | None |

Raw image differences flagged 12/12 nuisance pairs. Registered geometry flagged 0/12.
Invalid B scale withheld in 6/6 cases. Evidence attached on 171/171 records and resolvable on 171/171.
QA expected text plus valid citation IDs [9, 9]. Correct abstentions [6, 6]. Counts are [pass, total].

## Cases with misses or extra predictions

- 7046 (duplicate) missed [('W8', 'resized')], extra [], missing symbols 0.
- 7047 (duplicate) missed [('W8', 'resized')], extra [], missing symbols 0.
- 7048 (duplicate) missed [('W8', 'resized')], extra [], missing symbols 0.
- 7049 (renumber) missed [('W8', 'resized')], extra [], missing symbols 0.
- 7050 (renumber) missed [('W8', 'resized')], extra [], missing symbols 0.
- 7051 (renumber) missed [('W8', 'resized')], extra [], missing symbols 0.
- 7052 (scan) missed [('W8', 'resized')], extra [], missing symbols 38.
- 7053 (scan) missed [('W8', 'resized')], extra [], missing symbols 36.
- 7054 (scan) missed [('W8', 'resized')], extra [], missing symbols 38.

The same generator supplies all layouts. This measures convention-specific behavior only. See metrics.json for individual hashes, class scores, timings and QA labels.
