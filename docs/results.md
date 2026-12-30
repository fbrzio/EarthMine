# Results: Western Australia gold model

Everything about the scores of the Western Australian (Yilgarn) gold model in one place: the final results, the test plan fixed beforehand, the ideas tested afterwards, the model card and the progress log.

Parts of this document:

1. Results of the rebuild on this PC (30 December 2026)
2. Final test on unseen districts: what was fixed beforehand
3. Hypotheses to improve the greenfield model (written before any was tested)
4. Model card: gold prospectivity, Eastern Goldfields, v0.1
5. Progress

---

## Results of the rebuild on this PC (30 December 2026)

Score used everywhere: the share of withheld gold systems that fall inside the best-ranked 10% of land.
Picking land at random gives 10%. Ranges in brackets are 95% intervals from resampling 40 km blocks.
"Undeveloped" means deposits more than 1 km from any mine: the group closest to a real new discovery.

### 1. Final test on two districts no model had seen (run once, plan in the part "Final test on unseen districts: what was fixed beforehand" of this document)

Plutonic-Peak Hill and Ravensthorpe: 101 gold systems, 11 undeveloped. File: `outputs/reports/results_models_fresh.json`.

| | All known gold | Undeveloped (11 only) |
|---|---|---|
| Geology rule | 50.2% (26-73) | 18.2% (0-56) |
| **Final model: XGBoost, greenfield features** | **46.9% (19-75)** | **36.4% (8-78)** |
| Side: half rule, half model | 48.8% | 36.4% |
| Side: random forest | 50.2% | 36.4% |
| Side: LightGBM | 44.9% | 27.3% |
| Side: logistic regression | 52.0% | 18.2% |
| Side: one-class, gold ground only | 40.1% | 18.2% |
| Side: core features only | 45.0% | 31.8% |

By district (all known gold): Plutonic-Peak Hill rule 41.2%, model 38.2%. Ravensthorpe rule 77.9%, model 84.2%.

**Reading.** In new districts the model is about 4 to 5 times better than chance, but it did not beat the
simple geology rule on all known gold (change -3.3 points, range -15.4 to +10.2). On the 11 undeveloped
deposits it found 4 against the rule's 2, which is too few to count as proof. The gain seen inside the
training region (+13 points) did not carry over to new ground. This result must not be tuned against.

### 2. Inside the training region (5 folds of 40 km blocks, 1,461 systems, 130 undeveloped)

| Model | All | Undeveloped |
|---|---|---|
| A geology rule | 53.0 (48-58) | 51.2 (40-61) |
| B random forest | 64.4 (59-70) | 50.8 |
| C XGBoost | 65.6 (59-72) | 51.3 |
| D LightGBM | 65.0 (59-71) | 48.8 |
| E image model (CNN, graphics card) | 56.2 (51-62) | 54.0 (44-64) |
| Scrambled-label control | 11.6 | 9.6 |

22 model types were compared (`results_models_zoo.json`). The top nine sit within about 2 points of each
other (extra trees 66.1, XGBoost 65.6, histogram boosting 65.2, AdaBoost 65.2, LightGBM 65.0, CatBoost 65.0,
ranking XGBoost 64.7, kernel SVM 64.5, random forest 64.4). The limit is the data and labels, not the model type.

No improvement idea and no blend passed the fixed selection rule, so plain XGBoost stayed the final recipe.

### 3. Checks

- Rehearsal of the final test on Agnew-Wiluna (already used): rule 66.3%, model 71.4%; undeveloped 56.9% / 75.9%.
- Other block layouts (`results_models_robust.json`), model vs rule on all gold: shifted 40 km blocks 67.1 / 52.7;
  25 km blocks 65.7 / 51.8; 60 km blocks 68.6 / 54.3. The picture does not depend on where blocks are drawn.
