# Italy gold: data, models and predictions

Date: 2026-12-30, third run (every downloaded map used). All numbers come from
`outputs/reports/results_italy.json`. Earlier runs are kept as `results_italy_v1_map1m.json` (coarse map only) and
`results_italy_v2_national100k.json` (national maps).

## 1. Short answer

- Every open Italian map I downloaded is now used, not only Sardinia: Sardinia 1:25,000, Tuscany 1:10,000,
  the national 1:500,000 map and 86,000 bedding measurements. Mines, non-gold showings and drill sites go into
  a separate model (section 4b).
- The gain from the extra maps is **small**. They improved the average rank of hidden sites in Tuscany and volcanic
  Sardinia, and slightly in the Alps. They did not clearly raise the share found in the best 10% of ground, except perhaps in
  the Alps, and they did not help in basement Sardinia. The main limit is probably the small number of known gold sites.
- The models are better than chance but still weak. Chance is 10%; the Australian model reached 66%.
- In the unseen Alps district the new model did **worse** than the simple geology rule (2 of 23 against 5 of 23).

| Area | Simple rule | Before (national maps) | Now (best of all) | Chance check | Unseen district, now |
|---|---|---|---|---|---|
| Western Alps veins | 11% | 20% | **26%** (26 of 98) | 12% | 2 of 23 |
| Sardinia, volcanic rocks | 25% | 25% | **42%** (5 of 12) | 10% | 0 of 3 |
| Sardinia, old basement | 32% | 45% | **45%** (9 of 19), new maps not used | 7% | 2 of 4 |
| Southern Tuscany (antimony stand-ins) | 16% | 35% | **34%** | 8% | 6 of 9 |

The percentages are the share of hidden gold systems found in the best 10% of ground, in cross-validation. "Before"
in Tuscany is the best national-map model on the new Tuscany-only area, so that the two numbers compare like with like.
Italy still has one model per district type; the rest of the country is "not assessed".

## 2. What data exists for Italy

Seven research agents searched in parallel (national geology, gold labels, geophysics and satellite,
geochemistry, regional portals north and south, gold geology and study design). Their full reports with every
link and licence are in `docs/data_sources_italy.md`.

| Data type | What is open | Used in the model |
|---|---|---|
| Geological map | National 1:100,000 (285,461 rock polygons, CC BY 4.0), national 1:1,000,000 and 1:500,000, Sardinia 1:25,000, Tuscany 1:10,000, Lazio 1:25,000, Piemonte 1:250,000, partial national 1:50,000 | 1:100,000, 1:500,000, 1:1,000,000, Sardinia 1:25,000 and Tuscany 1:10,000 used. The others were not downloaded |
| Bedding | 86,000 measured bed directions on the 1:100,000 map | Used |
| Faults | 66,327 lines at 1:100,000, 7,072 at 1:1,000,000, 3,929 active faults (ITHACA) | All three used |
| Gold mines and showings | GeMMA mine register (53 gold mines), 2006 mine census, 1973 ore bodies (7), Sardinia metallogenic map (50), state exploration archive RIMIN (about 590 gold rows), Tuscany mineral database | All used as labels |
| Drilling and assays | 8,185 drill collar points in RIMIN, with no assays | Only in the separate all-evidence model |
| Magnetics | Only the global EMAG2 grid (one value per about 3 km) | Used as regional context |
| Gravity | Pan-Alpine grid (one value per about 4 km, north of 41 N only) | Used in the Alps and Tuscany |
| Radiometrics | None found | - |
| Geochemistry | 118 national soil samples with gold (GEMAS); regional stream sediments in Tuscany (no gold) and Liguria | Not used: too sparse |
| Elevation | Copernicus 30 m; TINITALY 10 m (10.6 GB) | Copernicus used |
| Satellite | Sentinel-2, Landsat and ASTER open without login | Not used: most gold ground is forest or snow |
| Hot springs | 241 hydrothermal springs | Used |

