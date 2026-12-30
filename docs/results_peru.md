# Peru gold: results (30 December 2026)

**In Peru, a simple geology rule finds gold better than the AI model.** In the test district the rule put 57% of the
known gold systems in the best 10% of land. The AI model put 35% there. A random map puts 10% there on average.
Use the rule's ranking, not the model's.

How to read the scores: all land is ranked from best to worst, then we count how many hidden gold systems fall in the
best 1, 5 or 10%. Higher is better. A gold system is a group of gold sites less than 1 km apart. The range in
brackets is the 95% range: with this few systems, the true value could be anywhere in it.

## 1. What was tested

| Area | Use | Land cells (500 m) | Gold systems |
|---|---|---|---|
| Nazca-Chala (pilot) | Training and cross-validation | 160,846 | 123 |
| Ocona | Test district, scored once | 83,820 | 46 |
| Pataz | A different kind of gold district, about 860 km away | 146,492 | 52 |

Target: vein gold where gold is the first metal listed. River gold and the young volcanic (epithermal) belts are left
out of the target. The main model uses rock type, faults and terrain only. The rule, the model settings and the way of
choosing between models were fixed before any score was computed.

## 2. Test district, scored once

| Method | Top 1% | Top 5% | Top 10% |
|---|---|---|---|
| **Geology rule** (pluton, contact, faults, no young cover) | 7.2% | 34.4% | **57.2% (44-69)** |
| Shorter rule: inside a pluton, then nearest fault | 3.3% | 26.1% | 48.9% (30-62) |
| **AI model** (logistic regression) | 2.2% | 7.6% | **34.8% (20-49)** |
| AI model plus ASTER mineral picture (best recipe in the pilot) | 2.2% | 8.7% | 28.3% (18-38) |
| AI model plus every open layer | 4.3% | 16.3% | 32.6% (16-49) |
| AI model plus stream chemistry | 5.4% | 18.5% | 28.3% (10-45) |

Compared with the shorter rule, which was the best rule in the pilot, the model is 14 points worse at the top 10%
(range -27 to +8, so not proven) and 19 points worse at the top 5% (range -29 to -5).

## 3. Inside the pilot area (5 folds of 40 km blocks, 10 km gap)

| Method | Top 10% |
|---|---|
| Shorter rule | 27.6% (17-43) |
| Distance to nearest fault | 26.4% (19-36) |
| Logistic regression (chosen) | 25.2% (12-39) |
| LightGBM | 24.8% (14-40) |
| Geology rule | 23.0% (16-32) |
| XGBoost | 22.8% (13-37) |
| Random forest | 22.4% (12-38) |
| One random map, for scale | 15.7% (10-25) |

No model is clearly better than chance or than a rule here.

What each added group changed at the top 10%:

| Added group | Change |
|---|---|
| ASTER mineral picture | +5.3 points (+0.6 to +12.0) |
| Stream chemistry | +1.6 (-3.0 to +7.1) |
| INGEMMET alteration polygons | +0.4 (-4.9 to +6.3) |
| World magnetic grid and gravity stations | -0.4 (-9.2 to +9.3) |
| Sentinel-2 mineral ratios | -1.6 (-6.5 to +4.8) |
| Dikes | -2.8 (-6.5 to +2.6) |

Only the ASTER picture passed, and only just. Six groups were tried, so one could pass by luck. In the test district
it lowered the score by 6.5 points, so it is not a real gain.

## 4. Pataz: does the model travel?

No. The model trained on the coast found 1.9% (0-9) in the top 10%, worse than chance. The same rule found 39.3%
(8-55). A model trained inside Pataz reached 31.5% (18-42). The coastal model learned things that hold only on the
coast.

## 5. Checks

- **Scrambled gold labels:** 12.3% at the top 10%, close to the 10% expected. No sign of a leak.
- **Easy random split:** 47.4%, against 25.2% with proper blocks. A study that splits at random would look almost
  twice as good as it is.
- **Mining activity alone** (informal miners, small mines, old waste): 51.6% in the pilot, 73.9% in Ocona, 61.5% in
  Pataz. It beats everything, because it shows where people already mine. It cannot point to new ground, so it is never
  a model input.
- **All hard-rock gold, not only veins** (test district): rule 41.9% (27-55), model 30.0% (18-44).

## 6. Why the model is weaker here than in Australia

| | Western Australia | Peru |
|---|---|---|
| Gold systems for training | 1,461 | 123 |
| Detailed magnetics and radiometrics | Yes | Only as colour pictures, or 3.7 km cells |
| Open drilling data | Yes | None found |
| Final test, top 10%: rule / model | 50% / 47% | 57% / 35% |

With 123 examples a model picks up local habits. The rule holds general knowledge about this deposit type and does not
need examples. In Australia too, the model did not beat the rule in new districts.

## 7. Limits

- Gold labels are INGEMMET's list of known sites. Land with no site is unexplored, not proven empty.
- The geology rule was second-best among the rules in the pilot. That it is the best overall was seen only after the
  test, so 57% is probably a little flattering. It also led in Pataz.
- The test district is next to the pilot area and in the same gold belt. It does not prove the rule works across Peru.
- 12% of the pilot land has no cloud-free Sentinel-2 value; the model fills those cells with a typical value.
- The original ASTER scenes were downloaded but not used. INGEMMET's ASTER picture was used instead.
- Pataz was looked at once in a rehearsal before the last downloads arrived. No setting was changed because of it.

## 8. What would help most

1. Numeric airborne magnetic and radiometric grids from INGEMMET. Only pictures are public; this needs a request.
2. More gold sites for training, from the other vein belts of Peru.
3. A half-rule, half-model blend, tested in the pilot area first and then in a new district. Ocona cannot be the test
   again.

## 9. Files

- Scores: `outputs/reports/results_peru_cv.json`, `results_peru_test.json`, `results_peru_transfer.json`
- Ranked cells: `outputs/predictions/peru_prospectivity_500m.parquet`. Use `rule_rank` (0.01 = best 1% of the area).
- Downloads and checks: `outputs/reports/peru_downloads.json`
- Code: `scripts/ingest_peru.py`, `peru_build.py`, `peru_train.py`, `peru_verify.py`; settings in `configs/peru.yaml`
- INGEMMET data may be used for derived work with credit. Commercial use and sharing the data are not cleared.