- Cell size (main area, core features): 250 m 40.5%, 500 m 39.6%, 1000 m 40.7%. No reason to leave 500 m.
- Rebuild vs the stopped cloud run: same cells, systems and features; scores within about 1 point.
- Adding districts (`results_more_data_original.json`, main area): core 39.5% → with everything 44.9%
  (+5.4, range -1.3 to +11.7). "New territory" alone: -2.0. More land by itself did not help.
- Image model with the wide view only: folds 49.3, 56.1, 62.5, 61.4, 61.6. The 40 m close-up adds nothing clear.
- Image model scrambled control, first three folds: 16.3, 26.4, 17.7. This is above the 10% expected and
  needs an explanation before the image model's score is trusted.

### 4. Product

- Map: `outputs/maps/*.tif` (prospectivity, uncertainty, coverage, outside-training-range), 1,734,930 cells
  over seven areas, every cell scored by a model that did not train on its block.
- Targets: `outputs/targets/` holds 917 areas (495 greenfield, 422 extension), 1.14% of the land.
- App: FastAPI + built web page on port 8000 (`.claude/launch.json`, config `earthmine-app`). Checked in the
  browser: layers, target list, evidence panel, known gold shown apart from AI targets, and the six exports
  (CSV, GeoJSON, GeoParquet, GeoTIFF, two PDFs) all return valid files. No tenement table, so that layer is empty.

### 5. "All evidence" models: company drilling and assays (separate from the greenfield model)

Source: GSWA WAMEX flat tables (one 44 GB PostgreSQL dump). Scripts: `ingest_wamex_tables.py` (split, tables),
`build_evidence_features.py`, `train_models.py evidence`. Results: `outputs/reports/results_models_evidence.json`.

Data kept for the study areas: 1,858,459 drillholes (from 75.9 million assay intervals state-wide) and 7,197,655
company surface samples. Cleaning: a small negative number means "below the detection limit" and counts as
nothing found; codes of -1000 or lower and impossible values are missing; every element has one common floor
(the 30th percentile of measured values), so a poor detection limit cannot look like an anomaly; gold from
reports written in parts per billion under a parts-per-million heading was rescaled (16,118 holes, 165,646 samples).
57 features in six groups: drilling pattern, drillhole gold, drillhole pathfinders, and the same three for surface samples.

Same test as section 2 (5 folds of 40 km blocks, 1,461 systems, 130 undeveloped), XGBoost, top 10% of land:

| Model | All known gold | Undeveloped |
|---|---|---|
| Greenfield model (reference) | 66.0 (60-72) | 50.0 (39-60) |
| + surface pathfinders, no gold | 67.7 (62-73) | 53.1 (42-64) |
| + drillhole pathfinders, no gold | 75.4 (71-80) | 75.9 (68-83) |
| + surface gold | 80.2 (76-84) | 67.2 (58-77) |
| + drillhole gold | 88.4 (86-91) | 93.8 (88-98) |
| **All evidence** | **90.2 (88-92)** | **91.9 (86-97)** |
| All evidence without drillhole gold | 88.3 (86-90) | 87.8 (82-93) |
| Control: greenfield + where people drilled and sampled (no assay values) | 83.8 (81-87) | 87.4 (81-93) |
| Control: where people drilled and sampled only | 77.6 (73-81) | 85.5 (78-91) |
| Control: gold assays only | 86.8 (84-89) | 90.8 (84-96) |
| Control: all evidence, scrambled labels | 7.8 (6-10) | 8.2 (4-13) |

**Reading.**
- Most of the jump is "where people drilled", not what the assays say. 92.4% of gold cells lie within 1 km of
  a drillhole, against 17.8% of all land. The location of holes and samples alone, with no assay value and
  no geology, scores 77.6% on all gold and 85.5% on undeveloped deposits.
- What the assay values add once the drilling pattern is known: all evidence +6.3 points on all gold
  (range +4.4 to +8.2) and +4.5 on undeveloped (+1.2 to +8.7). Drillhole gold alone: +4.5 and +6.4.
  Pathfinder elements without gold add nothing beyond the pattern.