Downloaded: 5.2 GB in `D:\earthmine_data\raw\italy`, 173 files recorded with checksums in
`data/metadata/manifest_italy.jsonl`. Each dataset and its licence is in `configs/datasets_italy.yaml`
(11 with a clear open licence, 6 with no licence stated).

Not obtained, and why:
- ISPRA's digital gravity data at 1:250,000: the download link is dead. It would need a request to ISPRA.
- Mindat mineral localities: needs an account and an API key.
- The old ISPRA server (`sgi2`) has a broken certificate. The same data was taken from the newer servers.

## 3. Gold labels

781 gold rows were collected. Rows closer than 1 km are merged into one "system".

| Group | Rows | Use |
|---|---|---|
| Western Alps veins | 294 | Model 1 |
| Sardinia, volcanic-hosted | 21 | Model 2 |
| Sardinia, basement veins | 30 | Model 3 |
| Tuscany (92 antimony stand-ins, 9 gold showings on model land) | 105 | Model 4 |
| Voltri (Liguria-Piemonte border) | 27 | Check only |
| River gold (placers) | 177 | Left out: it marks where gold was washed to, not where it formed |
| Gold as a by-product of other ores | 44 | Left out |
| Other bedrock gold outside the four areas | 34 | Left out: too few per area |
| Position uncertain | 48 | Left out |
| Type unknown | 1 | Left out |

In Tuscany there is no real gold mine in the registers. Old antimony mines stand in, because the gold there
sits in the same deposits. So the Tuscany map is really an antimony-gold map.

## 4. How the models were built and tested

- Grid: 500 m cells in an equal-area projection (EPSG:3035).
- Three input sets were compared in every area: the 1:1,000,000 map (about 51 inputs); plus the 1:100,000 map and
  gravity (about 96); plus every other map (120 to 164). All also have terrain, hot springs and coarse magnetics.
- Nothing about mines, drilling or permits is an input to the main model. Map polygons named as "mineralisation" were
  removed. Exploration permits are not used at all: companies claim ground around known gold.
- Three learners (logistic regression, random forest, boosted trees) on each input set, and one fixed geology rule.
- Test 1, cross-validation: the area is cut into 20 km blocks. The model must find the gold systems in blocks it never
  saw, with a 5 km gap.
- Test 2, unseen district: one district per area was set aside before training.
- The winner was picked by cross-validation only (best average rank of hidden systems), never by the district score.

Mean rank: 0 = best ground, 0.5 = chance.

### Western Alps (98 systems for development, 23 in the Valsesia and Val d'Ayas test district)

| Method | Coarse map | + national maps | + all maps |
|---|---|---|---|
| Logistic regression | 20%, 0.31 | 21%, 0.32 | 22%, 0.33 |
| Random forest | 31%, 0.28 | 28%, 0.28 | 30%, 0.28 |
| Boosted trees | 21%, 0.28 | 19%, 0.29 | **26%, 0.26 (chosen)** |

Geology rule 11%, 0.36. Chance check 12%. Range for the chosen model: 9% to 42%. Against the same learner on the national
maps the gain is 7 points (95% range 0 to 16). Random forest on the coarse map alone still finds more systems in the best
10% (31%), so the new maps are not a clear win here.

**Unseen district: 2 of 23 (range 1% to 28%), mean rank 0.41. The rule got 5 of 23, 0.35.** The model did not find its way
around inside a district it had not seen. It does rank the district as a whole as good ground (5 of 23 in the best 10% of the
whole area, mean rank 0.18). Use the Alps map to pick districts, not spots.

### Sardinia, gold in Tertiary volcanic rocks (12 development systems, 3 in the Osilo test district)

| Method | Coarse map | + national maps | + all maps |
|---|---|---|---|
| Logistic regression | 42%, 0.33 | 25%, 0.27 | 42%, 0.18 |
| Random forest | 33%, 0.34 | 42%, 0.33 | **42%, 0.15 (chosen)** |
| Boosted trees | 8%, 0.49 | 17%, 0.48 | 17%, 0.40 |

