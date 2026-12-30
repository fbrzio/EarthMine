## How to read these results
- Tests A, B and C cover different land, so their percentages cannot be compared with each other. The new districts are easier: the simple rule rises from 34% to 53% between tests A and B.
- Many recipes were compared. A single interval that just clears zero can be luck.
- The score shows that known gold can be found again after hiding it. It does not show that new gold can be found.

## The locked district in context
Gold in Agnew-Wiluna sits in greenstone rock, which covers 16% of the land there. That makes a high score easier to reach.

| Method, Agnew-Wiluna | All systems (250) | Undeveloped deposits (29) |
|---|---|---|
| Random land | 9% | 6% |
| Any greenstone, picked at random | 59% | 67% |
| Simple geological rule | 66% | 57% |
| Final recipe | 74% | 88% |

- Final recipe against the simple rule: +7 points on all systems (-7 to +24, not reliable) and +31 on undeveloped deposits (+5 to +50, from only 29 deposits).
- Final recipe against greenstone picked at random: +12 on all systems (-3 to +27) and +14 on undeveloped deposits (0 to +31).
- The interval was added after the locked run by repeating the same seeded fit, which gave exactly the recorded result. Nothing was tuned.

## Other checks
| Check | Result | Report |
|---|---|---|
| Measured gold in government samples over 2 km from known gold | No reliable link with high scores | `results_measured_gold.json` |
| Federal expert gold map (2010), same land | Expert map 30%, model 45% on all systems. No clear difference on undeveloped deposits | `results_expert_map.json` |
| Drill results announced since 2001 (106 sites) | 42% in the top 10%, simple rule 29% | `results_recent_drilling.json` |
| The same, over 1 km from recorded gold (24 sites) | 21%, with a wide range of 8% to 35% | `results_recent_drilling.json` |
| Deposit size | Over 20 t: model 7 of 21, simple rule 10 of 21 | `results_deposit_size.json` |

The expert map was made to pick large camps, not to rank every small deposit, so this comparison favours the model.

## Limits of the data
- Discovery dates could not be recovered reliably, so there is no test of the form "train on finds before a year, predict later ones".
- Sharper magnetics were flown more closely near known gold: 62% of known gold cells in greenstone have lines 50 m apart or closer, against 45% of other greenstone. Line spacing is therefore tested as a control.
