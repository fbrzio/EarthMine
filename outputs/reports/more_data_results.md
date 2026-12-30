# Does more data help? Results

The plan, steps and selection rule were fixed first: see `docs/methods.md`. Percentages are the share of unseen gold systems captured in the top 10% of land. Changes are in points against the core model, with 95% intervals. An interval that includes zero means no reliable effect.

## Test B: all four training districts

| Step | All systems (1461) | Change | Undeveloped deposits (130) | Change |
|---|---|---|---|---|
| geological rule | 53.0% | -7.4 (-12.7 to -2.4) | 51.2% | -3.6 (-15.6 to +6.4) |
| 0 core | 60.3% | - | 54.7% | - |
| 1 + new maps | 65.0% | +4.7 (+0.4 to +8.8) | 50.4% | -4.4 (-13.4 to +4.3) |
| 2 + extra geophysics | 65.0% | +4.7 (+0.5 to +8.8) | 50.8% | -4.0 (-12.4 to +4.6) |
| 4 + better labels | 65.1% | +4.8 (+0.8 to +8.4) | 53.8% | -0.9 (-9.4 to +7.3) |
| 5 everything | 66.3% | +6.0 (+2.0 to +9.8) | 57.8% | +3.1 (-5.4 to +11.4) |
| alone: extra geophysics | 60.3% | -0.0 (-1.3 to +1.3) | 58.1% | +3.3 (-1.7 to +8.0) |
| alone: better labels | 60.7% | +0.3 (-0.6 to +1.3) | 56.5% | +1.8 (-1.2 to +5.2) |
| alone: geochemistry | 61.7% | +1.4 (-0.7 to +3.4) | 60.4% | +5.7 (+1.6 to +10.5) |
| core, trained on Eastern Goldfields only | 56.2% | -4.1 (-8.2 to +0.1) | 48.3% | -6.5 (-15.4 to -0.3) |
| luck: core, other seed | 60.5% | +0.2 (-0.6 to +1.0) | 54.9% | +0.2 (+0.0 to +0.6) |

![Change by step](../maps/more_data_steps.png)

Final recipe by the fixed rule: **alone: geochemistry**.

## Test C: Agnew-Wiluna, locked and used once

| Step | All systems (250) | Change | Undeveloped deposits (29) | Change |
|---|---|---|---|---|
| geological rule | 66.3% | -3.3 (-16.2 to +7.9) | 56.9% | -22.4 (-51.6 to +19.0) |
| core, trained on Eastern Goldfields only | 69.7% | - | 79.3% | - |
| final recipe: alone: geochemistry, all districts | 73.7% | +4.0 (-0.3 to +8.6) | 87.9% | +8.6 (-7.4 to +31.8) |

## Test A: original Eastern Goldfields folds

| Step | All systems (788) | Change | Undeveloped deposits (86) | Change |
|---|---|---|---|---|
| geological rule | 33.8% | -5.9 (-12.0 to -0.3) | 46.3% | +8.5 (-3.5 to +19.5) |
| 0 core | 39.7% | - | 37.8% | - |
| 1 + new maps | 43.1% | +3.4 (-2.2 to +9.7) | 39.9% | +2.1 (-10.5 to +14.4) |
| 2 + extra geophysics | 45.3% | +5.7 (+0.2 to +11.6) | 43.6% | +5.8 (-4.8 to +15.9) |
| 3 + new territory | 44.0% | +4.4 (-1.6 to +10.0) | 37.8% | +0.0 (-13.6 to +12.6) |
| 4 + better labels | 42.8% | +3.1 (-2.1 to +8.1) | 35.7% | -2.1 (-15.7 to +8.7) |
| 5 everything | 44.9% | +5.3 (-1.2 to +11.2) | 41.1% | +3.3 (-10.5 to +15.1) |
| alone: extra geophysics | 40.5% | +0.9 (-0.6 to +2.6) | 42.4% | +4.7 (+1.2 to +8.7) |
| alone: new territory | 37.9% | -1.8 (-7.1 to +2.9) | 37.2% | -0.6 (-9.8 to +7.9) |
| alone: better labels | 38.5% | -1.2 (-3.3 to +0.7) | 40.7% | +2.9 (-2.8 to +8.2) |
| alone: geochemistry | 40.0% | +0.4 (-2.0 to +3.1) | 44.2% | +6.4 (+0.0 to +13.3) |
| luck: core, other seed | 39.4% | -0.2 (-1.7 to +1.2) | 37.8% | +0.0 (-3.1 to +3.3) |

## Exploratory: granite types, all four training districts

Added after earlier results had been seen, so treat any gain as a lead to confirm. Changes are against "0 core".

| Step | All systems (1461) | Change | Undeveloped deposits (130) | Change |
|---|---|---|---|---|
| geological rule | 53.0% | -7.4 (-12.7 to -2.4) | 51.2% | -3.6 (-15.6 to +6.4) |
| 0 core | 60.3% | - | 54.7% | - |
| alone: granite types | 62.2% | +1.9 (-0.1 to +3.6) | 51.7% | -3.0 (-7.7 to +1.4) |
| 2 + extra geophysics | 65.0% | +4.7 (+0.5 to +8.8) | 50.8% | -4.0 (-12.4 to +4.6) |
| 2 + granite types | 67.4% | +7.1 (+2.9 to +11.1) | 54.2% | -0.5 (-8.8 to +7.5) |

## Exploratory: ideas for lifting the ceiling, original folds

Added after earlier results had been seen, so treat any gain as a lead to confirm. Changes are against "2 + extra geophysics".

| Step | All systems (788) | Change | Undeveloped deposits (86) | Change |
|---|---|---|---|---|
| geological rule | 33.8% | -11.6 (-20.0 to -4.5) | 46.3% | +2.7 (-7.5 to +12.2) |
| 2 + extra geophysics | 45.3% | - | 43.6% | - |
| 2 + deep crust | 44.6% | -0.7 (-2.5 to +1.0) | 38.8% | -4.8 (-9.3 to -0.7) |
| 2 + 40 m magnetics | 44.6% | -0.8 (-1.9 to +0.6) | 41.3% | -2.3 (-6.7 to +1.3) |
| control: survey spacing only | 44.4% | -1.0 (-2.8 to +0.6) | 40.7% | -2.9 (-7.1 to +0.0) |
| 2 + big deposits count more | 45.0% | -0.3 (-2.5 to +2.2) | 38.8% | -4.8 (-10.0 to +0.0) |
| 2 + all three | 44.9% | -0.5 (-3.0 to +1.9) | 38.8% | -4.8 (-10.4 to +1.6) |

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
