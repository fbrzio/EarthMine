# Validation report

Percentages are the share of withheld gold systems that fall in the highest-ranked part of the land. Every system counts equally. Random selection of 10% of the land captures about 10%.

## Result

- On the locked Laverton district, random forest captured 28.2% of known systems in the top 10% of land. The hand-written geological score captured 23.8%.
- The model's gain over that rule there, +4.4 points, is not statistically distinguishable from zero.
- In cross-validation the gain was +6.3 points (+0.6 to +12.7). The model was chosen on those same folds, so this is slightly optimistic.
- On undeveloped deposits far from any mine, the machine-learning model did not beat the simple rule. See the next section.

## Does it find gold, or find mines?

Most labels are mined sites, so a model can score well by recognising mining districts or pits. Undeveloped deposits are the closest available stand-in for a new discovery.

| Withheld systems | Count | Geological score | random forest | random forest + surface layers |
|---|---|---|---|---|
| mined sites | 707 | 32.1% | 40.2% | 55.0% |
| undeveloped deposits, no mine within 1 km | 86 | 46.3% | 39.5% | 37.2% |
| undeveloped deposits, no mine within 2 km | 42 | 47.2% | 26.2% | 26.2% |

| Withheld systems | Gain from surface layers | Gain of model over rule |
|---|---|---|
| mined sites | +14.8 (+8.7 to +21.4) | +8.1 (+2.3 to +14.8) |
| undeveloped deposits, no mine within 1 km | -2.3 (-17.6 to +11.5) | -6.8 (-16.7 to +4.1) |
| undeveloped deposits, no mine within 2 km | +0.0 (-15.0 to +14.3) | -21.0 (-41.0 to -2.9) |

Top 10% of land, development area, points with 95% intervals. Surface layers help only on mined sites, so they detect disturbance and stay out of the model. This comparison was added after the main results were seen, and the undeveloped groups are small. Treat it as a strong warning, not a precise measurement.

## Method

- 294,583 development cells of 500 m holding 788 gold systems. 59,631 cells and 164 systems in the locked district.
- 5 folds of 40 km blocks. Training cells within 10 km of a test cell are removed. A system is never split.
- Unlabelled land is not treated as barren. Each model bag samples it afresh.
- Core features only: geology, structure, magnetics, gravity. No drilling, geochemistry, tenements, distance to mines or surface imagery.
- Intervals come from resampling whole blocks.

## Cross-validation, development area

| Approach | Top 1% | Top 5% | Top 10% | 95% interval, top 10% | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| random | 1.6% | 5.9% | 9.7% | 8.1% to 10.9% | 0.488 | 0.009 |
| greenstone only | 2.0% | 9.9% | 20.0% | 17.4% to 22.6% | 0.747 | 0.019 |
| distance to fault | 3.1% | 14.2% | 25.2% | 20.7% to 29.9% | 0.750 | 0.023 |
| distance to major fault | 2.9% | 11.8% | 23.4% | 16.2% to 32.7% | 0.632 | 0.017 |
| greenstone then fault | 3.1% | 15.5% | 28.1% | 23.2% to 32.6% | 0.793 | 0.027 |
| exploration density | 7.3% | 25.8% | 42.1% | 33.1% to 51.9% | 0.875 | 0.071 |
| A geological score | 4.7% | 19.8% | 33.6% | 26.9% to 41.3% | 0.812 | 0.035 |
| random forest | 4.7% | 20.5% | 39.9% | 32.2% to 48.9% | 0.843 | 0.040 |
| xgboost | 6.1% | 21.6% | 37.2% | 28.4% to 47.3% | 0.846 | 0.046 |
| lightgbm | 5.8% | 21.6% | 37.4% | 28.7% to 47.8% | 0.845 | 0.042 |

`exploration density` ranks land by past drilling. It is a reference, not a rival: holes are drilled around deposits because they were found, so it cannot be used to find new ones.

Gain of random forest over the best simple rule (A geological score):