Geology rule 25%, 0.28. Chance check 10%. The hits did not rise against the same learner on national maps (5 of 12 both
times), but the average rank did, from 0.33 to 0.15 (95% range of the gain 0.03 to 0.32). The 1:25,000 map separates
andesite from other volcanic rock: known sites lie about 50 m from andesite, typical ground 6.7 km. Unseen district: 0 of 3
in the best 10% of the district, mean rank 0.14; all 3 fall in the best 10% of the whole area. Twelve systems is very few.

### Sardinia, veins in Paleozoic basement (19 development systems, 4 in the Gerrei test district)

| Method | Coarse map | + national maps | + all maps |
|---|---|---|---|
| Logistic regression | 45%, 0.20 | 45%, 0.19 | 47%, 0.18 |
| Random forest | 37%, 0.20 | **45%, 0.15 (chosen)** | 34%, 0.21 |
| Boosted trees | 42%, 0.26 | 42%, 0.24 | 42%, 0.25 |

Geology rule 32%, 0.29. Chance check 7%. The Sardinia 1:25,000 map did not improve this area, so its model is unchanged.
Unseen district: 2 of 4, rule 1 of 4.

### Southern Tuscany (48 development systems, 9 in the test district)

| Method | Coarse map | + national maps | + all maps |
|---|---|---|---|
| Logistic regression | 31%, 0.25 | 35%, 0.22 | 45%, 0.18 |
| Random forest | 38%, 0.25 | 39%, 0.23 | 39%, 0.18 |
| Boosted trees | 19%, 0.29 | 31%, 0.23 | **34%, 0.17 (chosen)** |

Geology rule 16%, 0.39. Chance check 8%. Range for the chosen model: 20% to 57%. The new maps improved the average rank
(boosted trees 0.23 to 0.17, 95% range of the gain 0.004 to 0.105) but **not** the share found in the best 10%: 18 hits
against 16 with the same learner (gain 4 points, range -11 to 20), and the best national-map model already had 35%.
Unseen district: 6 of 9 (range 30% to 93%), rule 1 of 9. That is higher than the cross-validation; with 9 sites, trust the
34%. The second run reported 24% for this area: the rise to 34% comes mostly from limiting the area to Tuscany, not from
the new maps.

**Border problem found and fixed.** The model first covered northern Lazio too and scored 42%. But the antimony register and
the 1:10,000 map both stop at the Tuscan border, so a model could score by learning "this is Tuscany". Checked on Tuscan
ground only, the score fell to about 35%. The model now covers Tuscany only, and northern Lazio is "not assessed". The
change was made on cross-validation evidence, after the test district had been scored.

**Voltri check.** The Alps model applied to the Voltri district, which it never saw: 1 of 19 systems in the best 10%
(range 0% to 26%), no better than chance. The models do not carry over to other districts, so the rest of Italy is not
filled in.

## 4b. The separate "all evidence" model

This one also sees non-gold showings, old mines and 8,176 drill collars (and 1,675 quartz veins in Sardinia). It answers "where near known mineralisation",
not "where is new ground".

| Area | Main model | All evidence | Unseen district, main | Unseen district, all evidence |
|---|---|---|---|---|
| Western Alps | 26%, 0.26 | 29%, 0.26 | 2 of 23 | 5 of 23 |
| Sardinia volcanic | 42%, 0.15 | 50%, 0.16 | 0 of 3 | 0 of 3 |
| Sardinia basement | 45%, 0.15 | 39%, 0.19 | 2 of 4 | 0 of 4 |
| Southern Tuscany | 34%, 0.17 | 55%, 0.17 | 6 of 9 | 3 of 9 |

It gives no dependable gain, so the map and targets use the main model.

### Honest notes on the tests

- The test districts have now been scored three times, so they are no longer fully fresh. All choices were made on
  cross-validation.
