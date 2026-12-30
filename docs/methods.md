# Methods: what was tried and why

Research into what improves prospectivity models, how other groups work, what limits the score, and the plans written before each experiment.

Parts of this document:

1. What actually improves prospectivity models
2. How others do this, and copies of their methods
3. Can the score reach 95%? (2026-12-29)
4. Does more data help? Plan, written before any result was seen (2026-12-29)
5. Image model: test plan

---

## What actually improves prospectivity models

Research notes, written 2026-12-29. Nothing was trained for this note.

- Numbers about this project come from the repo's own reports (`../outputs/reports/validation_report.md`, `../outputs/reports/more_data_results.md`, the part "Can the score reach 95%? (2026-12-29)" of this document, `outputs/reports/results_tune.json`).
- Numbers about other studies come from pages I opened. They are listed in section 6, with how much of each I read.
- "Expected gain" is my estimate. It is not a result. Each one has to be measured.

### Short version

1. The scores above 90% that I read came from random splits, from balanced samples with negatives placed away from deposits, or from papers whose abstract does not say how they were tested. Studies that test on blocks of unseen land, with the true share of positives, report numbers like this project's.
2. More tuning will not help. The 18 settings already tried span only 35.3% to 39.7%, and shallow trees win. The ceiling is set by the inputs and the labels, not by the model type.
3. The cheapest likely gain is to blend the geological rule with the model. The rule is better on undeveloped deposits, the model is better on all systems, and the three tree models are near copies of each other.
4. The best chance of new information from data already on disk is structure read from magnetics and gravity at several scales (edges, called "worms"). Mapped faults add nothing today, and the map layer is thin.
5. How unlabelled land is sampled matters more than which positive-unlabelled method is used. A Yilgarn study found the bagging method changes stability, not the average score.
6. An image model is worth finishing only as a blend member. On data of this size, trees usually beat networks.
7. Both locked districts are used up. Before more experiments, the test itself needs strengthening, or new "gains" will be luck.

### 1. Ranked shortlist of experiments

Order is by expected value for the effort. File names are suggestions for the owners of those files. I did not edit them.

| # | Experiment | Expected gain (my estimate) | Leak risk | Effort |
|---|---|---|---|---|
| 1 | Make the test harder to fool | None. Protects every later gain | Lowers it | 1-2 days |
| 2 | Blend rule and model, and make trees respect geology | Undeveloped +2 to +5, all systems -2 to +1 | Low | 0.5-1 day |
| 3 | Edges from magnetics and gravity at several scales | All systems +1 to +4 | Medium | 2-3 days |
| 4 | Sample unlabelled land in layers, tune bag size and count | Inside greenstone +1 to +3, overall 0 to +2 | Low | 1 day |
| 5 | Two stages: a greenstone gate, then a model trained only inside it | Inside greenstone +1 to +4 | Low | 1 day |
| 6 | Geochemistry as local anomaly, with sampling controls | Undeveloped 0 to +3 on top of today's geochemistry | High | 1-2 days |
| 7 | Fault bends, anticline crossings, rock-strength contrast | 0 to +3 | Medium to high | 2 days |
| 8 | Train for the top of the list (ranking loss) | Top 1-5%: 0 to +2. Unknown | Low | 1 day |
| 9 | Finish the image model: pretraining, augmentation, PU loss, blend | Blend 0 to +3. Alone, below trees | High | 4-6 days |
| 10 | Stability, "ground like the training ground?" and target tiers | None in score. Makes output usable | None | 2 days |

Points are top-10% capture. "Undeveloped" means undeveloped deposits away from mines, the group the repo trusts most.

#### 1. Make the test harder to fool (do this first)

- **What.** (a) Choose settings inside each outer fold, on inner blocks, not on the folds that are reported. (b) Repeat the five folds with three to five shifted block origins and with 25, 40 and 60 km blocks, and report the spread. (c) Add "leave one district out" across the five areas. (d) Report PR-AUC and capture inside greenstone beside the headline. (e) Pick a new untouched district now, write it down, and keep it locked.
- **Where.** `src/earthmine/validation/splits.py`: an `origin` shift in `assign_folds`, and a leave-one-area-out iterator. `scripts/train_baselines.py` `tune()`: tune per outer fold. `scripts/train_more_data.py` `cross_validate()`: loop over origins.
- **Why.** Tuning and reporting on the same folds is optimistic (the repo says so itself). A preprint on a public porphyry set found the random-split score was 2.1 to 3.9 times the block score, and that the block score itself moved with the block origin (0.019 to 0.033 for 50 km blocks) [T1]. A Yilgarn nickel study used nested five-fold tests with 50 km blocks set from a variogram [T2]. A Canada-wide study found scores fall step by step from random to block to leave-one-cluster-out tests [T3]. Tuning should use spatial splits too [T4].
- **Sources.** [T1] [T2] [T3] [T4] [T5] [T6] [T7] [T8].

#### 2. Blend the rule with the model, and make the trees respect geology

- **What.** (a) Average the land rank of `geological_score` and the forest, equal parts, fixed in advance. (b) A stacked version: a ridge model on out-of-fold ranks of the rule, forest, XGBoost and LightGBM, fitted on inner spatial folds only. (c) Monotone constraints in the boosted models for features with an agreed direction, such as "score cannot rise as `dist_fault` or `dist_contact` grows".
- **Where.** `src/earthmine/training/models.py`: pass `monotone_constraints` through `make()`, add a small rank-blend helper. `scripts/train_more_data.py`: new recipes.
- **Why.** In test A the rule finds 46.3% of undeveloped deposits and the model 37.8% to 43.6%. On all systems the model leads, 39.7% to 45.3% against 33.8%. The three tree models score 39.9%, 37.2% and 37.4%, so blending them with each other adds little. A blend needs a member of a different kind.
- **Evidence.** Stacking with out-of-fold predictions from spatial folds, with a ridge model because tree outputs are strongly correlated [E1]. An equal-weight blend was best under nested spatial testing in a small study [E2]. In a Canada-wide nickel model, expert weights (AUC 0.843) were only slightly better than random weights (0.809), and data-driven and hybrid models agreed [Y3]. Two industry authors argue for a hybrid of human interpretation and machine analysis [G10]. Monotone constraints are built into both libraries [H4] [H6].
- **Leak risk.** Low if weights are fixed first or learned on inner folds only.

#### 3. Edges from magnetics and gravity at several scales, and complexity measured from them

- **What.** A new feature group `edges`. For each smoothing level already on disk (`tmi_rtp_uc1_2km`, `uc2_4km`, `uc4_8km`, `uc8_12km`, and gravity smoothed at two or three widths): take the size of the horizontal gradient, keep its ridge lines, then per cell compute distance to the nearest edge at each level, edge length within 2.5 km, the number of levels that have an edge within 1 km (edges that persist to coarse levels are long and deep), the spread of edge directions within 2.5 km (bends and crossings), and the count of edge crossings within 2.5 km.
- **Where.** `src/earthmine/features/build.py`: a new `Builder.edges()` beside `extra_geophysics()`. A build script like `scripts/build_idea_features.py`. Register the table in `EXTRA` in `scripts/train_more_data.py`. scipy is enough.
- **Why.** Mapped structure adds nothing today: "core without structure" scores 39.9%, the same as core. The 1:500,000 line layer for the main area holds only 860 lines (683 faults, 59 major faults, 118 fold traces; I counted them in `geological_faults.parquet`). The 1:100,000 maps were dropped because they follow discovery. Edges come from the grids, not from a geologist's map.
- **Evidence.** In the Yilgarn, gravity edges at several scales ("worms") follow the faults that host gold, and long, deep edges carry more gold and work as a first filter under cover [G1]. The method and its use on Western Australian gravity and greenstone magnetics [G6]. Automatic maps of structural complexity from aeromagnetics (crossings, junctions, changes of direction) matched known Yilgarn gold in a first test [G7]. Multi-scale edges and the gravity gradient were among the important layers in a Canada-wide model [Y3].
- **Leak risk.** Medium. Detailed magnetics were flown more closely near known gold (62% against 45%), and pits and tailings dams make magnetic edges. Use only levels smoothed to 1 km or more, and gravity. Keep the "survey spacing only" control. Judge on undeveloped deposits.
- **Honest doubt.** The model already has `pseudogravity_thd`, `grv_hgrad`, tilt and derivative layers, which carry part of this signal.