| Land searched | Gain in systems captured | 95% interval |
|---|---|---|
| top 1% | -0.0 points | -1.9 to +2.4 |
| top 5% | +0.7 points | -3.8 to +6.0 |
| top 10% | +6.3 points | +0.6 to +12.7 |

## Locked test: Laverton, used once

| Approach | Top 1% | Top 5% | Top 10% | 95% interval, top 10% | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| random | 1.0% | 2.2% | 7.2% | 3.6% to 10.7% | 0.494 | 0.007 |
| greenstone only | 1.0% | 10.0% | 21.6% | 17.1% to 25.9% | 0.738 | 0.015 |
| distance to fault | 1.6% | 9.6% | 21.8% | 17.0% to 26.6% | 0.698 | 0.014 |
| distance to major fault | 2.1% | 6.9% | 18.7% | 5.2% to 36.8% | 0.550 | 0.009 |
| greenstone then fault | 2.3% | 10.2% | 22.5% | 18.3% to 28.0% | 0.736 | 0.016 |
| exploration density | 4.5% | 16.0% | 35.3% | 14.1% to 46.4% | 0.847 | 0.029 |
| A geological score | 0.6% | 10.4% | 23.8% | 18.2% to 28.7% | 0.759 | 0.016 |
| random forest | 2.5% | 15.5% | 28.2% | 18.2% to 38.4% | 0.783 | 0.020 |

| Land searched | Gain in systems captured | 95% interval |
|---|---|---|
| top 1% | +1.9 points | -0.4 to +4.9 |
| top 5% | +5.1 points | -2.0 to +16.0 |
| top 10% | +4.4 points | -4.3 to +13.7 |

## Inside greenstone only

Separating greenstone from granite is easy. This is the harder and more useful question. Percentages here are of greenstone land.

Development area:

| Approach | Top 1% | Top 5% | Top 10% | 95% interval, top 10% | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| random | 1.5% | 6.3% | 10.1% | 8.5% to 11.5% | 0.492 | 0.019 |
| distance to fault | 1.6% | 7.5% | 15.3% | 12.7% to 17.7% | 0.599 | 0.029 |
| distance to major fault | 1.8% | 6.9% | 12.9% | 8.9% to 17.8% | 0.550 | 0.025 |
| greenstone then fault | 1.6% | 7.6% | 15.1% | 12.4% to 17.8% | 0.588 | 0.028 |
| exploration density | 3.7% | 15.2% | 24.5% | 17.3% to 31.9% | 0.757 | 0.072 |
| A geological score | 1.9% | 10.1% | 18.9% | 13.9% to 25.0% | 0.632 | 0.037 |
| random forest | 2.2% | 10.8% | 19.2% | 14.2% to 26.4% | 0.695 | 0.042 |
| xgboost | 3.1% | 12.3% | 20.2% | 13.9% to 28.3% | 0.704 | 0.048 |
| lightgbm | 2.8% | 11.6% | 21.2% | 15.1% to 28.5% | 0.702 | 0.044 |

Laverton:

| Approach | Top 1% | Top 5% | Top 10% | 95% interval, top 10% | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| random | 1.0% | 2.3% | 7.2% | 3.4% to 10.9% | 0.494 | 0.014 |
| distance to fault | 1.4% | 4.3% | 10.5% | 5.7% to 15.2% | 0.521 | 0.016 |
| distance to major fault | 0.7% | 3.8% | 6.0% | 0.8% to 14.3% | 0.468 | 0.013 |
| greenstone then fault | 1.4% | 4.3% | 10.5% | 5.7% to 15.2% | 0.521 | 0.016 |
| exploration density | 3.5% | 9.3% | 15.6% | 5.8% to 26.6% | 0.720 | 0.031 |
| A geological score | 0.0% | 2.4% | 10.6% | 6.6% to 15.0% | 0.544 | 0.016 |
| random forest | 0.9% | 9.1% | 16.3% | 7.4% to 27.8% | 0.621 | 0.021 |

## What each data type adds (development area)