- District hits, second run to third run: Alps 4 to 2 of 23, Sardinia volcanic 1 to 0 of 3, Sardinia basement 2 to 2 of 4,
  Tuscany 6 to 6 of 9. The extra maps did not improve the unseen districts.
- Nine model options were tried per area. With 12 to 98 systems, part of each winner's score is luck.
- The ranges are wide because there are few gold systems.
- Map sheets were surveyed over 100 years. Detail changes at sheet edges and a model can pick that up.
- Labels are biased to where people looked. A low score means "unlike known sites", not "no gold".

## 5. Predictions

- Map: `outputs/maps/italy_prospectivity.png` and `.tif`. 100 = best ground of its own area. Scores cannot be compared
  between areas. Grey = not assessed.
- Table: `outputs/predictions/italy_prospectivity_500m.parquet` (265,784 scored rows). `rank` is the main model,
  `rank_all_evidence` the separate one.
- Targets: `outputs/targets/italy_targets.geojson` and `.csv`. The best 2% of each area, grouped into 106 patches. "New
  ground" means no known site within 2 km. It does not mean nobody has explored there.

| Area | Patches near known sites | New-ground patches | New ground, km2 | Largest new-ground patch (centre, size) |
|---|---|---|---|---|
| Western Alps | 14 | 4 | 2.8 | 8.067 E, 45.872 N, 1.0 km2 |
| Sardinia volcanic | 11 | 25 | 66.2 | 8.642 E, 40.464 N, 11.5 km2 |
| Sardinia basement | 11 | 17 | 51.2 | 9.446 E, 39.738 N, 13.5 km2 |
| Southern Tuscany | 17 | 7 | 12.2 | 11.421 E, 42.484 N, 4.0 km2 |

The final map model is trained on every label, so ground next to known sites scores high partly because the model has seen
those sites.

## 6. What would improve it

1. More and better labels: the main limit. Ask ISPRA for the licence and code list of the RIMIN archive; Mindat localities
   (needs an account).
2. Measured geophysics: ask ISPRA for the 1:250,000 digital gravity data. Nothing open replaces detailed magnetics.
3. For the Alps, a detailed regional map: Piemonte 1:250,000 is open but not downloaded; the new maps used here have little
   detail in the Alps.
4. Satellite clay and silica mapping in Sardinia, where the ground is bare enough.
5. Chemistry of stream sediments where regional surveys exist.

## 7. Licences

Clear open licence (CC BY 4.0 or similar): the geological maps, ITHACA faults, GeMMA register and census,
Sardinia and Tuscany regional data, Pan-Alpine gravity, Copernicus elevation.
No licence stated: RIMIN archive (the largest label source), Sardinia metallogenic map, 1973 ore bodies,
permits, the regions layer, hot springs. The Italy result is therefore **not cleared for commercial use**
until ISPRA confirms the terms.

Attribution for ISPRA data: "Servizio Geologico d'Italia - ISPRA".

## 8. How to run it again

```
python scripts/ingest_italy.py dem ispra regions rimin geology100k gravity
python scripts/build_italy_features.py terrain geology magnetics
python scripts/convert_italy_geology100k.py
python scripts/build_italy_features.py geology100k gravity
python scripts/build_italy_labels.py
python scripts/build_italy_regional.py sardinia tuscany national evidence
python scripts/train_italy.py part <area>      (once per area; areas can run at the same time)
python scripts/train_italy.py merge
python scripts/make_italy_targets.py
```

The Tuscany map is a `.7z` file. Windows' own `C:\Windows\System32\tar.exe -xf` opens it; unpack it into
`D:\earthmine_data\interim\italy\tuscany_dbg` before `build_italy_regional.py`.

The magnetics step reads the global EMAG2 file in `D:\earthmine_data\raw\global\emag2_v3` (downloaded by the Peru
work). Settings: `configs/italy.yaml`. Tests: `tests/test_italy.py` (14 pass; on this PC run pytest with
`--basetemp=D:/earthmine_data/scratch/pytest_italy`).