- Company surface pathfinders, the only group here that does not need a drill rig, gave +1.8 points
  (range -0.9 to +4.7) on all gold and +3.1 (-2.5 to +9.0) on undeveloped: not a clear gain.
- The scrambled-label control is at 7.8%, so there is no leak through the validation itself.

**On districts kept apart from training** (`results_models_evidence_districts.json`). One run, recipes fixed
beforehand, trained on the main area and the three training districts only. All three test districts had been
used before, so this is a second look for information and nothing was chosen from it. Top 10% of land:

| District (gold systems) | Geology rule | Greenfield model | Where people drilled only | All evidence |
|---|---|---|---|---|
| All three (351) | 64.2 (51-74) | 74.0 (62-86) | 87.8 (81-93) | 93.3 (88-97) |
| Agnew-Wiluna (250) | 66.3 | 71.4 | 91.6 | 94.1 (90-97) |
| Plutonic-Peak Hill (82) | 41.2 | 35.8 | 78.9 | 86.7 (73-96) |
| Ravensthorpe (19) | 77.9 | 84.2 | 84.2 | 100.0 |
| Undeveloped, all three (40) | 51.2 | 75.0 | 97.5 | 100.0 |

The all-evidence score carries over to other districts (93.3% against 90.2% in cross-validation), unlike the
greenfield gain. The drilling pattern alone reaches 87.8%, so the same caution applies: the assays add about
5 points beyond knowing where the holes are. The greenfield figure for Plutonic-Peak Hill differs slightly from
section 1 (35.8 against 38.2) because Agnew-Wiluna was left out of training here.

**What this model is and is not.** A deposit is recorded because drilling found gold there, so drillhole gold
near a known deposit partly restates the label. The all-evidence model is useful for ranking ground that has
already been explored (for example, drilled ground with gold but no recorded deposit). It cannot find gold
in ground nobody has drilled, and it never replaces the greenfield model: `configs/resources/gold_orogenic.yaml`
bans drilling and geochemistry groups there.

### 6. Nine hypotheses from a second literature search (none kept)

Written down before testing in the part "Hypotheses to improve the greenfield model (written before any was tested)" of this document, with 13 new sources. Tested on training land only,
on the usual blocks and on a new, harder layout that leaves one whole district out. None passed the rule.
With a district left out the greenfield model still beats the geology rule on all gold (57.2% against 47.0%)
in each of the four training districts, but not on undeveloped deposits (41.2% against 47.2%).
Full table and reading in that file.

### 7. Not done

- Four DASC files need a manual browser download (the site refuses automatic clients).
- The split drilling tables (44 GB) are kept in `D:/earthmine_data/scratch/wamex/`; they can be deleted once the
  reduced tables in `interim/wamex/` are no longer to be rebuilt.
- The map and targets still come from the greenfield model; no all-evidence map has been made.
- CatBoost is installed in the environment but not listed in `pyproject.toml`; a `uv sync` would remove it.
- The copies of other companies' methods have now run: see section 7.

### 8. Copies of other groups' methods (finished 30 December, 13:38)

Same test as section 2: 5 folds of 40 km blocks, share of withheld gold systems inside the best 10% of land.
"Change" is against the reference random forest on the same folds. File: `outputs/reports/results_company_methods.json`.