#### 4. Sample unlabelled land in layers, and tune bag size and count

- **What.** In each bag: (a) draw unlabelled cells in layers, for example half from greenstone and land within 5 km of it, or matched to the rock mix of the positives; (b) tune `ratio` (1, 3, 5, 10) and `bags` (10 to 50) on inner folds; (c) never leave an empty ring around known gold when drawing unlabelled cells, and never drop unlabelled cells because they look like gold; (d) as a control for exploration bias, draw part of the sample from drilled cells with no recorded gold (already in the company-copies plan).
- **Where.** `src/earthmine/training/models.py` `PUBagger.fit`: an optional `strata` array with a share per layer. `scripts/train_baselines.py`: `SPACE` and `tune()`.
- **Why.** Random land is mostly granite and cover, so most of each bag teaches "greenstone or granite", which one rule already does (greenstone alone: 20%). The useful question is inside greenstone, where the models find 19% to 21% and random finds 10%.
- **Evidence.** On the Yilgarn, PU bagging around XGBoost gave the same PR-AUC and ROC-AUC as plain XGBoost (0.194 against 0.195, both 0.911) but far steadier top ranks (median spread 18% against 48% in the top 1%). Its two bagging settings were searched over 10 to 50 and 0.10 to 0.50 [T2]. I read these as the number of bags and the sample share; the page text does not spell the symbols out. A Yilgarn gold study drew background points in layers by rock type, greenstone belt and structure density, and found that larger empty rings around deposits pushed the weights up, so it used none [Y1]. Dropping the unlabelled samples most like deposits raised the metrics in another study, and its authors warn to look at the maps, not only the metrics [D1]. Fifty random negative sets gave fifty different maps; the spread is a measure of risk [P5]. Most PU methods assume the labelled deposits are a random sample of all deposits [P1]. Here they are not: found gold sits near outcrop. Choosing background with the same bias as the labels is a known fix in ecology [P10].
- **Low priority.** Spy and two-step methods, and class-prior methods, for the tree models. One spatial test found a PU network beat two-step PU and a PU forest [P8], but that is a network on image patches, not trees on cells.

#### 5. Two stages: a greenstone gate, then a model trained only inside it

- **What.** Stage 1 keeps cells with greenstone within a fixed distance. Stage 2 trains `PUBagger` only on those cells. The final order is gate first, then the stage 2 score. A variant trains separate stage 2 models for outcrop and for cover, using the regolith layers (idea 6 in the part "Can the score reach 95%? (2026-12-29)" of this document).
- **Where.** `scripts/train_more_data.py`: new recipes and a `domain` mask in `fit()`. No new features.
- **Why.** The same reason as experiment 4, in a stronger form. Prospectivity models are criticised for favouring mature, well-known ground and for inputs that do not describe the search space evenly [G10]. In the Kurnalpi Terrane, outcrop maps and interpreted maps gave different answers [G5].
- **Leak risk.** Low. The gate must be a fixed rule. The cover split must not use the "modified ground" class.

#### 6. Geochemistry as local anomaly, with sampling controls

- **What.** `geochem_features()` now takes a distance-weighted average of log arsenic, antimony, tungsten and bismuth from the eight nearest samples. Add: a local singularity index (how the average changes as the window grows from about 1 km to 8 km), the ratio to a 10-20 km background for the same regolith type, and a combined pathfinder score. Add controls as features and as a "sampling only" recipe: sample count within 5 km and distance to the nearest sample.
- **Where.** `scripts/train_baselines.py` `geochem_features()`, group `geochemistry`. The same code will take the state assay database when it arrives.
- **Why.** Geochemistry is the only addition with a clear gain on undeveloped deposits (+5.7 points, +1.6 to +10.5, four districts), from sparse samples. Smoothing hides weak local anomalies.
- **Evidence.** Window-based local singularity mapping is widely used to pick out geochemical anomalies. For gold, the window shape and sizes matter, and windows stretched along the geological strike fitted deposits better where regional faults control the gold [G8].
- **Leak risk.** High. Sampling is denser near known gold. Keep gold itself out, as now. Always run the sampling-only control.

#### 7. Fault bends, anticline crossings and rock-strength contrast

- **What.** From the 1:500,000 lines and rock map: distance to bends of 10 to 25 degrees along major faults (direction change between the 5 km before and after each point); spread of fault direction within 5 km; distance to anticlines and to anticline-fault crossings (the fold `type` field already separates anticlines, about 60 traces in the main area); distance to a smaller fault that lies within 5 km of a major fault; crossing angle between faults; and a strength contrast (rank rock classes from strong to weak and take the range within 1 km).
- **Where.** `src/earthmine/features/build.py` `Builder.structure()` and `Builder.geology()`.
- **Evidence.** In the Yilgarn, the most gold lies at crossings of major faults with regional anticlines and at fault jogs; the smaller faults beside the big ones are more prospective than the big ones; fault roughness and strong contrasts in rock strength also count [G1]. World-class deposits sit in second-order structures beside jogs of about 10 to 25 degrees in the big faults, with cross faults at about 70 degrees, at tight anticlines, and at granite-greenstone contacts [G2]. Near Kalgoorlie, deposits cluster on small faults over about 10 km beside a jog, not inside it [G3]. In an Archean belt in Canada, high-strain zones, rock contacts and folds were the most important layers [G9].
- **Honest doubt.** The line layer is thin, so these features may also add little. Complexity measured by fractal dimension is disputed: one Yilgarn study tied the largest deposits to steep complexity gradients [G4], a later one found the opposite for gradients and showed the result changes with map scale and with who drew the map [G5]. The repo already has contact density and rock-class count.
- **Leak risk.** Medium to high. Maps are more detailed where mines are. Stay with the 1:500,000 layer.

#### 8. Train for the top of the list

- **What.** New model kinds `xgboost_rank` (`XGBRanker`, `rank:ndcg`, top-k pairs) and `lightgbm_rank` (`lambdarank` or `rank_xendcg`). The query group is a block of training land, or the whole training area; test both. LightGBM's `lambdarank_truncation_level` defaults to 30, which suits web search; set it near 10% of the group size. A simpler variant: stop adding trees when inner-fold capture at 10% stops rising.
- **Where.** `src/earthmine/training/models.py`: `make()` and `PUBagger.fit` (pass the group id, rows sorted by group).
- **Why.** The score counts only the top 10%. The current loss rewards order everywhere. ROC only measures ranking in any case [T11].
- **Evidence.** The library documents [H3] [H6]. I found no published prospectivity study that tests a ranking loss, so the gain is unknown.