| Approach | Top 1% | Top 5% | Top 10% | 95% interval, top 10% | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| random forest | 4.7% | 20.5% | 39.9% | 32.2% to 48.9% | 0.843 | 0.040 |
| with surface layers | 10.0% | 31.7% | 52.6% | 45.8% to 58.8% | 0.895 | 0.095 |
| core plus geochemistry | 5.0% | 21.1% | 39.6% | 32.1% to 47.7% | 0.847 | 0.041 |
| core without geology | 4.7% | 20.4% | 34.5% | 26.4% to 43.9% | 0.826 | 0.035 |
| only geology | 5.7% | 22.7% | 38.1% | 30.6% to 45.5% | 0.832 | 0.040 |
| core without structure | 5.5% | 22.4% | 39.9% | 32.8% to 48.7% | 0.848 | 0.043 |
| only structure | 3.6% | 14.3% | 25.3% | 17.8% to 32.5% | 0.754 | 0.023 |
| core without magnetics | 5.7% | 20.5% | 37.1% | 28.7% to 45.3% | 0.838 | 0.041 |
| only magnetics | 2.2% | 14.8% | 25.6% | 21.0% to 31.3% | 0.736 | 0.022 |
| core without gravity | 5.1% | 21.0% | 39.5% | 30.6% to 49.4% | 0.835 | 0.038 |
| only gravity | 3.9% | 18.7% | 32.0% | 25.6% to 39.1% | 0.793 | 0.030 |

Surface layers and geochemistry can reflect mining or sampling that followed discovery. Any gain from them is not evidence that they find new deposits.

## Sanity checks

- Shuffled labels: ROC-AUC 0.514, top 10% capture 11.0%. Both should be near chance.
- Ordinary random split, for comparison only: top 10% capture 67.0%, against 39.9% with spatial validation. The difference is leakage between neighbours.
- Stricter labels (deposits, open pits, declines and shafts only):

| Approach | Top 1% | Top 5% | Top 10% | 95% interval, top 10% | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| random forest | 6.7% | 23.4% | 44.0% | 34.7% to 52.7% | 0.849 | 0.022 |
| A geological score | 7.0% | 24.3% | 40.5% | 32.0% to 48.9% | 0.818 | 0.019 |

## Capture in the top 10% by fold

| Fold | random forest | A geological score |
|---|---|---|
| 0 | 33.4% | 34.5% |
| 1 | 35.8% | 23.3% |
| 2 | 30.4% | 20.3% |
| 3 | 56.5% | 54.6% |
| 4 | 43.4% | 35.4% |

## Cell size

| Cell | random forest, top 10% | Geological score, top 10% |
|---|---|---|
| 250 m | 40.7% | 35.3% |
| 500 m | 39.7% | 33.6% |
| 1000 m | 41.8% | 33.3% |

## Features the model leans on

These are associations, not causes.

| Feature | Group | Mean absolute SHAP | Direction |
|---|---|---|---|
| greenstone_edge_signed | geology | 0.0477 | higher raises score |
| frac_greenstone | geology | 0.0371 | higher raises score |
| grv_dtgir | gravity | 0.0274 | higher raises score |
| contact_density_2500 | geology | 0.0269 | higher raises score |
| dist_ultramafic | geology | 0.0214 | lower raises score |
| grv_cscba_1vd | gravity | 0.0211 | higher raises score |
| dist_fault_intersection | structure | 0.0190 | lower raises score |
| frac_granite | geology | 0.0188 | lower raises score |
| dist_mafic_volcanic | geology | 0.0176 | lower raises score |
| dist_granite | geology | 0.0176 | higher raises score |
| grv_resid_10km | gravity | 0.0175 | higher raises score |
| dist_contact | geology | 0.0156 | lower raises score |

## Not done

- Discovery-date backtest: the public MINEDEX extract has no discovery dates.
- Weighting by deposit size: the extract has no resource figures, so a small working counts like a major mine.
- Check of geological assumptions by an economic geologist.