| Method | All systems (1,461) | Change (95% range) | Undeveloped (130) | Change (95% range) |
|---|---|---|---|---|
| Reference random forest | 64.4% | | 50.8% | |
| SensOre-style (keep the variables that matter: 476 to 112) | 63.3% | -1.1 (-4.1 to +1.6) | 54.6% | +3.8 (-0.7 to +9.3) |
| Learns from failed drilling (28,856 drilled cells without gold as barren land) | 60.6% | -3.8 (-8.9 to +1.5) | 42.3% | -8.5 (-15.2 to -1.8) |
| Our image model | 56.2% | -8.2 (-12.5 to -4.1) | 54.0% | +3.3 (-6.2 to +13.0) |
| Yilgarn image network (published paper's method) | 54.1% | -10.3 (-15.5 to -4.7) | 54.0% | +3.2 (-8.4 to +13.5) |
| Map pretraining (KoBold-style) | 51.6% | -12.8 (-18.8 to -6.9) | 58.3% | +7.5 (-6.3 to +21.2) |
| Reference + SensOre-style | 64.1% | -0.3 (-2.1 to +1.1) | 51.2% | +0.4 (-3.3 to +4.3) |
| Reference + failed drilling | 64.9% | +0.5 (-2.2 to +3.7) | 48.1% | -2.7 (-7.6 to +2.2) |
| Reference + image model | 62.2% | -2.2 (-4.6 to +0.1) | 53.8% | +3.1 (-2.8 to +8.8) |
| Reference + Yilgarn network | 62.2% | -2.2 (-4.8 to +0.7) | 51.5% | +0.8 (-6.9 to +7.7) |
| Reference + map pretraining | 60.6% | -3.8 (-7.2 to -0.5) | 56.3% | +5.6 (-2.7 to +13.5) |
| All together | 61.8% | -2.6 (-5.7 to +0.4) | 56.2% | +5.4 (-2.1 to +12.5) |

- No copy passes the selection rule: none has a range above zero on either list. Nothing changes in the final model.
- Inside greenstone only (1,349 systems) the reference finds 23.6% and every copy is level or lower.
- The Yilgarn network scores 88.4% accuracy when tested the paper's way (random squares) and 85.6% on land it
  has not seen (81% to 89% by fold). The accuracy figure looks strong, but on the ranking test it finds 54%.
- Replaying exploration in rounds: one fixed map reaches 68.7% of systems; a map that is retrained after each
  round reaches 74.8% (+6.2, +1.1 to +11.1); retraining plus some exploring 74.9% (+6.3, +1.3 to +11.6).
  On undeveloped deposits the gain is +5.4 (-3.5 to +16.0), not clear. This is the one clear gain in this section.
- Seven-area repeat of the earlier build-up (`results_more_data_wide.json`): rule 53.0%, core 60.7%, everything
  66.4% (+5.8, +1.9 to +9.5); undeveloped 53.5% to 55.3% (+1.8, -6.9 to +11.5). Close to the stopped run's 66% / 58%.
- The PC slept during two folds (about 8.5 hours each on the clock), so run times in the logs are not real.

---

## Final test on unseen districts: what was fixed beforehand

Written 2026-12-30, before any model scored Plutonic-Peak Hill or Ravensthorpe.

- **Main result:** plain XGBoost on the greenfield features ("reference" in the improve stage). It is what the
  selection rule picked, and the owner chose "all known gold" as the goal after seeing the 22-model table.
- **Main number:** share of gold systems in the top 10% of land, both districts together, against the geological rule.
- **Side results, for information only:** half rule and half model, random forest, LightGBM, logistic regression,
  one-class, and core features only. None of them can replace the main result afterwards.
- **Known limits:** 101 gold systems in all, 19 of them in Ravensthorpe, and only 11 undeveloped deposits.
  5.6% of Ravensthorpe cells have no magnetic data.
- The test is run once. The script was rehearsed on Agnew-Wiluna, which was already used.

---

## Hypotheses to improve the greenfield model (written before any was tested)

Written on 30 December 2026, after the final test showed the problem to solve: inside the training region the
model beats the geology rule by 13 points, but on two unseen districts it did not beat it (46.9% against 50.2%).
The gain does not carry over to new districts. `methods.md` already covers 60 sources and most of its
ten experiments have been run. This note adds 13 sources on that one gap and turns them into tests.

### What the new papers say

All were read as abstracts (index record or article page), not full text.

- **Testing by whole clusters is the hardest test, and the honest one for new ground.** Scores fall step by
  step from random splits to spatial blocks to leave-one-cluster-out; a small core of predictors stays
  important under every scheme and reads as "transferable", while secondary predictors come and go [N1].
  Leave-one-cluster-out with out-of-fold ensembling is used the same way in Ireland [N2].
- **Many workflow choices give "good" models by chance.** Results swing with the number of features, the
  algorithm and the tuning metric; agreement across deliberately varied workflows is more reliable than any
  single one [N3]. A graphite study averages de-correlated models over negative-label draws, algorithms and
  feature sets for the same reason [N4].
- **Which cells count as "barren" matters.** Random unlabelled cells mislabel hidden deposits ("label
  crossover") [N5]. Negative labels taken from real exploration data are proposed instead of random ones [N6],
  and documented drill-tested false targets work as negatives under spatially grouped folds [N7]. One study
  found negatives from geologically different ground gave the best scores [N8] - which is also the "easy
  negatives" trap listed in `methods.md`, so this cuts both ways.
- **Which cells count as "gold" matters.** Deposits are few; adding mineral occurrences as positives is a
  standard remedy, and annotation is noisy and changes with time and jurisdiction [N8] [N9].
- **Moving a model to another area is a known, named problem.** Transfer between mineral belts with a forest
  [N10]; aligning feature distributions between a source and a target area with an adversarial network [N11].
  Outside geology, the two classic cheap tools are re-weighting training rows to look like the target
  [N12] and aligning feature statistics between domains [N13].
- **Relations between evidence and deposits change from place to place** (spatial non-stationarity) [N14].

### How every hypothesis is tested

Two layouts, both on training land only. Agnew-Wiluna, Laverton, Plutonic-Peak Hill and Ravensthorpe are not touched.

1. **Blocks**: the usual 5 folds of 40 km blocks with a 10 km buffer (1,461 systems).
2. **Leave one district out**: train on three of the four training districts (Eastern Goldfields, Norseman,
   Southern Cross, Murchison), score the fourth, in turn. This is the new test. It imitates the failed case:
   a district the model has never seen.

Model: XGBoost on greenfield features with the settings already chosen, unless the hypothesis changes them.
Score: share of gold systems in the top 10% of land, all systems and undeveloped deposits, with paired 95%
intervals against the reference. A second seed shows the size of luck.

**Rule, fixed now.** A hypothesis is kept only if, on blocks, its interval is above zero on all systems or on
undeveloped deposits and it loses no more than 1 point on the other (the project's standing rule), AND it
loses no more than 1 point on all systems when a district is left out. A clear gain with a district left out
is reported as "helps transfer" even if blocks show nothing. Nothing is re-tested on the fresh districts: they
are used up, so anything kept stays provisional until another unseen district exists.

### The hypotheses

| # | Hypothesis | What changes | Why (source) | What would count against it |
|---|---|---|---|---|
| H1 | Geophysics means different things in different districts; aligning it helps transfer | Magnetic and gravity features become ranks within their own district (label-free) | [N11] [N13] [N14] | Absolute levels carry real signal, so blocks get worse |
| H2a | Drilled ground with no gold is a better "barren" example than random land | Half of each bag's unlabelled cells come from cells with 5 or more holes nearby and best assay under 0.1 g/t | [N5] [N6] [N7] | Barren drilling sits in prospective rocks, so the model learns "greenstone is barren" and the overall score drops |
| H2b | Same, taken to the limit | All unlabelled cells are drilled-barren cells | same | same, stronger |
| H3 | More positives help: drill hits are gold too | Cells whose own drillholes reach 1 g/t count as extra positives in training only | [N8] [N9] | Hits cluster round known mines; adds weight to what is already known |
| H4 | Training rows that look like the target land should count more | Rows re-weighted by how target-like they are (a classifier tells training land from target land, no labels) | [N12] | Weights are noisy; little overlap between districts |
| H5 | Trees that must respect geology transfer better | Score may only rise with greenstone share, fault density and nearness to faults and contacts | `methods.md` exp. 2, [N1] | The data disagree with the textbook direction in some districts |
| H6 | The Eastern Goldfields dominates training; equal say per district helps | Each district's gold and barren land get the same total weight | [N10] [N14] | Fewer effective examples, noisier model |
| H7 | Two different model families agree on what transfers | Average rank of XGBoost and logistic regression | [N3] [N4] | The weaker member drags the top ranks down |
| H8 | Simpler trees transfer better | Depth 2, at least 20 weighted rows per leaf, 300 trees | [N1] [N3]; shallow trees already won the tuning | Underfits inside the training region |

Controls: the reference with another seed; the geology rule.

H2 and H3 use drilling only to choose training labels. The model still sees greenfield features only, and
the held-out land is always scored against the recorded gold systems, unchanged.

### Results (run after the text above was written)

Files: `outputs/reports/results_hypotheses_{blocks,districts}.json`, script `scripts/train_hypotheses.py`.
Top 10% of land, change against the reference with its 95% range. 1,461 systems, 130 undeveloped.
54,302 cells counted as drilled-barren and 7,934 as drill hits.

| | Blocks: all | Blocks: undeveloped | District left out: all | District left out: undeveloped |
|---|---|---|---|---|
| Geology rule | 53.0 | 51.2 | 47.0 | 47.2 |
| Reference | 66.0 | 50.0 | 57.2 | 41.2 |
| H1 aligned geophysics | -0.6 (-1.9 to +0.6) | +1.5 (-1.4 to +4.6) | -1.3 (-2.8 to +0.1) | -3.1 (-6.5 to -0.4) |
| H2a half drilled-barren | +0.0 (-1.7 to +1.7) | +0.8 (-3.4 to +4.7) | +1.2 (-0.3 to +2.8) | +0.0 (-4.3 to +4.1) |
| H2b all drilled-barren | -2.1 (-4.3 to +0.2) | +0.8 (-5.1 to +6.5) | -1.0 (-3.8 to +1.5) | -0.4 (-6.1 to +5.5) |
| H3 drill hits as gold | -6.1 (-11.3 to -1.1) | +4.7 (-5.2 to +13.9) | -6.7 (-9.8 to -3.8) | -1.9 (-9.2 to +6.1) |
| H4 weight target-like land | -1.4 (-3.6 to +0.6) | +6.2 (+1.2 to +11.3) | -2.2 (-5.7 to +1.3) | -1.2 (-6.7 to +4.5) |
| H5 trees respect geology | +0.2 (-0.4 to +0.7) | +0.8 (+0.0 to +2.7) | +0.2 (-0.6 to +1.0) | -0.8 (-2.4 to +0.0) |
| H6 equal say per district | -0.6 (-4.4 to +3.7) | +3.1 (-4.5 to +10.8) | +0.2 (-2.5 to +2.9) | +3.5 (-0.4 to +7.9) |
| H7 with logistic regression | -0.3 (-3.4 to +2.6) | +1.7 (-3.6 to +6.8) | -0.4 (-3.3 to +2.7) | -0.8 (-8.1 to +5.8) |
| H8 simpler trees | -0.2 (-1.4 to +1.0) | +1.3 (-1.5 to +4.5) | -0.7 (-2.5 to +1.3) | -2.7 (-7.4 to +1.8) |
| Luck: other seed | -0.4 (-1.4 to +0.5) | +0.8 (+0.0 to +2.5) | -0.3 (-1.1 to +0.5) | +0.4 (-2.0 to +2.5) |

Reference by district left out (rule in brackets): Eastern Goldfields 41.6 (33.7), Norseman 86.4 (56.3),
Southern Cross 92.1 (70.5), Murchison 67.5 (60.5).

**Kept by the rule: none.** No hypothesis shows a clear gain with a district left out.

What was learned:

1. **Inside the Yilgarn the model does carry over to a district it has never seen.** With a whole district
   left out it still beats the rule by 10.2 points on all systems (57.2 against 47.0, range +4.4 to +17.0),
   in every one of the four districts. So the failure on Plutonic-Peak Hill is not a general failure to
   transfer; it points at that district being different ground from the training districts.
2. **For undeveloped deposits in a new district the rule is still ahead** (47.2 against 41.2, not a clear
   difference). This matches the fresh test and the earlier "half rule, half model" result.
3. **H4 (weight target-like land) is the nearest miss**: +6.2 on undeveloped deposits on blocks, clear of
   zero, but it loses 1.4 points on all systems and shows nothing with a district left out. Not kept.
4. **H3 (drill hits as gold) clearly hurts** all-systems capture (-6.1 and -6.7). Drill hits are not the same
   thing as recorded deposits; adding them moves the model toward heavily drilled ground.
5. **H1 (aligning geophysics by district) hurts transfer** on undeveloped deposits (-3.1, clear of zero).
   Absolute magnetic and gravity levels carry real information.
6. **H2 (drilled-barren land as negatives) changes little.** Half-and-half is the only variant that is up in
   both layouts on all systems (+0.0 and +1.2), but neither is clear of zero.
7. The differences between most variants are about the size of the luck control (0.3 to 0.8 points). This
   repeats the 22-model comparison: on this data, changing the training recipe moves the score very little.
   The limit is information, not method.

### Sources

- [N1] Validation design and cross-cluster transferability in machine learning-based prospectivity mapping of magmatic Ni sulphide systems, 2026. Ore Geology Reviews. https://doi.org/10.1016/j.oregeorev.2026.107313
- [N2] Variogram-based spatial blocking and out-of-fold models prospectivity ensembling, 2026. Ore Geology Reviews. https://doi.org/10.1016/j.oregeorev.2026.107734
- [N3] Workflow-Induced Uncertainty in Data-Driven Mineral Prospectivity Mapping, 2024. Natural Resources Research. https://doi.org/10.1007/s11053-024-10322-8
- [N4] Mineral Prospectivity Modeling of Graphite Deposits and Occurrences in Canada, 2025. Natural Resources Research. https://doi.org/10.1007/s11053-024-10451-0
- [N5] Recursive Annotation for Negative Labeling in Data-Driven Mineral Prospectivity Mapping, 2025. Natural Resources Research. https://doi.org/10.1007/s11053-025-10510-0
- [N6] Machine Learning-based Mineral Prospectivity Mapping: Exploring the Role of Negative Training Labels to Enhance Predictive Models. EGU General Assembly abstract. https://doi.org/10.5194/egusphere-egu24-820
- [N7] Documented False Conductors as Negative Labels for Copper Prospect Ranking in Massive Sulfide Exploration, 2026. arXiv preprint. https://doi.org/10.48550/arxiv.2612.19646
- [N8] Class Label Representativeness in Machine Learning-Based Mineral Prospectivity Mapping, 2025. Natural Resources Research. https://doi.org/10.1007/s11053-025-10468-z
- [N9] Targeting Sensitivity and Selectivity in Data-Driven Mineral Prospectivity Mapping in Response to Mineral System-Based Geodata Annotation, 2026. Natural Resources Research. https://doi.org/10.1007/s11053-026-10691-2
- [N10] Quantifying uncertainty and improving prospectivity mapping in mineral belts using transfer learning and Random Forest: copper in the Superior Craton, Quebec, 2024. Ore Geology Reviews. https://doi.org/10.1016/j.oregeorev.2024.105918
- [N11] Domain Adversarial Neural Network for Mapping Mineral Prospectivity, 2024. Mathematical Geosciences. https://doi.org/10.1007/s11004-024-10164-3
- [N12] Sugiyama, Krauledat, Müller, 2007. Covariate Shift Adaptation by Importance Weighted Cross Validation. Journal of Machine Learning Research.
- [N13] Sun, Feng, Saenko, 2016. Return of Frustratingly Easy Domain Adaptation. AAAI. https://doi.org/10.1609/aaai.v30i1.10306
- [N14] An improved logistic regression model based on a spatially weighted technique (ILRBSWT v1.0) and its application to mineral prospectivity mapping, 2018. Geoscientific Model Development. https://doi.org/10.5194/gmd-11-2525-2018

Author names are given only where I am sure of them; the open index did not return them for the others.

---

## Model card: gold prospectivity, Eastern Goldfields, v0.1

**What it is.** A Random Forest that ranks 500 m cells by how closely their geology, structure, magnetics and gravity
resemble places with known gold mines or deposits. Trained by positive-unlabelled bagging.

**What it is for.** Research, and deciding what data to add next.

**What it is not for.** Picking drill targets, valuing ground, estimating resources, or stating a probability of
discovery. Scores are relative ranks.

**Performance.** See `../outputs/reports/validation_report.md`. In short: clearly better than chance; not reliably better than a transparent
geological rule; and on undeveloped deposits far from mines, no better than that rule.

### Known limitations
- **Labels follow past mining.** Most positives are historic workings near outcrop. The model partly learns where
  prospectors looked. Deposits hidden under cover are under-represented.
- **All deposits count the same.** The public extract has no tonnage or grade, so a small shaft equals a major mine.
- **Orogenic type is inferred** from region and commodity. The source does not classify deposits.
- **Mapping follows exploration.** Geological maps are more detailed where companies have worked.
- **Uncertainty** in the map is disagreement between model bags. It does not include label or map error.
- **Not reviewed by an economic geologist.** Required before any field use.

### Data and licences
All model inputs are Creative Commons Attribution 4.0 according to the publishers on 2026-12-29 (Western Australian
Government; Geoscience Australia) and need attribution. The Copernicus DEM, ASTER and weathering layers are not in the
model; their licence terms have not been confirmed here.

---

## Progress

### Done
- Data register with licences, checksummed downloads, cleaning and tests.
- Pilot area chosen on evidence: `data_sources_australia.md`.
- Validated baseline with a locked Laverton test: `../outputs/reports/validation_report.md`, the part "Model card: gold prospectivity, Eastern Goldfields, v0.1" of this document.
- Four more districts and extra layers: plan in `methods.md`, results in `../outputs/reports/more_data_results.md`.
- Independent checks: measured gold, federal expert map, recent drill results, deposit size.
- Ideas for a higher score, with evidence: `methods.md`. Sharper magnetics, deep-crust layers and weighting by deposit size gave no gain.

### Errors found and fixed
- Paged map-service queries returned one extra edge row. Only rows that merely touch the area edge are dropped now.
- The regolith class "modified ground" marks mine pits. It is blanked so it cannot reveal mines.
- 1:100,000 geology follows past discovery. It is left out.
- Some rocks had no class, and some Proterozoic gneiss was tagged as dykes. Fixed with tests.

### Open
- Full state drillhole and assay database: request drafted, to be sent by the owner.
- Image model on map patches: next build.
- Economic geologist's review before any field use.
- Written licence confirmation before commercial use.

### Not in this build
Ranked drill targets, web app, image models, report reading, 3D modelling, paid cloud resources.

### 30 December 2026: rebuild, 22-model comparison, final test, map and app

See the part "Results of the rebuild on this PC (30 December 2026)" at the top of this document. Headline: on two unseen districts the final model scored 46.9% against the geology rule's 50.2% (all known gold, top 10% of land); inside the training region it scored 65.6% against 53.0%.