#### 9. Finish the image model as a blend member

- **What.** (a) Pretrain by masking on all land (the repo's `MaskedMaps`, 75% hidden), freeze it, train a small head. (b) Augment with flips, small shifts and random channel drop; test with and without 90-degree turns, because gold structures have a preferred direction that turning may erase. (c) Try the non-negative PU loss with an assumed share of hidden gold of 0.01 to 0.05. (d) Blend ranks with the trees, as already planned. (e) Repeat predictions with dropout left on, as an uncertainty measure.
- **Where.** `src/earthmine/training/images.py` (loss and augmentation in `fit`), `src/earthmine/training/copies.py`, `scripts/train_image_model.py`.
- **Evidence for.** Masked pretraining on unlabelled maps, then a small network [D1]; the same idea with light fine-tuning [D3]; a PU network that found 57% of held-out gold occurrences in the top 20% of land in a spatial test in China [P8]; the non-negative PU loss stops flexible networks overfitting [P2]; random-drop augmentation [D7]; dropout-based uncertainty, where data uncertainty mattered more than model uncertainty [D8].
- **Evidence against expecting much.** A Yilgarn gold network reached 79.3% accuracy and a transformer 74.0% [Y2]; the part "How others do this, and copies of their methods" of this document records that the squares were balanced, so 50% is chance. Continent-scale masked infilling of minerals reached a recall of 0.22 on test data [D2]. Random splits overstate network scores by up to 28%, more with few samples [T9]. Trees remain the best choice on table data of about 10,000 samples [D9].
- **Leak risk.** High. Training and test pictures must never overlap (the wide view reaches 4.8 km and the buffer is 10 km, so this holds). Pretraining sees maps of the test land but no labels; say so in the report. The close magnetics show mine sites.
- **Note.** `torch` could not be imported in the project's Python when I checked, although `pyproject.toml` lists it.

#### 10. Stability, "ground like the training ground?" and target tiers

- **What.** `src/earthmine/inference/targets.py` already carries `uncertainty`, `ood_share` and `coverage`. Add: (a) stability, the spread of each cell's rank across bags, and tiers such as "top 1%, 5%, 10% and stable"; (b) an index of how far each cell is from the training cells in feature space, with features weighted by importance and the cut-off taken from cross-validation; (c) a capture-against-area curve from held-out folds to choose the threshold.
- **Evidence.** Tiers from percentile ranks, a 30% limit on relative spread across bootstrap models, and a coverage screen, on the Yilgarn [T2]. The "area of applicability": cross-validation scores hold only for ground similar to the training ground [T13]. Agreement between fold models used to outline targets [T10]. Industry's complaint is that maps favour mature areas and mark too much land as high [G10], so targets should stay small and show their distance from known gold, as the module already does.

### 2. What published studies scored, and how they were tested

| Study | Place, commodity | How it was tested | Reported result |
|---|---|---|---|
| Luo et al. 2026 [Y1] | Yilgarn, gold. Weights of evidence, six layers including potassium and thorium | Spatial blocks, and random split for comparison | Top 5% of land holds 45.4% of held-out points with blocks, 49.3% with a random split |
| Ahn et al. 2026 [T2] | Yilgarn, nickel. 5 km cells, 1.17% positive | Nested five-fold, 50 km blocks | PR-AUC 0.195, ROC-AUC 0.911. Best two zones hold 33% of positive cells with PU bagging, 23% without |
| Wang et al. 2026 [P8] | Qixia, China, gold. PU network | Out-of-fold spatial test | Top 20% of land holds 57.14% of held-out occurrences |
| Li 2026, preprint [T1] | New South Wales, porphyry copper-gold. Forest | Random against 10, 25, 50 km blocks, with a 10 km buffer | PR-AUC 0.078 random; 0.020 to 0.037 with blocks. ROC-AUC 0.964 random; 0.917 with buffer |
| Lawley et al. 2021 [Y3] | Canada, nickel | Trained in the south, tested north of 60 degrees | AUC 0.846 to 0.923. Under 8% of cells hold over 80% of known nickel |
| Opoku and Banahene 2026, preprint [T12] | Western USA and British Columbia, gold | Held-out states and a separate British Columbia test, then nearby mineral records removed | Held-out states AUC 0.890 and 0.926; British Columbia 0.958, falling to 0.739 with a 25 km gap and 0.616 with 50 km |
| Tang et al. 2026 [Y2] | Yilgarn, gold. Image network | The abstract gives accuracy only. The part "How others do this, and copies of their methods" of this document records a 70:30 split of sliding-window squares | 79.3% accuracy (network), 74.0% (transformer) |
| Maepa et al. 2021 [G9] | Swayze belt, Canada, orogenic gold | Ordinary 10-fold | AUC 91% to 94% |
| Wake et al. 2024 [P7] | Lachlan, Australia, nickel-cobalt. PU bagging with synthetic samples | Ordinary 10-fold | Mean accuracy 0.95 to 0.985 |
| Geravandi and Ghezelbash 2026 [E1] | Iran, porphyry copper. Stacking | Spatial block split 70:30. Balanced classes, negatives drawn more than 3,060 m from known occurrences | AUC 0.99. 86.8% of known occurrences in 11.36% of land |
| Zeng et al. 2026 [D3] | Shandong, China, gold-copper. Masked pretraining | Not stated in the abstract | ROC-AUC 0.95, PR-AUC 0.97 |
| Nair et al. 2025 [D2] | USA, many minerals. Masked infilling | Test data at one square mile | Dice 0.31, recall 0.22 |
| This project | Eastern Goldfields; four districts | 40 km blocks, 10 km buffer | Top 10% holds 39.9% to 45.3%; 60% to 66% over four districts. Random split: 67% |

What this shows:

- Where the land is tested in blocks and the true share of positives is kept, PR-AUC is far below 1, and the top 5% to 20% of land holds between a third and two thirds of the held-out sites. This project is in that range.
- A PR-AUC of 0.97 or an accuracy of 95% is a sign that the test set held about as many positives as negatives. With the true share of positives, block-tested studies report PR-AUC of 0.195 at a 1.17% positive rate [T2] and 0.02 to 0.04 at 0.027% [T1].
- These numbers cannot be compared across studies. The land differs, and a craton-wide area full of granite is easier than greenstone belts. The repo's own tests A and B show this: the simple rule rises from 34% to 53%.

### 3. Pitfalls that inflate scores

1. **Random splits of neighbouring cells.** In this repo: 67% against 39.9%. Elsewhere: PR-AUC 2.1 to 3.9 times too high [T1]; AUROC 24% to 30% too high for two model types [T4]; a model that explained over half the variation fell to almost nothing [T6]; networks up to 28% too high [T9]. Block testing is the safer default wherever data are spatially linked [T5].
2. **Overlapping picture patches.** Squares cut with a sliding window and then split share pixels between training and test.
3. **Synthetic or copied positives made before the split.** Oversampling, SMOTE, GANs and augmentation put near-copies of one deposit on both sides. Two studies I read pair synthetic samples with ordinary folds [P7] [E3]. What I read does not say whether the copies were made before or after the split.
4. **Balanced test sets and accuracy.** With 1% positives, "always say no" is 99% accurate. Use capture at fixed land shares and PR-AUC at the true positive rate.
5. **ROC-AUC hides leakage.** In one controlled test, removing the leak cut PR-AUC by half or more while ROC-AUC moved by 0.002 to 0.047 [T1]. ROC measures ranking only and says little about fit [T11]. ROC-AUC above 0.9 appears even under block tests [T1] [T2], so on its own it proves little.
6. **Easy negatives.** Drawing negatives far from deposits, or dropping unlabelled land that looks like deposits, makes the test easier, not the model better [Y1] [D1]. One study with an AUC of 0.99 drew its negatives more than 3 km from known occurrences [E1].
7. **Padding the area with barren land.** Any model looks good if most of the map is granite. In Agnew-Wiluna, greenstone picked at random already finds 59%. Always report the score inside greenstone.
8. **Inputs that follow discovery.** Detailed mapping, drilling, sample density, pits and dumps in surface layers, radiometrics, survey line spacing, tenements, distance to other mineral sites. A model built on nearby mineral records lost most of its skill when records within 50 km of the gold labels were removed [T12]. Mapping detail and interpretation change structural results [G5].
9. **Choosing on the reported folds.** Settings, feature sets, block size and "which recipe won" picked on the same folds. Many recipes compared means the winner is partly luck. Tune inside the training folds [T2] [T4].
10. **One lucky block layout.** Scores move with block origin and size [T1]. Report several layouts and the spread across folds.
11. **Buffers that are too small.** A picture or a smoothing window wider than the buffer leaks. So does a deposit split across folds, or scaling fitted on all land.
12. **Counting a system as found when any one cell is hit.** The repo shows the difference: 51% against 45%. Pick one rule and state it.
13. **Capture counted on training deposits.** "X% of known deposits in Y% of land" is only a test if those deposits were held out.
14. **Block tests can also be too harsh.** Blocks can force a model to predict ground unlike any it trained on [T5]. Matching the test distance to the real prediction distance is one answer [T7] [T8]. Report "new district" and "near known ground" as two separate scores.

### 4. Suggested settings

These ranges are my recommendation. They come from the tuning advice in the sources and from this project's own tuning table. They are not measured results. In the repo's table, all 18 settings fall between 35.3% and 39.7%, random-seed luck is about 0.2 points, and the 95% interval is about 8 points each way, so expect little from tuning.

Each bag holds the positive cells plus `ratio` times as many unlabelled cells, with the two sides weighted equally. Leave `scale_pos_weight` at 1 for that reason.

**PU bagging (all tree models)**

| Setting | Now | Range to try | Note |
|---|---|---|---|
| `ratio` (unlabelled per positive) | 5 | 1, 3, 5, 10 | [T2] searched a bagging setting from 0.10 to 0.50, which I read as the sample share |
| `bags` | 5 to 20, by script | 10 to 50 | [T2] searched 10 to 50. More bags steady the top ranks |
| Unlabelled draw | uniform | uniform, or in layers | Experiment 4 |

**Random forest**

| Setting | Now | Range to try | Note |
|---|---|---|---|
| `n_estimators` per bag | 150 | 150 to 500 | Less-correlated trees need more trees [H1] |
| `max_features` | 0.15 (tuned) | 0.10 to 0.35 | Low values let weaker layers contribute [H1] |
| `min_samples_leaf` | 5 (tuned) | 5 to 60 | Flat in the repo's table |
| `max_samples` (rows per tree) | all | 0.3 to 0.8 | Smaller samples make trees differ more [H1] |
| `max_depth` | none | none, or 12 to 20 | |

**XGBoost**

| Setting | Now | Range to try | Note |
|---|---|---|---|
| `max_depth` | 2 (tuned) | 2 to 4 | Depth 7 was worst in the repo's table |
| `learning_rate` | 0.05 | 0.02 to 0.10 | Lower rate needs more trees [H2] |
| `n_estimators` | 400 | 200 to 800, stopped on an inner spatial fold | |
| `min_child_weight` | 5 | 2 to 30 | It counts weighted rows times p(1-p), so 5 already means 20 or more weighted rows |
| `subsample` | 0.7 | 0.5 to 0.8 | Randomness for robustness [H2] |
| `colsample_bytree` | 0.5 | 0.3 to 0.7 | |
| `reg_lambda` | 5 | 1 to 20 | |
| `gamma`, `reg_alpha` | 0 | 0 to 2 | Searched in [T2] |
| `max_delta_step` | 0 | 0 or 1 | Suggested in [H2] for very uneven classes that are not re-weighted. Bags here are re-weighted, so expect little |
| `monotone_constraints` | none | a few agreed features | Experiment 2 [H4] |

**LightGBM**

| Setting | Now | Range to try | Note |
|---|---|---|---|
| `num_leaves` | 7 (tuned) | 4 to 15 | Main control of complexity; keep below 2^`max_depth` [H5] |
| `max_depth` | none | 3 to 5 | |
| `min_child_samples` | 200 (tuned) | 50 to 400 | The key guard against overfitting in leaf-wise trees [H5] |
| `learning_rate`, `n_estimators` | 0.05, 400 | 0.02 to 0.10, 200 to 800 | Change them together [H5] |
| `colsample_bytree` | 0.5 | 0.3 to 0.7 | |
| `subsample`, `subsample_freq` | 0.7, 1 | 0.5 to 0.8, 1 | |
| `reg_lambda` | 5 | 1 to 20 | |
| `min_split_gain` | 0 | 0 to 1 | [H5] |
| `extra_trees`, `path_smooth` | off, 0 | on or off, 0 to 20 | Listed in [H6] |
| Ranking | none | `lambdarank` or `rank_xendcg`, truncation near 10% of group size | Default truncation is 30 [H6] |

**Small image network (no graphics card, a few thousand positive cells)**

| Setting | Now | Range to try | Note |
|---|---|---|---|
| Picture size | 48 px at 50 m; 64 px at 150 m | 32 to 64 px | The Chinese gold study used an 11 x 11 window [P8] |
| Depth and width | 3 blocks, 16 to 64 filters | 3 to 4 blocks, 16 to 64 filters | Keep it small; labels are few |
| Dropout | 0.3 | 0.3 to 0.5 | Also used for uncertainty [D8] |
| Weight decay | 0.01 | 0.001 to 0.01 | |
| Learning rate | 0.002, one cycle | 0.0003 to 0.002 | |
| Batch | 256 | 128 to 256 | |
| Passes | up to 10 | 10 to 30, stopped on an inner spatial block | |
| Unlabelled per positive | 3 | 1 to 5 | |
| Loss | cross-entropy | also non-negative PU, hidden-gold share 0.01 to 0.05 | [P2]; a loss weight of 0.5 was best in [P8] |
| Augmentation | flips, turns | flips, shifts of 1 to 2 cells, channel drop 10% to 20%; test without turns | [D7] |
| Pretraining | none | 75% of squares hidden, about 30 passes | Converged within 30 passes in [D1] |
| Members per fold | 3 | 3 to 5 | |

The network rows without a source are ordinary practice for small networks and are my judgement.

### 5. Notes by topic

- **Positive-unlabelled learning.** Three families: two-step (find reliable negatives, then train), biased learning (treat unlabelled as noisy negatives), and methods that use the share of hidden positives [P1]. Bagging over random unlabelled samples is simple and performs at least as well as older methods [P3], and is the common choice in studies of Australian ground [P6] [P7] [T2]. In prospectivity work it gave stable maps across ten unlabelled sets and beat a one-class method, a neural network and logistic regression [P4]. A weighted PU method with a naive Bayes model beat a semi-supervised forest in one district [P9]. The non-negative loss is for flexible networks [P2] [P8]. The one honest Yilgarn comparison found no gain in average score from PU bagging, only in stability [T2].
- **Choosing negatives.** Random negatives are a source of uncertainty, so average over many draws [P5]. Layered draws and no exclusion ring [Y1]. Do not filter by similarity to deposits [D1]. Background with the same bias as the labels [P10].
- **Spatial testing.** See section 3. This project's 40 km blocks and 10 km buffer, set from its own autocorrelation check, match current practice (50 km blocks set from a variogram in [T2]; variogram-based blocks in [T10]).
- **Features for orogenic gold.** Geometry beats presence: jogs, bends, crossings with anticlines, second-order faults, strength contrast, granite-greenstone contacts [G1] [G2] [G3]. For tree models, turning a distance into a decay curve changes nothing, because trees only use the order of values. Decay curves matter for the rule and for networks [P8]. Multi-scale edges are the main untested idea here [G1] [G6] [G7].
- **Networks, graphs, transformers, self-supervision.** Graph models carry neighbour links and are not tied to a pixel grid [D5]; self-supervised graph learning for few labels [D4]; geology written into the loss [D6]; masked pretraining [D1] [D3] [D2]. Most of these report scores without a spatial test I could confirm, so treat their margins with care.
- **Ensembles.** Use out-of-fold predictions from spatial folds; a simple linear combiner; add members that differ in kind [E1] [E2]. Under scarce labels, stable and well-calibrated beats a slightly higher AUC [E3].
- **Uncertainty.** Spread across bags (already in the repo), across random negative sets [P5], across bootstrap models with a relative-spread limit [T2], dropout repeats [D8], and distance from the training data [T13]. They measure different things. Only [D8] tries to cover errors in the map layers, by simulating them. None covers label error.
- **Targets.** Percentile tiers, not fixed probabilities, because scores are not probabilities [T2]. Connected groups of top cells, as `targets.py` does. Keep them small and show distance to known gold [G10].

### 6. Sources

How each was read: **full** = the article page with its text; **abstract** = the article page, abstract only; **index** = the abstract as held in an open index record, because the publisher's page refused an automated reader or was not tried. Index links are `https://api.openalex.org/works/https://doi.org/<DOI>` (OpenAlex) or `https://api.semanticscholar.org/graph/v1/paper/DOI:<DOI>` (Semantic Scholar). Preprints are marked; they have not been peer reviewed.

**Testing and leakage**
- [T1] Hu Li, 2026. Spatial Leakage Inflates Mineral Prospectivity Scores: A Controlled Comparison of Random and Spatial Cross-Validation on a Public Porphyry Benchmark. EarthArXiv preprint. https://eartharxiv.org/repository/view/16603/ (abstract)
- [T2] Ahn, Jo, Kwon, Park, 2026. Uncertainty-Aware Mineral Prospectivity Mapping with Positive-Unlabeled Learning and Conformal Calibration: Ni Mineralization in the Yilgarn Craton. Natural Resources Research. https://link.springer.com/article/10.1007/s11053-026-10778-w (full; I read the abstract and the methods passages on tuning, bagging and zones)
- [T3] Oh, Bang, Kim, 2026. Validation design and cross-cluster transferability in machine learning-based prospectivity mapping of magmatic Ni sulphide systems. Ore Geology Reviews. https://doi.org/10.1016/j.oregeorev.2026.107313 (index, OpenAlex)
- [T4] Schratz, Muenchow, Iturritxa, Richter, Brenning, 2018. Performance evaluation and hyperparameter tuning of statistical and machine-learning models using spatial data. https://arxiv.org/abs/1803.11266 (abstract)
- [T5] Roberts and others, 2017. Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. Ecography. https://doi.org/10.1111/ecog.02881 (index, OpenAlex; the publisher page refused)
- [T6] Ploton and others, 2020. Spatial validation reveals poor predictive performance of large-scale ecological mapping models. Nature Communications. https://www.nature.com/articles/s41467-020-18321-y (abstract)
- [T7] Linnenbrink, Milà, Ludwig, Meyer, 2024. kNNDM CV: k-fold nearest-neighbour distance matching cross-validation for map accuracy estimation. Geoscientific Model Development. https://gmd.copernicus.org/articles/17/5897/2024/ (abstract)
- [T8] Milà, Mateu, Pebesma, Meyer, 2022. Nearest neighbour distance matching Leave-One-Out Cross-Validation for map validation. Methods in Ecology and Evolution. https://doi.org/10.1111/2041-210X.13851 (index, OpenAlex)
- [T9] Kattenborn and others, 2022. Spatially autocorrelated training and validation samples inflate performance assessment of convolutional neural networks. ISPRS Open Journal of Photogrammetry and Remote Sensing. https://doi.org/10.1016/j.ophoto.2022.100018 (index, OpenAlex)
- [T10] Niiboi, 2026. Variogram-based spatial blocking and out-of-fold models prospectivity ensembling. Ore Geology Reviews. https://doi.org/10.1016/j.oregeorev.2026.107734 (index, OpenAlex)
- [T11] Baddeley, Rubak, Rakshit, Nair, 2025. ROC Curves for Spatial Point Patterns and Presence-Absence Data. https://arxiv.org/abs/2506.03414 (abstract)
- [T12] Opoku and Banahene, 2026. Scale-Aware Uncertainty-Aware Machine Learning for Gold Prospectivity Mapping: Evidence-Range Audits for Exploration Targeting. EarthArXiv preprint. https://doi.org/10.31223/x5dj45 (index, OpenAlex)
- [T13] Meyer and Pebesma, 2021. Predicting into unknown space? Estimating the area of applicability of spatial prediction models. Methods in Ecology and Evolution. https://doi.org/10.1111/2041-210X.13650 (index, OpenAlex; the publisher page refused)

**Positive-unlabelled learning and negatives**
- [P1] Bekker and Davis, 2020. Learning from positive and unlabeled data: a survey. https://arxiv.org/abs/1811.04820 (full; abstract and the sections on assumptions and method families)
- [P2] Kiryo, Niu, du Plessis, Sugiyama, 2017. Positive-Unlabeled Learning with Non-Negative Risk Estimator. https://arxiv.org/abs/1703.00593 (abstract)
- [P3] Mordelet and Vert, 2010. A bagging SVM to learn from positive and unlabeled examples. https://arxiv.org/abs/1010.0772 (abstract)
- [P4] Xiong and Zuo, 2021. A positive and unlabeled learning algorithm for mineral prospectivity mapping. Computers and Geosciences. https://doi.org/10.1016/j.cageo.2020.104667 (index, Semantic Scholar)
- [P5] Zuo and Wang, 2020. Effects of Random Negative Training Samples on Mineral Prospectivity Mapping. Natural Resources Research. https://link.springer.com/article/10.1007/s11053-020-09668-6 (abstract)
- [P6] Farahbakhsh, Maughan, Müller, 2023. Prospectivity modelling of critical mineral deposits using a generative adversarial network with oversampling and positive-unlabelled bagging. Ore Geology Reviews. https://doi.org/10.1016/j.oregeorev.2023.105665 (index, OpenAlex; the publisher page refused)
- [P7] Wake, Farahbakhsh, Müller, 2024. Lateritic Ni-Co Prospectivity Modeling in Eastern Australia Using an Enhanced Generative Adversarial Network and Positive-Unlabeled Bagging. Natural Resources Research. https://link.springer.com/article/10.1007/s11053-024-10423-4 (full; abstract and the validation passages)
- [P8] Wang and others, 2026. Mineral prospectivity mapping using adaptive non-negative positive-unlabeled learning and multi-source geoscientific data. Ore Geology Reviews. https://doi.org/10.1016/j.oregeorev.2026.107571 (index, OpenAlex)
- [P9] Hajihosseinlou, Maghsoudi, Ghezelbash, 2025. A semi-supervised approach for mineral prospectivity mapping via weighted positive-unlabeled learning and tree-structured parzen estimator for hyperparameter optimization. Ore Geology Reviews. https://doi.org/10.1016/j.oregeorev.2025.106783 (index, OpenAlex)
- [P10] Phillips and others, 2009. Sample selection bias and presence-only distribution models: implications for background and pseudo-absence data. Ecological Applications. https://doi.org/10.1890/07-2153.1 (index, OpenAlex)

**Geology and features**
- [G1] Bierlein, Murphy, Weinberg, Lees, 2006. Distribution of orogenic gold deposits in relation to fault zones and gravity gradients: targeting tools applied to the Eastern Goldfields, Yilgarn Craton, Western Australia. Mineralium Deposita. https://link.springer.com/article/10.1007/s00126-005-0044-4 (abstract)
- [G2] Groves, Santosh, Goldfarb, Zhang, 2018. Structural geometry of orogenic gold deposits: Implications for exploration of world-class and giant deposits. Geoscience Frontiers. https://doi.org/10.1016/j.gsf.2018.01.006 (index, OpenAlex)
- [G3] Micklethwaite and Cox, 2004. Fault-segment rupture, aftershock-zone fluid flow, and mineralization. Geology. https://doi.org/10.1130/g20559.1 (index, OpenAlex)
- [G4] Hodkiewicz, Weinberg, Gardoll, Groves, 2005. Complexity gradients in the Yilgarn Craton: fundamental controls on crustal-scale fluid flow and the formation of world-class orogenic-gold deposits. Australian Journal of Earth Sciences. https://doi.org/10.1080/08120090500304257 (index, OpenAlex; the publisher page refused)
- [G5] Ford and McCuaig, 2010. The effect of map scale on geological complexity for computer-aided exploration targeting. Ore Geology Reviews. https://doi.org/10.1016/j.oregeorev.2010.03.008 (index, OpenAlex)
- [G6] Archibald, Gow, Boschetti, 1999. Multiscale edge analysis of potential field data. Exploration Geophysics. https://doi.org/10.1071/eg999038 (index, OpenAlex)
- [G7] Holden, Kovesi, Dentith, Wedge, Wong, Fu, 2010. Detection of regions of structural complexity within aeromagnetic data using image analysis. IVCNZ conference. https://doi.org/10.1109/ivcnz.2010.6148856 (index, OpenAlex)
- [G8] Xu, Hu, Carranza, Wang, 2020. Multi-parameter Analysis of Local Singularity Mapping and Its Application to Identify Geochemical Anomalies in the Xishan Gold Deposit, North China. Natural Resources Research. https://link.springer.com/article/10.1007/s11053-020-09669-5 (abstract)
- [G9] Maepa, Smith, Tessema, 2021. Support vector machine and artificial neural network modelling of orogenic gold prospectivity mapping in the Swayze greenstone belt, Ontario, Canada. Ore Geology Reviews. https://doi.org/10.1016/j.oregeorev.2020.103968 (index, Semantic Scholar)
- [G10] Hronsky and Kreuzer, 2019. Applying spatial prospectivity mapping to exploration targeting: Fundamental practical issues and suggested solutions for the future. Ore Geology Reviews. https://doi.org/10.1016/j.oregeorev.2019.03.016 (index, Semantic Scholar)

**Yilgarn and other case studies**
- [Y1] Luo, Zou, Wang, Song, Tang, 2026. Stratified Monte Carlo Sampled Weights-of-Evidence for Gold Prospectivity Mapping in the Yilgarn Craton, Western Australia. Minerals. https://doi.org/10.3390/min16060629 (index, OpenAlex; the publisher page refused)
- [Y2] Tang, Zou, Wang, Wilde, Song, Luo, 2026. CNN and Transformer-Based Mineral Prospectivity Mapping for Gold Exploration in the Sandstone Greenstone Belt, Yilgarn Craton, Western Australia. Minerals. https://doi.org/10.3390/min16060627 (index, OpenAlex; the publisher page refused)
- [Y3] Lawley and others, 2021. Prospectivity modelling of Canadian magmatic Ni (±Cu ± Co ± PGE) sulphide mineral systems. Ore Geology Reviews. https://doi.org/10.1016/j.oregeorev.2021.103985 (index, OpenAlex)
- [Y4] McMillan, Fohring, Haber, Granek, 2019. Orogenic gold prospectivity mapping using machine learning. ASEG Extended Abstracts. https://doi.org/10.1080/22020586.2019.12073020 (index, OpenAlex). A network for orogenic gold in Arctic Canada, checked against drill assays in a separate nearby area. The summary gives no numbers.

**Networks, self-supervision, ensembles**
- [D1] Daruna, Zadorozhnyy, Lukoczki, Chiu, 2024. GFM4MPM: Towards Geospatial Foundation Models for Mineral Prospectivity Mapping. https://arxiv.org/abs/2406.12756 (full; abstract and the passages on masking and negative filtering)
- [D2] Nair, Coleman, Wang, Olivetti, 2025. Masked Mineral Modeling: Continent-Scale Mineral Prospecting via Geospatial Infilling. https://arxiv.org/abs/2511.09722 (abstract)
- [D3] Zeng and others, 2026. A Self-Supervised Learning Framework Integrating Masked Autoencoders and Low-Rank Adaptation for Mineral Prospectivity Mapping in Western Shandong Province. Mathematical Geosciences. https://link.springer.com/article/10.1007/s11004-026-10345-2 (abstract)
- [D4] Meng and Zuo, 2025. Self-Supervised Graph Contrastive Learning for Mineral Prospectivity Mapping. Mathematical Geosciences. https://link.springer.com/article/10.1007/s11004-025-10191-8 (abstract)
- [D5] Zuo and Xu, 2022. Graph Deep Learning Model for Mapping Mineral Prospectivity. Mathematical Geosciences. https://link.springer.com/article/10.1007/s11004-022-10015-z (abstract)
- [D6] Yang and Zuo, 2024. Geologically Constrained Convolutional Neural Network for Mineral Prospectivity Mapping. Mathematical Geosciences. https://link.springer.com/article/10.1007/s11004-024-10141-w (abstract)
- [D7] Li, Zuo, Xiong, Peng, 2020. Random-Drop Data Augmentation of Deep Convolutional Neural Network for Mineral Prospectivity Mapping. Natural Resources Research. https://link.springer.com/article/10.1007/s11053-020-09742-z (abstract)
- [D8] Wang and Zuo, 2026. Uncertainty quantification of deep learning model for mineral prospectivity mapping. EGUsphere preprint. https://egusphere.copernicus.org/preprints/2026/egusphere-2026-1293/ (abstract)
- [D9] Grinsztajn, Oyallon, Varoquaux, 2022. Why do tree-based models still outperform deep learning on tabular data? https://arxiv.org/abs/2207.08815 (abstract)
- [E1] Geravandi and Ghezelbash, 2026. A Multi-Level Stacking Ensemble Architecture: Advantages of Random Forest, Extreme Gradient Boosting, and Light Gradient Boosting Machine for Porphyry-Related Al-Based Mineral Prospectivity Mapping (title as printed on the page). Natural Resources Research. https://link.springer.com/article/10.1007/s11053-026-10763-3 (full; abstract and the stacking passages)
- [E2] Wang, Qian, Zhang, Zhou and others, 2026. Mineral Prospectivity Mapping of Weathering-Crust-Type Ilmenite Placer Deposits Using Nested Spatial Cross-Validation and Explainable Ensemble Learning. Minerals. https://doi.org/10.3390/min16090949 (index, OpenAlex)
- [E3] Amirajlo, Hassani, Pour, Habibkhah, 2026. Ensemble machine learning strategies for mineral prospectivity mapping under data scarcity. Scientific Reports. https://doi.org/10.1038/s41598-026-40125-1 (index, OpenAlex)

**Settings**
- [H1] Probst, Wright, Boulesteix, 2018. Hyperparameters and Tuning Strategies for Random Forest. https://arxiv.org/abs/1804.03515 (full; abstract and the passages on features per split, sample size and tree count)
- [H2] XGBoost documentation, Notes on Parameter Tuning. https://xgboost.readthedocs.io/en/stable/tutorials/param_tuning.html
- [H3] XGBoost documentation, Learning to Rank. https://xgboost.readthedocs.io/en/stable/tutorials/learning_to_rank.html
- [H4] XGBoost documentation, Monotonic Constraints. https://xgboost.readthedocs.io/en/stable/tutorials/monotonic.html
- [H5] LightGBM documentation, Parameters Tuning. https://lightgbm.readthedocs.io/en/latest/Parameters-Tuning.html
- [H6] LightGBM documentation, Parameters. https://lightgbm.readthedocs.io/en/latest/Parameters.html

### 7. Looked for but not opened

Nothing above relies on these. They are leads for a person with library access. Titles of the first five were confirmed in the Crossref index; I could not read their text.

- Holden and others, 2012, the journal version of [G7] (Ore Geology Reviews).
- Czarnota, Blewett, Goscombe, 2010, district-scale gold targeting in the eastern Yilgarn (Precambrian Research).
- Cheng, 2007 and 2012, the original singularity-mapping papers.
- Yousefi and Carranza, 2015, the prediction-area plot.
- Wadoux and others, 2021, an argument that block testing is the wrong tool for map accuracy.
- The Geological Survey of Western Australia's gold targeting atlas for the Yilgarn. I recall that it exists but did not find or open it, so treat this as unconfirmed.
- I found no published prospectivity study that uses a ranking loss.

---

## How others do this, and copies of their methods

Research and test plan, written on 2026-12-29 before any copy was trained. Results are added below the plan.

### What they say, and what can be checked
| Who | How it works, from their own words where possible | Claimed result | What I could check |
|---|---|---|---|
| **SensOre** (WA gold; method "DPT") | Grid of 80 m cells. In one 2024 project: 1,440,000 cells and 1,618 variables, cut to 112 for the prediction. Predicts gold systems of 100,000 oz to 1 million oz. Its input included the client's own 17,000 m of diamond drilling, 43,000 m of aircore drilling and 15,000 soil samples | 40 targets, cut to 12. "Many" matched prospects the client already had | Read in the client's stock exchange report. The model type is not given. No hidden-deposit test is given |
| **KoBold Metals** (copper, nickel, lithium) | Papers written with Stanford: keep several competing geological ideas, choose the next drill hole that reduces uncertainty most, and detect early when all the ideas are wrong | Helped the fast appraisal of a very rich copper deposit in Zambia in 2023 | Read in the paper. In the published test, about 9 holes did the work of 35 on a regular grid. That test uses made-up geology, and the deposit was already known when KoBold joined |
| **Earth AI** | Learns from successful and failed drill holes in Australian public records, then drills its targets with its own rigs | 75% success | Search summaries only. Said to rest on the first four drilling attempts. No method published that I found |
| **VerAI** | Looks for patterns directly in magnetic, gravity and electrical survey signals under cover | "Two orders of magnitude" better success | Search summaries only; its site refused the connection. No test found |
| **University of Queensland and Curtin, 2026** (Yilgarn gold) | Small image network on 28 x 28 pixel squares, 7 map layers, equal numbers of gold and barren squares | 79.3% accuracy | Read in full. Squares were cut with a sliding window and then split 70:30. The paper does not describe keeping neighbouring squares together |
| **GFM4MPM, 2024** (lead-zinc) | Network first learns from unlabelled maps by filling in hidden squares (75% hidden), then a small network learns the deposits. Land that looks most like known deposits is not used as "barren" | Best of six methods on most scores | Read in full. Boosted trees were close behind on one deposit type. The split is 80:10:10 and no distance rule is described |

### Copies to test
Same four districts, folds, 40 km blocks and 10 km buffer as test B. Reference: the existing model, step "5 everything".

| Copy | What is copied | What had to change |
|---|---|---|
| **Yilgarn image network** | Two-layer network, 28 x 28 pixels at 5 m, equal gold and barren squares, 9 shifted squares per gold site | 6 layers. Radiometrics are left out: they show pits, and are only prepared for one district. Rock weights are learned from training land only |
| **SensOre-style** | Hundreds of variables at many distances, best 112 kept, chosen on training land only | Their model type is private, so the existing forest is used. 500 m cells. No company drilling |
| **Map pretraining** | Learn from unlabelled maps with 75% hidden, then a small network. The 10% of land most like known gold is not used as barren | A smaller network, because there is no graphics card. It sees maps of the test land, but never its gold |
| **Earth AI-style barren land** | Learns from failed drilling as well as finds. Half of the "no gold" examples come from cells with 3 or more gold drill holes and no recorded gold within 1 km | Hole locations only, without assays, and only for the Eastern Goldfields. Drilling is never a map layer in the model |
| **KoBold-style replay** | Check land in five rounds of 2%, learn from each round, and choose again | Known gold stands in for drilling. A "miss" only means no recorded gold |

### Scoring, fixed in advance
1. The first four copies are scored alone and as an equal-part blend with the reference, as for the image model.
2. **All together:** equal-part average rank of the reference, image model, SensOre-style and map pretraining.
3. A copy counts as useful if its blend beats the reference with an interval above zero on all systems or on undeveloped deposits, and loses no more than 1 point on the other. Several are tried at once, so one narrow win could be luck.
4. The Yilgarn image network is also scored the way its paper did, to show how much the test method changes the number.
5. The replay is scored on the share of gold systems reached at least once after checking 10% of land. The comparison is the same model without updating. A third version spends one fifth of each round on the most uncertain land.
6. Both locked districts are used up. Any win is a lead that needs a new district.

---

## Can the score reach 95%? (2026-12-29)

### Which 95%?
| Meaning | Today | Verdict |
|---|---|---|
| Share of land labelled correctly | 99.1% by always answering "no gold" | Useless as a goal |
| Known gold kept while ruling out land | 95% kept, with 53% of the land ruled out | Already possible in the test area |
| Known gold systems found in the top 10% of land | About 45% | 95% is not in reach with maps alone |

Counting a system as found when any of its cells is in the top 10% gives 51%. The main score (45%) counts each system by the share of its cells found.

### What holds the score back
| Check | Result | What it means |
|---|---|---|
| Fewer known gold sites in training | 10% of them: 32.5. 25%: 38.1. 50%: 38.1. All: 39.0 | More sites of the same kind add little |
| Letting the model train on neighbours of the test cells (cheating) | 67% | Even with a leak, today's inputs do not reach 95% |
| Deposits over 20 t of gold | 7 of 21 found, against 55% for all sizes | The model is not better at big deposits. The simple rule finds 10 of 21 |
| Sites over 1 km from any recorded gold deposit, with drill results since 2001 | 21% of 24 sites, random is 10% | Weak and uncertain where it matters most |

### Ideas, in the order worth trying
| # | Idea | Why it could help | Test | Status |
|---|---|---|---|---|
| 1 | Chemistry is the missing evidence | Magnetics and gravity show where gold could form. Gold, arsenic and tungsten in soil and drill samples show where fluids passed | Full state assay database, with sampling effort as a control | Needs an email request to the department |
| 2 | The grids are too blurry | Gold sits in structures tens of metres wide. Cells are 500 m | 40 m magnetics, with line spacing as a control | **Tested, no gain.** 44.6% against 45.3% on all systems, 41.3% against 43.6% on undeveloped. Averages over 500 m cells may waste the detail: see idea 5 |
| 3 | The labels mix different things | Small workings and giant deposits are taught as equals | Weight sites by tonnes of gold | **Tested, no gain.** 45.0% on all systems, 38.8% on undeveloped |
| 4 | Deep controls are missing | Large camps follow old crust edges and thick greenstone | Crust age and greenstone depth | **Tested, no gain.** 44.6% on all systems, 38.8% on undeveloped, which is worse |
| 5 | Cell averages lose shape | Bends, crossings and pinch-outs matter, and averages erase them | Image model on map patches | Next build |
| 6 | One model for all ground hides differences | Gold under cover looks unlike gold in outcrop | Separate scores by cover and rock type | Not started |
| 7 | Some "misses" may be real prospects | Unlabelled land can hold gold nobody has found | Field sampling chosen before looking at results | Needs fieldwork |

### What the first round showed
Ideas 2, 3 and 4 were tested on the original Eastern Goldfields folds, separately and together. None helped (`results_more_data_ideas.json`). More map layers of the same kind have stopped adding information. Chemistry is different: it is the only addition with a clear gain on undeveloped deposits across the four districts (+5.7 points, +1.6 to +10.5), and that used only sparse government samples. That puts idea 1 first, then idea 5.

### A warning about 95% claims
A score that high in this field usually comes from testing next to the training sites, using signs of mining, or counting empty land. This project blocks all three. If one of the ideas above suddenly gives 95%, the first step is to look for a leak.

### Better goals
1. Keep 95% of known gold while ruling out 70% of the land. Today: 53%.
2. Find 60% of undeveloped deposits in the top 10% of land. Today: about 44%.
3. Beat the simple geological rule on undeveloped deposits by a clear margin. Today: no difference shown.
4. Show higher measured gold in new samples at high-scoring sites than at matched random sites.

---

## Does more data help? Plan, written before any result was seen (2026-12-29)

**Question.** Does each kind of extra public data improve the ranking of gold systems the model has not seen, and does adding everything help?

**Fixed throughout.** Random Forest with the settings already chosen (`min_samples_leaf` 5, `max_features` 0.15), 10 bags, the same folds, the same 10 km buffer. No retuning.

**Two scores for every step** (share of systems captured in the top 10% of land):
1. All gold systems.
2. Undeveloped deposits more than 1 km from any mine. This is closest to the real task, because nothing there has been dug up.

### Steps, added one after another
| Step | Added |
|---|---|
| 0 | Core model: 1:500k geology and structure, magnetics, gravity |
| 1 | New maps: regolith (cover), dyke suites, major crustal boundaries |
| 2 | Ten further magnetic and gravity enhancements |
| 3 | New territory as training rows: Norseman, Southern Cross, Murchison |
| 4 | Better labels: deposits, pits, shafts, stopes and declines count three times as much as other sites |
| 5 | Everything above plus GSWA geochemistry |

Each addition is also tested alone on the core model. The core model is repeated with another random seed to show how much a score moves by luck.

### Tests
- **A. Original folds.** Eastern Goldfields development area, directly comparable with earlier results. Few undeveloped systems, so wide intervals.
- **B. Wide folds.** 40 km blocks across all four training districts. More undeveloped systems, so a sharper test.
- **C. Locked district.** Agnew-Wiluna, chosen before any model saw the new data. Used once, for three things only: the geological rule, the core model trained on the Eastern Goldfields, and the final recipe.

**Choosing the final recipe.** From test B: the best score on undeveloped deposits, provided the all-systems score is no more than 1 point below the core model. Within 1 point, the recipe with fewer additions wins.

### Precautions
- The regolith map has a class "modified ground" (pits, tailings, stockpiles). It is blanked and filled from its surroundings, because it would point at known mines.
- Surface imagery, terrain and radiometrics stay out: earlier checks showed they detect mines, not undeveloped gold.
- Training rows are at least 10 km from every test cell and from both locked districts (Laverton, Agnew-Wiluna).
- The detailed 1:100,000 geology stays out. It covers 40% of the land but 57% of the known gold cells, because detailed mapping followed discovery. Its outline alone would leak the answer.
- Discovery hints in drilling, tenements and distance to mines stay out, as before.

### Added later
Granite types (mafic granite, syenite) were found while test B was running and after test A had been seen. They are tested on the wide folds as an exploratory extra. They cannot enter the final recipe, which stays bound to the original rule.

---

## Image model: test plan

Written on 2026-12-29 before any image model was trained.

### Question
The current model sees one average per 500 m cell. Does a model that sees the shapes around each cell find more of the hidden gold?

### What the model sees
| View | Size | Detail | Layers |
|---|---|---|---|
| Close | 2.4 km square | 50 m | Two magnetic layers from the 40 m grids |
| Wide | 9.6 km square | 150 m | Magnetics, gravity, nine rock types, faults, major faults, folds, dykes |

Not used: satellite and terrain layers, regolith, geochemistry, drilling, tenements, mines, map position. The close view is evened out for local strength, because companies flew more closely near known gold.

### Training
- Same four districts, folds, 40 km blocks and 10 km buffer as test B. A wide view reaches 4.8 km from its centre, so training and test views never overlap.
- Unlabelled land is sampled at random and treated as "mostly no gold", as before. Every gold system counts equally, whatever its size on the map.
- Views are flipped and rotated at random.
- Three networks per fold, each with its own sample. Training length is set on blocks held out inside the training land, never on the test fold.
- Network design is fixed now. Only its speed settings may change before the full run.

### Comparisons fixed in advance
| Name | What it is |
|---|---|
| Reference | Existing model, step "5 everything" |
| Image | Image model alone |
| Blend | Average rank of image and reference, equal parts |

The image model counts as useful if the blend beats the reference with an interval above zero on all systems or on undeveloped deposits, and loses no more than 1 point on the other.

### Controls
1. **Scrambled labels:** should score about the same as random land.
2. **Wide view only:** shows whether the sharp magnetics add anything.
3. **Mine traces:** metal sheds and pits can disturb magnetics. If the gain appears only at sites with a mine within 1 km, it is a warning sign, not a success.

### Seen in the layers before training
The close magnetics show straight-edged shapes beside the Kalgoorlie mines that look like tailings dams. A network could learn to spot them. So a gain on all systems alone is weak evidence, and the undeveloped deposits, more than 1 km from any mine, are the result to trust.

### Limit
Both locked districts have been used. A good result here is a lead that still needs a new untouched district.
