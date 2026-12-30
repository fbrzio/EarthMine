# Data sources: Peru

Gold geology and the pilot area for Peru, then every open Peruvian dataset that was looked at, with links and licences.

Parts of this document:

1. Peru gold: geology, deposit model and pilot area
2. Peru open data: gold labels and geochemistry
3. Peru open data: geology and structure
4. Peru gold: open geophysics, elevation and satellite data

---

## Peru gold: geology, deposit model and pilot area

Research date: 2026-12-30. Research and probes only. No model was built. No bulk data was downloaded.
Probe output is in `D:/earthmine_data/scratch/peru_probe/gold_geology_pilot/`.

### 1. Summary

- Peru's gold is not Archean orogenic gold. It is mostly Andean arc gold: epithermal, intrusion-related veins,
  porphyry and skarn by-product gold, plus placers. The Australian "greenstone" logic does not transfer as is.
- **Recommended deposit type: gold-quartz veins hosted in and around the Coastal Batholith (the Nazca-Ocoña belt,
  INGEMMET belt IX).** These are structurally controlled veins in intrusions. Of all Peruvian types they are the
  closest to what the Australian pipeline already models (faults, contacts, host rock).
- **Recommended pilot box: longitude -76.0 to -73.6, latitude -16.2 to -14.2** (Nazca, Palpa, Acarí, Chala,
  Chaparra, western Caravelí). Counted on INGEMMET services today: 146 gold deposits, 114 validated gold vein
  occurrences, 8,390 map polygons at 1:50,000, 3,685 faults, 4,129 dikes, 3,223 stream-sediment samples.
- **Recommended unseen test district: longitude -73.6 to -72.0, latitude -16.6 to -15.4** (Ocoña, Chorunga,
  Andaray, Chuquibamba). Same belt, same deposit type, next to the pilot but not inside it. 79 gold deposits.
- **Optional far test: Pataz belt, longitude -78.0 to -76.6, latitude -9.0 to -6.6.** Different age, similar style
  (veins at a batholith margin). 80 gold deposits. Use only as a transfer check.
- Main weaknesses: few labels (hundreds, not thousands), no open drilling data found, no usable open magnetic or
  gravity grid found on GEOCATMIN (only a colour picture of a 1975 survey), and a restrictive data licence.
- INGEMMET already publishes its own machine-learning prospectivity raster for intrusion-related gold over this
  coast. It is a ready benchmark. I found no published test score for it.
- I found no peer-reviewed Peru gold prospectivity study that reports a score on a held-out district.

### 2. Gold deposit types and belts in Peru

Belt numbers and names are INGEMMET's, read from the layer `Franja Metalogenética` of the service
`SERV_METALOGENETICO`. Deposit counts are from the layer `Yacimientos Mineros` of the same service
(1,654 deposits; 1,028 have gold as the first listed metal). Region codes were read as standard department codes.
Paper facts are paraphrased from abstracts reached through OpenAlex. No paper was read in full.

| Type | Where (INGEMMET belt) | Hosts and controls reported | Gold-first deposits in INGEMMET layer | Sources |
|---|---|---|---|---|
| Intrusion-related / mesothermal gold veins, Coastal Batholith | Belt IX, Au-Cu related to Upper Cretaceous to Paleocene intrusions. Deposits span latitude -16.7 to -11.7 | Narrow quartz-sulfide veins filling NW-SE, N-S and E-W faults that cut granodiorite and diorite. About 70 recognised deposits over more than 350 km. Host about 129 Ma, veins about 96 Ma at one site. Classed by authors as intrusion-related, orogenic or mesothermal; still debated | 131 in belt IX (104 tagged "Vetas" in the wider Nazca-Ocoña area) | doi:10.1016/j.oregeorev.2024.105895; doi:10.3390/min10121112; doi:10.3390/min9060345 |
| Orogenic / batholith-margin gold, Eastern Cordillera north | Belt II, Carboniferous to Permian orogenic Au. Deposits only at latitude -8.1 to -6.9 (Pataz, Parcoy, Buldibuyo) | Quartz veins inside or along the margin of the Mississippian Pataz batholith and in Ordovician turbidites. A 1 to 5 km wide corridor east of a NNW lineament. Most veins strike N to NW and dip east. Metal suite Au, Ag, As, Fe, Pb, Zn with minor Cu, Sb, Bi, Te, W. White-mica alteration. Later work argues for a magmatic fluid component | 46 in belt II; 46 tagged orogenic nationally | doi:10.2113/gsecongeo.99.1.73; doi:10.2113/econgeo.111.2.355; doi:10.5382/econgeo.4839; doi:10.26182/5b95f2044d52b |
| Gold in Paleozoic slates, Eastern Cordillera south | Belt I, Au in Ordovician and Siluro-Devonian metasediments (Puno, Cusco) | Host is the slate and quartzite package. I did not reach a paper on controls | 70 in belt I, 43 of them in Puno | INGEMMET layer only |
| High-sulfidation epithermal, north | Belts XXI-A and XXI-B, Miocene epithermal Au-Ag in volcanic and in sedimentary rocks (Cajamarca, La Libertad, Ancash) | Yanacocha: advanced argillic altered Miocene volcanics, gold tied to late dacite intrusions and domes, NE-trending deposit belt. Lagunas Norte: Chimú quartz arenite plus Miocene volcaniclastics on a cross-strike structure. Shahuindo: Lower Cretaceous sandstone and black shale, thrusts, cross faults, intrusion contacts, anticline hinges | 132 in belts XXI-A and XXI-B; 51 tagged high-sulfidation nationally | doi:10.2113/econgeo.105.7.1191; doi:10.2113/econgeo.105.7.1173; doi:10.83197/7747; doi:10.5382/econgeo.5040; doi:10.5382/sp.07.05 |
| Low and intermediate sulfidation epithermal, south | Belts XXI-A, XXI-C and XXIII (Miocene to Pliocene), Ayacucho, Arequipa, Apurímac, Puno | Shila-Paula: veins in Tertiary volcanics, a main E-W vein set with secondary NW veins, quartz-adularia. Cerro Millo: alunite and silica cap on a Late Miocene stratovolcano with a 3 to 4 km propylitic halo and Hg, Sb, As in silica horizons | 57 in belt XXIII, 13 in XXI-C; 45 tagged low-sulfidation, 11 intermediate | doi:10.1007/s00126-006-0068-4; doi:10.1016/j.oregeorev.2008.02.001 |
| Porphyry Cu-Au and skarn | Belts XV (Eocene to Oligocene, Andahuaylas-Yauri) and XX (Miocene, north and centre) | Andahuaylas-Yauri: tied to a 48 to 32 Ma batholith intruding Jurassic to Cretaceous clastics and carbonates. Miocene belt: Au-bearing porphyries such as Michiquillay, Cerro Corona and Minas Conga within polymetallic districts | 74 in belt XV, 27 in belt XX (gold-first only; gold is mostly a by-product) | doi:10.2113/gsecongeo.98.8.1575; doi:10.5382/sp.07.05 |
| Placer gold | Madre de Dios foreland and Puno glacial and river gravels | River, terrace and moraine gravels. Mining footprint is mapped from satellite in published work | 254 gold-first deposits tagged placer, alluvial or moraine. By department, all metals: 145 Madre de Dios, 37 Puno | INGEMMET layer; doi:10.3390/rs10121903 |
| IOCG with gold | Belts V and VIII, Jurassic and Lower Cretaceous, coast | Not researched here. Listed for completeness because it overlaps the pilot coast | 24 gold-first | INGEMMET layer only |

### 3. Mappable evidence by type

| Type | Rock units and ages | Intrusions | Faults | Satellite alteration | Geochemical pathfinders |
|---|---|---|---|---|---|
| Coastal Batholith gold veins | Cretaceous plutonic super-units and their Jurassic to Cretaceous volcano-sedimentary roof | Veins sit in granodiorite and diorite; dikes are common | NW-SE, N-S and E-W fault-fill veins under one metre wide | Narrow vein halos; iron oxide from oxidised sulfide is the realistic target in desert outcrop | Au, Ag, Cu, Pb, Zn, As, Sb, Bi, Te, Hg |
| Pataz-type | Mississippian batholith margin, Ordovician turbidites | Batholith contact is the main guide | N to NW striking, east dipping reverse faults near a NNW lineament | White mica and bleaching; vegetation and relief limit satellite use | Au, As, Pb, Zn, Sb, Bi, Te, W; Cs, Rb and K enrichment near veins |
| High-sulfidation epithermal | Miocene volcanics, or quartz sandstone under them | Late dacite domes and dikes | NE cross-structures over NW Andean grain | Strong. Alunite, kaolinite and silica are large and bright in ASTER and Sentinel-2 | Au, Ag, As, Sb, Hg, Cu, Bi, Te |
| Low and intermediate sulfidation veins | Oligocene to Pliocene volcanics, calderas | Domes and subvolcanic bodies | E-W and NW vein sets | Moderate. Argillic and silica halos | Au, Ag, Pb, Zn, Mn, Sb, As |
| Porphyry Cu-Au and skarn | Eocene to Miocene stocks into carbonates and clastics | The stock itself | Regional fault intersections | Strong. Phyllic and argillic zones, iron oxide caps | Cu, Mo, Au, Zn; skarn Fe, Cu |
| Placer | Quaternary gravels, terraces, moraines | None | None | Mining scars, not alteration | Au in pan concentrate; Hg is contamination, not a pathfinder |

The pathfinder list for the coast and for Pataz comes from the papers in section 2. The satellite column is my
judgement, not a tested result.

### 4. Published prospectivity and machine-learning work

| Study | Area and target | Method | How it was tested | Score reported |
|---|---|---|---|---|
| INGEMMET service `SERV_Prospectividad_Minera_con_IA` (reached today) | Three areas: lithium in the south; W, Sn, Mo, Li, Cu in Ancash and La Libertad; As, rare earths, U, Ni, Co, **Au IRD**, VMS and IOCG on the central coastal strip | Service text lists Random Forest, multilayer perceptron, support vector machine and 1D convolutional network, on geology, geochemistry, geophysics and structure | Not stated in the service text | None found. The Au IRD raster returns values 0.52 to 0.88 at five points I queried between Lima and Ocoña |
| Marchena and others 2026, INGEMMET Boletín Serie B (cited in doi:10.29396/jgsb.2026.v9.si3.6) | VMS, IOCG and intrusion-related gold veins, coast from Ancash to Arequipa | Fuzzy logic and machine learning, by the title | Not read. The repository blocked automated access | Unknown |
| Bazán 2021, doi:10.15381/iigeo.v24i48.19212 | Chaparra and Atico map sheets, Caravelí, Arequipa (inside the pilot box) | Stream-sediment enrichment indices, principal components, fuzzy overlay, self-organising map | Known deposits were plotted on the map and judged by eye | No number. Abstract says most deposits fall in high or moderate zones |
| Marchena and others 2026, doi:10.29396/jgsb.2026.v9.si3.6 | Review of INGEMMET metallogeny | Describes the move from belts to fuzzy logic and then machine learning | Review, no test | None |
| Cunningham and others 2008, doi:10.3133/ofr20081253 | Porphyry copper in the whole Andes | USGS three-part assessment with Monte Carlo, 26 permissive tracts | Expert assessment, not a predictive test | None |
| Lomas 2025, doi:10.30550/j.agl/2140 | Macará, Loja, southern Ecuador | Analytic hierarchy process on geology, structure, stream sediments, alteration | No held-out test in the abstract | None |
| Bertaiola and others 2025, doi:10.1007/s00024-025-03830-y | Alluvial gold, Cauca River, Colombia | Text-based model, convolutional network with position encoder, linear baseline | A validation is mentioned; its design is not in the abstract | No number in the abstract |
| Andrada de Palomera and others 2015, doi:10.1016/j.oregeorev.2014.12.007 | Epithermal Au-Ag, Deseado Massif, Argentina (not the central Andes) | Not read; publisher withholds the abstract | Unknown | Unknown |

What this means: there is no published, spatially held-out benchmark for gold in Peru that we can compare with.
The INGEMMET raster is the only like-for-like product, and its test method is not public as far as I could reach.

### 5. Recommendation

#### One deposit type
Gold-quartz veins of the Nazca-Ocoña belt (Coastal Batholith). Reasons:

1. **Closest to the existing pipeline.** Veins are fault-hosted inside mapped intrusions. Distance to faults,
   fault orientation, distance to contacts and host unit all carry meaning, as in the Yilgarn.
2. **Most labels of one type in one place.** Belt IX has 131 gold deposits, the largest count of any belt.
3. **Best validated occurrence data.** The validated occurrence layer covers only latitude -18.1 to -10.0.
   North of that there is only an unvalidated reference list.
4. **Desert.** Little vegetation, so the geological map is well exposed and satellite layers are usable.
5. **A benchmark exists.** INGEMMET's Au IRD raster covers the area.
6. **Why not epithermal first.** The giant deposits are few. The model would learn from a handful of systems.
   Alteration mapping, which finds them well, is the feature the Australian pipeline does not have yet.
7. **Why not Pataz first.** Only 46 belt II deposits in a strip about 135 km long. Too few to hold out a district.
8. **Why not placers.** Different problem: gravel mapping and river geometry, not bedrock geology.

#### Pilot box: longitude -76.0 to -73.6, latitude -16.2 to -14.2
About 258 km by 221 km, one UTM zone (18S). About 228,000 cells at 500 m before the sea is removed (my
arithmetic; the south-west corner is ocean). Counts from INGEMMET services today:

| Item | Count in pilot box |
|---|---|
| Gold-first deposits (`Yacimientos Mineros`) | 146, of which 121 in coastal belts IX, X, V, VIII and 21 in Miocene epithermal belts |
| Gold-first deposits tagged vein or intrusion-related | 129 |
| Validated metallic occurrences with gold first | 121, of which 114 vein type |
| Projects and operations with gold | 46 |
| Small-mining field samples (`Pequeña Minería`) | 435 |
| REINFO informal miner points | 2,177 |
| 1:50,000 lithology polygons | 8,390 from 70 map quadrants; 1,304 plutonic |
| 1:50,000 faults | 3,685 (1,845 trend NW-SE) |
| 1:50,000 dikes | 4,129 of 7,650 in all Peru |
| Stream-sediment samples | 3,223 |
| Spectral anomaly polygons (clay, iron oxide) | 87 |
| U-Pb ages | 22 |

A 0.4 degree grid check found lithology polygons in every land cell of the box. Empty cells are sea.

#### Unseen test district: longitude -73.6 to -72.0, latitude -16.6 to -15.4
Ocoña, Chorunga, Andaray, Chuquibamba. About 172 km by 133 km. Counts: 79 gold-first deposits (57 in coastal
belts, 22 in Miocene epithermal belts), 49 validated gold vein occurrences, 21 gold projects, 2,373 REINFO points,
5,066 lithology polygons, with geology in every 0.4 degree cell. Reasons: same belt and deposit type; it holds
named producing mines (Chorunga, Calpa, Tinoray); it shares a clean north-south boundary with the pilot.
Keep a 10 km buffer on the pilot side of longitude -73.6, as in the Australian block design.

#### Optional far test: Pataz, longitude -78.0 to -76.6, latitude -9.0 to -6.6
80 gold-first deposits, 6,144 lithology polygons, 2,790 faults, 1,526 stream-sediment samples. No validated
occurrence layer here. Expect a drop in score; that drop is the result.

#### Risks to state up front
- **Few positives.** About 150 deposits and 120 occurrences in the pilot, with unknown overlap between the two
  layers. The Yilgarn region had 7,287. With 40 km blocks the pilot has roughly 35 blocks, several of them at sea.
- **Mixed types inside the box.** Filter by belt (IX, X, V, VIII) and by style before training. The inland
  north-east of the box holds Miocene epithermal veins.
- **Mapping bias.** More than half of all mapped dikes in Peru are in this box. That may be geology or mapping
  effort. Test with and without dikes.
- **REINFO is a weak label.** It has no commodity field, includes processing sites, and carries personal data
  (names and tax numbers). If used, keep coordinates only.
- **Post-mineral cover.** Neogene volcanics, marine sediments and Quaternary sand hide the batholith. The model
  needs a cover mask from the map units.
- **Not reviewed by an economic geologist.**

### 6. Verified datasets

All on `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services` (ArcGIS Server 10.91, HTTP 200 on every request
listed). Method: `?f=json` for metadata, `query?where=1=1&returnCountOnly=true` for counts, statistics queries
for breakdowns, a few sample records. Queries do not support paging (`resultRecordCount` returns error 400).

Licence for all rows: GEOCATMIN terms on `https://geocatmin.ingemmet.gob.pe/geocatmin/`. INGEMMET keeps the
intellectual property. The page says "creation of works derived from the system and data are authorized" with
credit to INGEMMET. The same page prohibits reproduction, transfer and sale without INGEMMET's approval; the
wording sits under a "Software" heading, so whether it also binds the data is unclear. The viewer shows these
terms behind an "I accept" box. I did not click it. The REST services answered without it. Only the AI
prospectivity service repeats these terms in its own metadata; the other services have an empty licence field.

| Dataset (service / layer) | What it is | Format and access | Size (features) | Coverage and scale | How verified |
|---|---|---|---|---|---|
| `SERV_GEOLOGIA_50K_INTEGRADA/MapServer` layers 7 Litologia, 2 Fallas, 3 Pliegues, 5 Dique | Integrated national geological map from 1,057 sheets, updated August 2025 by its own description. Lithology has unit, rock type, age in Ma, system and series. Faults have type, kinematics, trend | ArcGIS REST, Map/Query/Data, max 2,000 records per request | 157,105 lithology polygons; 44,167 faults; 17,526 folds; 7,650 dikes | National, 1:50,000 | Metadata, counts, field lists, bounding-box counts, sample records |
| `SERV_GEOLOGIA_100K_INTEGRADA/MapServer` layers 6 Geología, 3 Fallas, 5 Contactos | Older integrated map with unit name and description only | ArcGIS REST, max 1,000 | 113,051 polygons; 34,753 faults | 1:100,000. Description names 27 sheets but polygons exist in all boxes tested | Metadata, counts, bounding-box counts |
| `SERV_GEOLOGIA_FALLAS/MapServer` | National fault compilation at 1:1,000,000, 1:100,000 and 1:50,000 | ArcGIS REST | 3,889 in the 1:1,000,000 layer | National | Metadata, one count |
| `SERV_METALOGENETICO/MapServer` layer 1 Yacimientos Mineros | Deposit register with main metals, deposit style, belt, status, and text fields for production, resource and reserve | ArcGIS REST, max 2,000 | 1,654 (1,028 gold-first) | National points | Metadata, counts, grouped statistics, sample records |
| `SERV_METALOGENETICO/MapServer` layer 0 Proyectos y Operaciones | Projects and operating mines, same fields | ArcGIS REST | 532 (275 with gold) | National points | Metadata, counts, statistics |
| `SERV_METALOGENETICO/MapServer` layer 4 Franja Metalogenética | Metallogenic belt polygons with type and age in the name | ArcGIS REST | 62 polygons, 27 belt labels | National, 1:1,000,000 by service text | Metadata, attribute list of all belts |
| `SERV_OCURRENCIA_MINERAL/MapServer` layer 0 Metálico | Validated mineral occurrences with element, deposit type, age, formation | ArcGIS REST, max 1,000 | 1,859 (327 gold only; 505 gold first) | Latitude -18.1 to -10.0 only | Metadata, counts, statistics, one sample record |
| `SERV_OCURRENCIA_MINERAL/MapServer` layer 2 Ocurrencia referencial | Reference occurrences, stated as not validated | ArcGIS REST | 2,728 (1,991 metallic) | Latitude -10.3 to -3.3 only | Metadata, counts, sample records |
| `SERV_GEOQUIMICA/MapServer` layer 1 Total | Stream-sediment samples with Au (ppb and ppm) and about 50 elements. Values are text; some are "N.R" | ArcGIS REST, max 1,000 | 28,336 | National, by survey campaign | Metadata, counts, three sample records in the pilot |
| `SERV_ANOMALIA_ESPECTRAL/MapServer` layer 0 | Clay, iron oxide and combined spectral anomaly polygons by map sheet | ArcGIS REST | 1,018 (418 clay, 402 oxide, 198 both) | National | Metadata, counts, statistics |
| `SERV_Prospectividad_Minera_con_IA/MapServer` layer 25 Au_IRD_BLEND_percentiles | INGEMMET machine-learning prospectivity raster for intrusion-related gold | ArcGIS REST raster layer, `identify` works | Raster; cell size not reported | Coastal strip; values returned from about latitude -12.5 to -15.9, none at -8.5 | Metadata, item info, legend, six point identifies |
| `SERV_AEROMAGNETIICO/ImageServer` | 1975 airborne magnetic survey of southern Peru, 2.5 km line spacing by its description | Image service | 3 bands, 8-bit, 63.5 m pixels: a colour picture, not field values | Southern Peru | Metadata only |
| `SERV_REINFO/MapServer` layer 0 | Coordinates declared by informal miners in the formalisation register. Holds names and tax numbers | ArcGIS REST, max 2,000 | 22,599 | National | Metadata, counts |
| `SERV_PEQUENA_MINERIA/MapServer` layer 0 | Field samples at small and artisanal mines | ArcGIS REST, max 1,000 | 2,160 | Longitude -78.6 to -70.4, latitude -15.8 to -6.1 | Metadata, counts |
| `SERV_GEOFISICA/MapServer`, `SERV_POTENCIALMINERO/MapServer` | Gravity stations and Bouguer contours at 25 mGal; knowledge-based mining potential polygons | ArcGIS REST | Gravity station layer extent is a few km only; 93 metallic potential polygons | Mostly national | Metadata, one count |

Literature index: OpenAlex API, `https://api.openalex.org/works?search=...`, HTTP 200, no key.

### 7. Not verified or blocked

- `https://repositorio.ingemmet.gob.pe` returned an "Access Denied" bot-check page. I did not try to pass it.
  So no INGEMMET bulletin was read, including the 2026 coastal prospectivity bulletin and the metallogenic map memoir.
- `https://portal.ingemmet.gob.pe/web/guest/geocatmin` timed out.
- No test score, training labels or method detail found for the INGEMMET AI rasters.
- Whether the GEOCATMIN terms allow storing and redistributing extracted data. Needs a decision by the user,
  and possibly a written request to INGEMMET.
- Overlap between `Yacimientos Mineros` and the occurrence layers. Not measured; that would need the records.
- Fill rate of the production, resource and reserve fields. Not checked.
- Whether a raw magnetic or gravity grid exists elsewhere at INGEMMET. Only the picture service was found.
- Papers: abstracts only. The Deseado Massif study and the Andean high-sulfidation review
  (doi:10.1016/j.oregeorev.2014.09.027) have no abstract in OpenAlex and were not read.
- No paper reached on the Puno slate-hosted gold controls or on Madre de Dios placer geology.
- Low and intermediate sulfidation districts other than Shila-Paula and Cerro Millo were not sourced.
- Department codes in the `REGION` field were assumed to be the standard ones; not confirmed on the service.

### 8. What this means for a Peru gold model

| Australian layer | Peru replacement | Status |
|---|---|---|
| 500 m grid, positive-unlabelled Random Forest, spatial blocks with buffer, locked test district | Same | Carries over unchanged |
| Distance to faults, fault density, fault orientation | 1:50,000 `Fallas` with trend and kinematics fields | Carries over. Kinematics is blank on most faults |
| Distance to contacts, unit boundaries | Derive from 1:50,000 `Litologia` polygon edges; a `Contactos` line layer exists at 1:100,000 | Carries over |
| "Greenstone" host rock | Cretaceous Coastal Batholith super-units (for example Tiabaya, Santa Rosa, Jaqui in the map) and their Jurassic to Cretaceous volcano-sedimentary roof | Needs a Peruvian unit grouping |
| Granite-greenstone contact | Pluton margin and roof contact; distance to pluton by age | Needs rebuilding |
| Dolerite dikes | `Dique` layer, 4,129 lines in the pilot | Equivalent exists, with a bias warning |
| Regolith and cover | Quaternary deposits and post-mineral Neogene units from the same map | Partial. No regolith map |
| State gold register (mines, deposits, occurrences) | `Yacimientos Mineros`, `Proyectos y Operaciones`, validated occurrences; REINFO as a weak extra | Exists, but roughly 30 to 50 times fewer points |
| Surface geochemistry | Stream sediments, 3,223 in the pilot | Different medium: catchment samples, not soil. Use catchment logic |
| Drilling | None found among GEOCATMIN services | No equivalent |
| Magnetics | Colour image of a 1975 survey only | No equivalent on GEOCATMIN. Global grids are the fallback |
| Gravity | 25 mGal contours and sparse stations | No equivalent. Global grids are the fallback |
| Not in the Australian model | Clay and iron-oxide anomalies (INGEMMET polygons, or ASTER and Sentinel-2) | New for Peru. Likely to matter in desert |
| Not in the Australian model | INGEMMET Au IRD raster | Benchmark only. Do not use as a feature |

Missing overall: tonnage and grade per deposit, drilling, potential-field grids, a clear redistribution licence,
and any published held-out score to compare with.

---

## Peru open data: gold labels and geochemistry

Probe date: 2026-12-30. Label: `deposits_geochem`. Research and verification only. No bulk data was downloaded.
Probe output is in `D:/earthmine_data/scratch/peru_probe/deposits_geochem/`.

### 1. Summary

- The main source is INGEMMET (Peru's geological survey). Its ArcGIS REST server `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services` is public. No login. It answered every metadata and count query I sent, apart from a period of 502/504 errors (see section 6).
- **Gold labels.** Three INGEMMET point layers hold gold deposits and occurrences: 1,243 + 782 + 537 = 2,562 gold-bearing points. They overlap. After merging points closer than 1 km there are about **1,760 distinct gold sites** (about 2,020 distinct 500 m cells).
- A fourth INGEMMET layer has 1,514 field samples taken at small-scale and artisanal gold workings. Adding it gives about **2,250 distinct sites** (about 2,940 cells).
- The MINEM informal-miner register (REINFO) is published as 22,599 points. It has no commodity field, so it cannot be filtered to gold. It also carries personal names and tax numbers.
- **Geochemistry.** INGEMMET publishes 28,184 stream-sediment samples with gold and up to about 80 other analytes, as attributes on one layer. Rock geochemistry is spread over several layers (up to about 16,000 samples in total, gold on about 6,000; the layers may overlap). Soil geochemistry is small (about 1,400 samples).
- **Drilling.** I found no open mineral drillhole data for Peru. I scanned 1,047 layer names on the INGEMMET server. The only wells are 13,813 oil wells.
- **Licence.** The national open data portal lists the INGEMMET deposit, metallogenic and small-mining datasets under the Open Data Commons Attribution License. The GEOCATMIN viewer terms allow derived works if INGEMMET is credited. The REST services themselves carry no licence text.
- **USGS MRDS could not be verified.** `mrdata.usgs.gov` did not answer any HTTPS request during the session. Two other USGS tables on ScienceBase were reached and counted.
- **Compared with Western Australia.** Peru offers roughly one eighth to one sixth of the 14,000 gold sites used in WA, and the labels are weaker (see section 7).

### 2. Verified datasets

All INGEMMET layer URLs below are under `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/`. Add `?f=json` for metadata and `/query?where=...&returnCountOnly=true&f=json` for counts. Server version 10.91. Formats: JSON and GeoJSON (PBF on some). **Pagination is not supported on any layer I checked.** Fetch object ids first (`returnIdsOnly=true`), then request batches by `objectIds`.

#### 2.1 Gold deposits, mines, prospects, occurrences

| # | Name | Provider | What it is | Access and exact URL | Format | Count | Coverage and precision | Licence | How verified |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Yacimientos Mineros (metallogenic map deposit database) | INGEMMET, DRME | Mines, projects, prospects and occurrences. Best single label source. | ArcGIS REST: `SERV_METALOGENETICO/MapServer/1` (maxRecordCount 2000) | JSON, GeoJSON, PBF | 1,654 points. Gold as main element (`ELE_PRINC LIKE '%Au%'`): 1,170. Gold as main or accompanying: 1,243. | National, lat -18.0 to -3.6. WGS84. 823 of 1,170 gold points have whole-metre UTM. 194 sit on a 0.01 degree grid (about 1 km), almost all placers. | Service: copyright text "INGEMMET", no licence stated. Same database on open data portal (row 3) is ODC-BY. | HTTP 200. Counts, group-by statistics, 8 sample records, coordinates of gold points (95 kB). |
| 2 | Proyectos y Operaciones | INGEMMET, DRME | Mines and projects only, same schema as row 1. | ArcGIS REST: `SERV_METALOGENETICO/MapServer/0` | JSON, GeoJSON, PBF | 532 points (Mina 190, Proyecto 342). Gold as main element: 275. | National. | As row 1. | HTTP 200. Counts and statistics. |
| 3 | YACIMIENTOS MINEROS (file copy) | INGEMMET on Plataforma Nacional de Datos Abiertos | Spreadsheet list of deposits. | Direct file: `https://www.datosabiertos.gob.pe/sites/default/files/3.Lista_reporte_Yacimiento_Minero.xlsx`. Page: `https://www.datosabiertos.gob.pe/dataset/yacimientos-mineros` | XLSX | 291,013 bytes (HEAD). Rows not counted. | National. | "Open Data Commons Attribution License", stated on the dataset page. | Page read. HTTP HEAD 200. File not opened. |
| 4 | Ocurrencias minerales: Metalico | INGEMMET | Field-checked metallic occurrences from the "Franja 1 to 4" studies. | ArcGIS REST: `SERV_OCURRENCIA_MINERAL/MapServer/0` (maxRecordCount 1000) | JSON, GeoJSON | 1,859 points. With gold (`ELEMENTO LIKE '%Au%'`): 782. Gold only: 327. Gold placers: 85. | Southern and central Peru only, lat -18.1 to -10.0. Coordinates look GPS grade (none on a rounded grid). | Copyright text "INGEMMET". No licence stated on the service. | HTTP 200. Counts, statistics, 1 sample, coordinates of gold points (61 kB). |
| 5 | Ocurrencias minerales: Ocurrencia referencial | INGEMMET, DRME | Literature compilation of occurrences. Not validated. | ArcGIS REST: `SERV_OCURRENCIA_MINERAL/MapServer/2` (maxRecordCount 1000) | JSON, GeoJSON | 2,728 points (1,991 metallic). With gold: 537. | Northern Peru only, lat -10.3 to -3.25, 12 departments. All coordinates are whole arc-seconds. 79 of 537 gold points are whole arc-minutes (about 1.8 km). | Layer text says the data is "NO ha sido validada" and asks users to contact DRME for authorisation before download. | HTTP 200. Counts, statistics, 3 samples, coordinates of gold points (41 kB). |
| 6 | Cartera de Proyectos Mineros | MINEM and INGEMMET | Investment and exploration project portfolio. | ArcGIS REST: `SERV_CARTERA_PROYECTOS_MINEROS/MapServer/0`, `/1`, `/2` | JSON, GeoJSON, PBF | Layer 0: 159 (72 gold). Layer 1: 104 (40 gold). Layer 2: 55 (18 gold). | National. Same schema as row 1. | Copyright text names MINEM and INGEMMET. No licence stated. | HTTP 200. Counts, 2 samples. |
| 7 | Mineral facilities of Latin America and the Caribbean | USGS (Baker and Buteyn, 2016) | Operating mines and plants in 2014, with capacity. | Direct file on ScienceBase item `5809354ee4b0f497e78f3f02`. DOI `https://doi.org/10.5066/F7MG7MM6` | CSV, 427,969 bytes | 1,557 rows. Peru: 151. Peru gold: 16 mines. | National. `LOCACC` is "Exact" for 148 of 151 Peru rows. | Metadata: access constraints "none", use constraints "none". No licence named. | HTTP 200. File read and counted. Metadata XML read. |
| 8 | Porphyry copper deposits and prospects in the Andes | USGS (Hammarstrom, 2022) | Porphyry Cu deposits with grade and tonnage. | Direct file on ScienceBase item `625dae34d34e85fa62b7a712`. DOI `https://doi.org/10.5066/P9AVKJVY` | CSV, 89,266 bytes (also shapefile and geodatabase zips) | 194 rows. Peru: 52 (37 deposits, 15 prospects). 15 have a gold grade. | Andes. | Metadata: access constraints "None". No licence named. | HTTP 200. File read and counted. Metadata XML read. |
| 9 | Open database on global coal and metal mine production | Jasansky et al., Zenodo record 7369478 | Mine-level production from company reports. | Direct file: `https://zenodo.org/api/records/7369478/files/open_database_mine_production.zip/content` | ZIP, 1,077,424 bytes (GeoPackage plus CSV) | 2,413 facilities. Peru: 76. Peru with gold production rows: 24. Primary commodity gold: 20. | Global, large mines only. | CC BY 4.0 (Zenodo record metadata). | HTTP 200. Zip listed, GeoPackage and commodity table counted. |
| 10 | OpenStreetMap mine features | OpenStreetMap contributors | Crowd-mapped mines. | Overpass API: `https://overpass-api.de/api/interpreter` | JSON | Peru: 56 features tagged with a gold resource. 138 adits or shafts. 1,356 quarry land-use features. | Patchy. | ODbL (stated in the API response). | HTTP 200. Count-only query. |

Fields that matter in row 1 and row 2 (same schema):

- Commodity: `ELE_PRINC` (main elements, comma list), `ELE_ACOMPA` (accompanying).
- Status: `COD_TIPO` (Mina, Proyecto, Prospecto, Ocurrencia) and `ESTADO` (Exploracion, Produccion, Cierre, Inactivo, Paralizado and others). For gold-main records: Ocurrencia 368, Mina 361, Prospecto 232, Proyecto 207. `ESTADO` is empty for 600 of 1,170.
- Deposit type: `T_YACIM` (Roman numeral class) and `ST_YACIM` (subtype text). Gold-main subtypes: Vetas 418, Placer 241, epithermal (four subtypes) 207, intrusion-related Au 51, **orogenic Au 46**, skarn 26, porphyry Cu-Au 24, porphyry Cu-Mo 14, IOCG 13, others small.
- Size: `CATEGORIA` (GM-MM 119, MM 89, PM 77, MA 92, empty 792 for gold). `RECURSO`, `RESERVA`, `PRODUCCION` are free text with tonnes and grade. Only 121 gold records have any of the three.
- Quality: `CD_CALIDAD` (Calidad-A to D; 1,517 of 1,654 are B).
- Location: `LATITUD`, `LONGITUD`, `ESTE`, `NORTE`, `ZONA`, `DATUM` (all "84"), `FRANJAMET` (metallogenic belt), `REGION`, `HOJA`.

Fields in row 4: `NOMBRE`, `ELEMENTO`, `ESTADO` (blank 840, Inactiva 837, Activa 89), `TIPO_DEPOS` (Filoniano 929, Hidrotermal filoniano 257, Placer 81, Skarn 47 and others), `EDAD`, `FORMACION`, `FRANJA`, `LINK` (bulletin on Calameo).
Fields in row 5: `CODIGO_INT`, `CLASE_DE_R`, `NOMBRE_DE_`, `ELEMENTO`, `MINERALES_`, department, province, district, map sheet, `VALIDADO` ("No" for all 2,728).

#### 2.2 Small-scale, artisanal and informal mining

| # | Name | Provider | What it is | Access and exact URL | Format | Count | Coverage and precision | Licence | How verified |
|---|---|---|---|---|---|---|---|---|---|
| 11 | Pequena Mineria (ATPM field samples) | INGEMMET, DRME | Rock samples taken by INGEMMET crews at small-scale and artisanal workings, 2007 to 2025, with assays. | ArcGIS REST: `SERV_PEQUENA_MINERIA/MapServer/0` (maxRecordCount 1000). File copies: 11 yearly files at `https://www.datosabiertos.gob.pe/dataset/peque%C3%B1a-miner%C3%ADa` | JSON, GeoJSON, PBF. XLS and XLSX files | 2,160 points. `MINA = 'Au'`: 1,514 (1,347 distinct coordinates). With a gold assay in the result text: 1,721. | 19 regions. GPS grade coordinates. | Open data page: ODC-BY. INGEMMET metadata record: use limited to "fines de estudios geológico minero metalúrgico". | HTTP 200. Counts, statistics, 2 samples, coordinates (121 kB). HEAD on two files (174,906 and 51,125 bytes). |
| 12 | REINFO - MINEM | MINEM (DGFM), hosted by INGEMMET | Coordinates declared by informal miners in the formalisation register. Cut-off 6 November 2026, monthly update. | ArcGIS REST: `SERV_REINFO/MapServer/0` (maxRecordCount 2000) | JSON, GeoJSON, PBF | 22,599 points. EXPLOTACION 18,842. BENEFICIO 3,757. Top: Puno 5,041, Arequipa 3,861, Madre de Dios 2,276, La Libertad 2,098, Apurimac 1,716. | National. Self-declared, described as "de carácter referencial". **No commodity field.** | Copyright text "MINEM". No licence stated. Contains names and tax numbers. | HTTP 200. Counts, statistics, 2 samples. |
| 13 | REINFO Pataz | MINEM, hosted by INGEMMET | REINFO points for Pataz province (a gold district), status at 12 May 2025. | ArcGIS REST: `SERV_MEM_PATAZ/MapServer/1` and `/2` | JSON, GeoJSON, PBF | Vigentes 1,185. Suspendido 305. | Pataz, Parcoy, Tayabamba districts. | No licence stated. Contains names and tax numbers. | HTTP 200. Counts, 2 samples. |
| 14 | Mineria Artesanal - MINEM | MINEM, hosted by INGEMMET | Older register of artisanal producers (PMA). | ArcGIS REST: `SERV_OTRAS_FUENTES/MapServer/2` (maxRecordCount 1000) | JSON, GeoJSON | 1,053 points. | National. No commodity field. | No licence stated. | HTTP 200. Count, 2 samples. |
| 15 | Pasivo Ambiental - MINEM | MINEM (2011), hosted by INGEMMET | Abandoned mine workings and waste (adits, dumps, shafts, pits). | ArcGIS REST: `SERV_PASIVO_AMBIENTAL/MapServer/0` (maxRecordCount 1000) | JSON, GeoJSON, PBF | 6,115 points in 580 former mine units. Adits 2,017. Waste dumps 1,794. | 20 regions. Metre UTM. **No commodity field.** | No licence stated. | HTTP 200. Count, statistics, 2 samples. |
| 16 | Amazon Mining Watch detections | Earth Genome, Amazon Conservation, Pulitzer Center | Machine-detected artisanal gold mining scars from Sentinel-2, 2018 to 2026. | Direct file: `https://data.source.coop/earthgenome/amazon-mining-watch/amazon_basin_detections.geojson` | GeoJSON, 113,404,592 bytes. Scar raster 64,909,016 bytes | Whole Amazon basin. Peru share not counted (file too large for a probe). | Patch polygons about 480 m wide. Amazon lowlands plus a few Andean partner areas. | Data CC BY 4.0, stated in `https://github.com/earthrise-media/mining-detector` README. | HEAD 200. First 2.5 kB read. README read. |
| 17 | Global-scale mining polygons v2 | Maus et al., PANGAEA 942325 | Hand-drawn mine footprints, all commodities. | `https://doi.org/10.1594/PANGAEA.942325` | Polygons | 44,929 polygons worldwide. Peru share not counted. | Global. Not gold specific. | CC BY-SA 4.0 (record metadata). | Metadata JSON-LD read, HTTP 200. |

#### 2.3 Geochemistry

| # | Name | Provider | What it is | Access and exact URL | Format | Count | Coverage | Licence | How verified |
|---|---|---|---|---|---|---|---|---|---|
| 18 | Sedimentos de Quebrada (stream sediments, unified table) | INGEMMET, national geochemistry programme | Regional stream-sediment samples, campaigns 2000 to 2018, one row per sample with all analytes. | ArcGIS REST: `SERV_GEOQUIMICA_2022/MapServer/0` (maxRecordCount 2000) | JSON, GeoJSON, PBF | 28,184 points. 112 fields (about 85 analyte columns). | Andes and coast, lat -18.3 to -3.6, 20 regions. None in Madre de Dios, Loreto, Ucayali or San Martin. | No licence stated on the service. GEOCATMIN terms apply (section 3). | HTTP 200. Counts per element, statistics, 2 samples. |
| 19 | Geoquimica Sed. de Quebrada (older service, by campaign) | INGEMMET | Same programme split into 24 campaign layers plus a total. | ArcGIS REST: `SERV_GEOQUIMICA/MapServer/1` (total) and `/2` to `/25` (maxRecordCount 1000) | JSON, GeoJSON | Total 28,336. Largest campaigns: Franjas 1-2-3 (9,569), Franja 4 (3,425), Chaparra-Atico (3,148). | As row 18. | Copyright text "INGEMMET". No licence stated. | HTTP 200. Count on every sub-layer. |
| 20 | Atlas Geoquimico | INGEMMET, DRME | Processed anomalies and interpolated rasters for Au, Ag, Cu, Mo, Pb, Zn, Cr, Ni, Co, As, Hg. | ArcGIS REST: `SERV_ATLAS_GEOQUIMICO/MapServer` (gold anomalies layer 22, gold raster layer 23) | Points and raster layers | Gold anomalies 210. Arsenic 185. Mercury 217. Silver 179. | Peruvian Andes, UTM 18S. | Service text says the aim is "poner a libre disposición información geoquímica procesada". | HTTP 200. Counts on point layers. |
| 21 | Geoquimica de rocas BDG | INGEMMET | Rock and ore samples from INGEMMET projects. Results sit in an HTML text field or a linked spreadsheet. | ArcGIS REST: `SERV_GEOQUIMICA_2022/MapServer/10` (maxRecordCount 2000). A 3,941-point subset is at `SERV_METALOGENETICO/MapServer/9` | JSON, GeoJSON, PBF | 9,904 points. Inline results: 3,728 (gold in 2,340, arsenic in 3,222). Spreadsheet link: 7,519. Neither: 1,754. `REGISTRO`: Publicable 4,015, Revision 5,886. | lat -18.2 to -4.1. Whole-metre UTM. | No licence stated. | HTTP 200. Counts, statistics, 2 samples. |
| 22 | Geoquimica ANAP (rock samples in state-reserved prospecting areas) | INGEMMET | Rock samples with full multi-element columns. | ArcGIS REST: `SERV_GEOQUIMICA_2022/MapServer/7` (also `SERV_PROSPECCION_ANAP/MapServer/0`) | JSON, GeoJSON, PBF | 3,358 points. Gold reported: 2,597. As 3,356. Sb 3,284. W 3,358. Bi 3,358. Te 2,503. Hg 490. | Clustered in prospect areas. | Copyright text "INGEMMET". No licence stated. | HTTP 200. Counts, 2 samples. |
| 23 | Rocas y Menas: Campanas anteriores, GE27, GE33-A3 | INGEMMET | Older rock and ore campaigns with element columns. | ArcGIS REST: `SERV_METALOGENETICO/MapServer/8`, `/6`, `/7` | JSON, GeoJSON, PBF | 2,300 + 224 + 157. In layer 8: gold 1,205, As 1,297, Sb 1,152, W 1,517, Bi 1,308. | Mostly central and northern Peru. Layer 8 has UTM only; lat/long fields are empty. | No licence stated. | HTTP 200. Counts, 2 samples each. |
| 24 | Geoquimica de Suelos | INGEMMET | Soil samples, surface and deep. | ArcGIS REST: `SERV_GEOQUIMICA_2022/MapServer/3` (surface), `/4` (deep), `/2` (sequential), `/8` | JSON, GeoJSON, PBF | 931 surface. 381 deep. 97 sequential. 366 in layer 8. | A few study areas only. | No licence stated. | HTTP 200. Counts. Fields not inspected. |
| 25 | LITOGEOQUIMICA | INGEMMET, regional geology directorate | Whole-rock lithogeochemistry compiled from studies and theses. Has an `AU` column. | Direct file: `https://www.datosabiertos.gob.pe/sites/default/files/LITOGEOQUIMICA.csv` | CSV, semicolon separated, 5,840,858 bytes | Rows not counted. | National. | ODC-BY, stated on the dataset page. | HEAD 200. First 1.5 kB read (header and one row). |

Stream-sediment detail (row 18):

- Values are **text**. Not-analysed is `N.R.`. Below detection is written as `<5` or as a negative number such as `-5`.
- Samples with a reported value: Au 28,169. As 28,180. Sb 28,181. W 28,181. Bi 28,175. Ag 28,180. Cu, Pb, Zn, Mo 28,181 each. Hg 28,162. **Te only 12,021.**
- Gold above detection: 13,696 of 28,184 (49%).
- Gold method: fire assay with AAS for 25,038 samples. ETAAS for 3,146 (the China Geological Survey batch).
- Detection limits seen in the data (most common first):
  - Au: `<10` ppb (9,551 samples), `<5` ppb (3,948), `-5` ppb (595).
  - As: `<3` ppm (1,679). Sb: `<5` ppm (9,596), `<0.02` (277). W: `<10` ppm (9,264), `<0.1` (1,849), `<0.05` (647).
  - Bi: `<5` ppm (10,933), `<0.03` (879). Te: `<0.05` ppm (5,226), `<0.10` (998). Ag: `<0.2` ppm (9,080), `<0.01` (407).
  - Hg: `<0.01` ppm (5,239). Mo: `<1` ppm (1,327).
- Detection limits differ by campaign. The 2000 to 2003 "Franja" campaigns use the coarse limits. Later ICP-MS campaigns are much finer. About a third of samples are below detection for Sb, W and Bi.
- Labs: Ingemmet and SGS 12,996. SGS 9,926. China Geological Survey 3,146. Inspectorate 1,559. ALS 535.
- Useful metadata fields: `NOMBRE_PROYECTO`, `ANO_DEL_P`, `LABORATORIO`, `ANALISIS`, `ANALISIS_1`, `CUENCA`, `FRANJA_MET`, `N_BOLETIN`, `URL_BOLETIN` (handle link to the bulletin for 21,328 samples).

#### 2.4 Drilling

None found. Closest substitutes, both weak:

- Environmental permits for mining projects: `SERV_CERTIFICADO_AMBIENTAL/MapServer/0` (280 points), `/1` (644), `/2` (686). One point per permit, with project name and resolution date. These mark where exploration or mining was approved. They are not drillholes.
- `SERV_OTRAS_FUENTES/MapServer/36` "Pozos Petroleros": 13,813 oil wells from PERUPETRO. Not relevant to gold.

### 3. Licence notes

- **Plataforma Nacional de Datos Abiertos** (`https://www.datosabiertos.gob.pe`). The dataset pages for YACIMIENTOS MINEROS, MAPA METALOGENETICO, PEQUENA MINERIA and the regional geology set each show "Open Data Commons Attribution License" with a link to `http://opendefinition.org/licenses/odc-by/`.
- **GEOCATMIN viewer terms** (`https://geocatmin.ingemmet.gob.pe/geocatmin/`, shown on the entry page). INGEMMET keeps the intellectual property. Derived works are "authorized on condition that it refers to the INGEMMET". I read the terms. I did not click accept.
- **INGEMMET metadata catalogue**, record `e8844a43-a9b9-416d-9728-7c115bdab7e1` (small mining): use limitation is geological, mining and metallurgical study. Restriction code is copyright.
- **Occurrence layer 2** asks for prior authorisation from DRME before download. Treat it as restricted until INGEMMET confirms.
- **REINFO** has no licence and holds personal data. If used, request geometry and `TIPO_ACT` only.
- **USGS** tables: no licence named. Metadata says access and use constraints are none.

### 4. Not verified or blocked

- **USGS MRDS** (`https://mrdata.usgs.gov/mrds/`). Every HTTPS request timed out after 30 to 100 seconds (TLS connected, no reply). Tried the page, WFS, WMS, a search URL and robots.txt, several times over about 100 minutes. No Peru or gold counts obtained. The ScienceBase MRDS entry holds no data file.
- **USGS Major mineral deposits of the world** (OFR 2005-1294). ScienceBase item `662137e2d34e7eb9eb7f9445` has metadata only and points to `mrdata.usgs.gov`. Not reached. The record says locations may be "one or a few kilometers" off.
- **Other USGS global compilations** (sediment-hosted gold, global porphyry). ScienceBase searches returned nothing. Not verified.
- **MINEM website** (`https://www.minem.gob.pe/`, including the production statistics page linked from the open data portal). Timed out on every try. The MINEM bulletin collection on `https://www.gob.pe/institucion/minem/colecciones/6-boletin-estadistico-minero` was reached (208 items, PDF). It holds statistics, not coordinates.
- **MINEM REINFO web query** (`https://pad.minem.gob.pe/REINFO_WEB/Index.aspx`). Timed out.
- **MINEM mining units with coordinates and production.** Not found as open spatial data. The portfolio layer (row 6) and Yacimientos (row 1) are the nearest.
- **MINAM geoserver** (`https://geoservidor.minam.gob.pe/`). HTTP 403.
- **RAISG illegal mining 2020** (`https://www.raisg.org/en/download/illegal-mining/`). Redirects to a registration form. Manual: needs login.
- **INGEMMET GeoNetwork search.** Search endpoints returned errors. Only one record was read by id.
- **SEG and S&P lists.** Not open. Not probed. **Mindat.** Not probed.
- **Amazon Mining Watch and Maus polygons.** Peru feature counts not obtained (files too large for a probe).
- **File copies on the open data portal.** Only HEAD requests. I did not check that the XLSX rows match the REST layers.
- **Rock geochemistry spreadsheets.** 7,519 samples link to `.xlsx` files on `geocatminapp.ingemmet.gob.pe`. Not opened.
- **Code legends.** I did not find the legend for `T_YACIM` Roman numerals or for `CATEGORIA` (GM, MM, PM, MA).
- **Whether layer 0 of the metallogenic service is a subset of layer 1.** Not tested.
- **Deposit type split for gold in occurrence layer 0.** The server returned 504 on that query.

### 5. Gaps

- No open drillhole data.
- No commodity on REINFO, on the old artisanal register, or on the abandoned-workings layer.
- No validated occurrence layer for northern Peru. The south has layer 0. The north has only the unvalidated layer 2.
- Tellurium is missing for 57% of stream sediments. Old campaigns have coarse limits for Au, Sb, Bi and W.
- No stream sediments in the Amazon lowlands, which is where most placer and informal gold is.
- Deposit size is free text and present for about 10% of gold records.
- MRDS could not be checked, so no independent label set was confirmed.

### 6. Access notes for whoever builds the pipeline

- No pagination. Use `returnIdsOnly=true`, then POST `objectIds` in batches of 100 to 200.
- The server returned 502 and 504 for about ten minutes during this session, after a run of batch queries. Other probes may have been running at the same time. Go slowly and retry.
- Text encoding is damaged in some fields (for example the accented letters in `TIPO` and district names).
- Element values are strings. Parse `<x`, negative values and `N.R.` before use.
- Occurrence layers 0 and 2 do not overlap in space. Layer 0 is south of 10 S. Layer 2 is north of 10.3 S. Together they span the country.
- Overlap between sources (gold points only, measured from coordinates): 483 of 782 layer-0 occurrences lie within 1 km of a Yacimientos point. 110 of 537 layer-2 occurrences do. 358 of 1,514 small-mining samples lie within 1 km of a deposit or occurrence point.

### 7. What this means for a Peru gold model

Which Australian layer each dataset can replace:

| Western Australia layer | Peru replacement | Comment |
|---|---|---|
| State register of gold mines, deposits and occurrences (labels) | Rows 1, 4, 5 merged and de-duplicated. Row 2 and row 6 add nothing new but confirm status. | About 1,760 distinct gold sites. Has status and deposit type. Size only for about 120. |
| Extra labels | Row 11 (small-mining samples with gold assays) | Real gold workings with GPS coordinates. Biased to road access and to places INGEMMET crews visited. |
| Weak or positive-unlabelled evidence | Rows 12 to 16 | Many points, no commodity or machine-detected. Use with care. |
| Surface geochemistry | Row 18 (stream sediments). Rows 21 to 24 as support. | Stream sediments represent catchments, not points. Build catchment or distance-downstream features, not point grids. |
| Drilling | Nothing | This evidence layer has no Peru equivalent. |
| Validation set of large mines | Rows 7, 8, 9 | Small (16 to 52 Peru rows) but independent and well located. |

Bias flags:

- **Informal and artisanal points follow surface access.** They sit on roads, rivers and existing concessions. In Madre de Dios they are placers in river gravels, far from any bedrock source. Do not use placer points as bedrock gold labels.
- REINFO coordinates are self-declared for a legal process. Some will mark processing plants (3,757 are BENEFICIO) or an office location.
- Occurrence layer 2 is unvalidated literature data with coordinates rounded to seconds or minutes.
- Placers in Yacimientos (254 gold records) sit on a 0.01 degree grid. That is about 1 km, or two 500 m cells.

Deposit type matters more than in the Yilgarn. The Yilgarn model is orogenic gold. In the INGEMMET data only 46 gold records are labelled orogenic. Most Peruvian gold labels are veins of unstated type (418), placers (254), epithermal (207), intrusion-related (51), skarn and porphyry. A single "gold" label would mix several mineral systems with different controls. Train per deposit family, or at least drop placers and tag the rest.

**Bottom line on label count.** Peru offers about **1,760 distinct gold sites** from validated or semi-validated survey databases (2,562 raw points, about 2,020 distinct 500 m cells). Adding small-scale mining sample sites raises this to about **2,250 sites** (about 2,940 cells). That is roughly **13% to 16% of the 14,000 gold sites used in Western Australia**. Removing placers leaves roughly 1,400 to 1,900 (my estimate: 254 placer deposits and 85 placer occurrences taken out). Quality is lower than WA: about 29% of the raw points are unvalidated or rounded to about 1 km (537 + 196 of 2,562), operating status is blank for about half, size is missing for about 90%, and there is no drilling to confirm or reject cells. The REINFO register could add up to 18,842 extraction points, but gold cannot be confirmed for any of them from the open data and their locations follow access, not geology.

---

## Peru open data: geology and structure

Probed on 2026-12-30. Research and verification only. No bulk download was done.
Probe output is saved in `D:/earthmine_data/scratch/peru_probe/geology/` (about 20 MB).

### Summary

- Peru's geological survey, INGEMMET, runs a public ArcGIS Server (version 10.91) behind its GEOCATMIN portal. It answers without a login. Root: `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services`.
- The best open geological map is the **1:50,000 integrated map** (157,105 rock-unit polygons, 44,167 faults, 17,526 folds). It has clean fields for rock type, unit name and numeric age. It covers the Andes and coast but not the northern Amazon. Its own description says it is meant for machine-learning use.
- The **1:100,000 integrated map** (113,051 polygons, 34,753 faults, 302,400 contacts) covers the whole country (501 sheets). It has unit name and a text description but no age field.
- A **1:1,000,000 national map** (57,857 polygons, 3,889 structures) is the coarse fallback.
- Also verified: metallogenic belts (62 polygons, 23 belts), named regional fault systems (9,380 lines), neotectonic faults (7,268 lines), tectonic domains (48 polygons), Landsat spectral anomalies for clay and iron oxide (1,018 polygons), and the mining cadastre (68,989 polygons, updated daily).
- **Paging:** the big layers do not support `resultOffset`. You must page by `OBJECTID` ranges. Polygons are very detailed. 100 polygons at full detail came back as 8.7 MB. Adding `maxAllowableOffset=0.0005` cut 20 polygons from 49,689 vertices to 624. Use it.
- **Licence:** the GEOCATMIN terms allow use and derived works if INGEMMET is cited. INGEMMET keeps ownership. The terms are a click-through on the portal page. I did not click it. Someone should read and accept it before a bulk download.
- **Continental fallback** exists and is reachable: the Geological Map of South America 1:5M (8,601 polygons, 2,555 faults) on a Colombian Geological Survey server, and the same map through the Macrostrat API. The OneGeology portal is offline.

Short name used below: `R` = `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services`

### Verified datasets

All counts come from `query?where=1=1&returnCountOnly=true&f=json` on the day of the probe. All services returned HTTP 200. Provider is INGEMMET unless stated.

#### A. Geological maps (rock units)

| Name | What it is | Access and exact URL | Format | Count | Coverage and scale | Licence | How verified |
|---|---|---|---|---|---|---|---|
| Integrated geological map 1:50,000, layer "Litologia" | Rock-unit polygons. Fields: `UNIDAD` (unit name), `TIPO_UNIDAD` (rock class), `CTG_UNIDAD` (rank), `LITOLOGIA`, `LITO1`..`LITO5`, `DESCRIP`, `MODO_EMPLA`, `GRADO_META`, `E_MAX_MA`, `E_MIN_MA` (age in Ma), `SISTEMA_MAX/MIN`, `SERIE_MAX/MIN`, `PISO_MAX/MIN`, `HOJA`, `CODHOJA`, `REFERENCIA` | ArcGIS REST: `R/SERV_GEOLOGIA_50K_INTEGRADA/MapServer/7` | JSON, GeoJSON, PBF | 157,105 polygons. OBJECTID 1 to 157105, no gaps | 1:50,000. 1,092 quarter-sheets present out of 1,962 in the sheet index. Extent about lon -81.5 to -68.8, lat -18.4 to -3.0. No data near Iquitos | GEOCATMIN terms (see Licence section). WFS access constraint reads "Referencia" | Service and layer metadata, count, 3 sample rows, group-by statistics, 100-feature GeoJSON pull, bounding-box counts |
| Integrated geological map 1:100,000, layer "Geología" | Rock-unit polygons. Fields: `CODI`, `NAME` (map label, for example Ki-g), `UNIDAD` (unit name), `DESCRIP` (lithology text), `HOJA`. **No age field.** Age is only in the label code | ArcGIS REST: `R/SERV_GEOLOGIA_100K_INTEGRADA/MapServer/6` | JSON, GeoJSON | 113,051 polygons. OBJECTID 1 to 118826 with gaps | 1:100,000. Whole country, 501 sheets | Same terms. WFS constraint reads "referencial" | Metadata, count, samples, statistics, 100-feature GeoJSON pull |
| Same service, layer "Contactos" | Geological contact lines | `R/SERV_GEOLOGIA_100K_INTEGRADA/MapServer/5` | JSON, GeoJSON | 302,400 lines | 1:100,000, national | Same | Count, `DESCRIP` statistics |
| National geological map 1:1,000,000, layer "Litología" | Coarse polygons. Fields: `CODI_M`, `NAME_M` (label), `DESCRIP_M` (age plus setting, for example "Cretáceo superior - plutones") | ArcGIS REST: `R/SERV_GEOLOGIA_AUX/MapServer/17` | JSON, GeoJSON | 57,857 polygons. OBJECTID 58257 to 116113 | 1:1,000,000, national | Same. WFS constraint reads "Publico referencial" | Metadata, count, samples, statistics |
| Tectonostratigraphic map 1:250,000 | Polygons with `UNIDAD`, `NAME`, `ETIQUETA`, `AMBIENTE` (tectonic setting and age, 66 classes) | ArcGIS REST: `R/SERV_METALOGENETICO_250k/MapServer/1` | JSON, GeoJSON | 82,292 polygons | 1:250,000, 64 sheets | Same | Metadata, count, 3 samples, statistics |
| Per-sheet shapefile zips, 100k integrated | One zip per 100k sheet | Direct file: `https://geocatminapp.ingemmet.gob.pe/complementos/descargas/Mapas/GeologiaIntegrada/<sheet>.zip`. Links are in field `LINK_GEO_INTEGRADA` of `R/SERV_MAPAS_GEOLOGICOS/MapServer/3` | zip | `08g.zip` = 16,479,717 bytes. `27n.zip` = 75,703,685 bytes | Per sheet. Files dated 2018 | Same terms | HTTP HEAD on two files, both 200 |
| Sheet index and download links | Index polygons for 100k and 50k sheets with status and links | `R/SERV_MAPAS_GEOLOGICOS/MapServer` layers 1, 2, 3, 5, 13, 14, 15 | JSON, GeoJSON | Layer 3: 389. Layer 5: 501. Layer 13: 656. Layer 14: 490. Layer 15: 1,962 | National | Same | Metadata, counts, samples |

#### B. Faults, folds, structure

| Name | What it is | Access and exact URL | Format | Count | Coverage and scale | Licence | How verified |
|---|---|---|---|---|---|---|---|
| Faults 1:50,000 | Lines. Fields: `TIPO`, `CINEMATICA`, `NOMBRE`, `SISTEMA`, `RUMBO`, `VERGENCIA`, `EDAD_REL`, `EDAD_NUM`, `REFERENCIA`, `HOJA` | `R/SERV_GEOLOGIA_50K_INTEGRADA/MapServer/2` (same data at `R/SERV_GEOLOGIA_FALLAS/MapServer/5`) | JSON, GeoJSON, PBF | 44,167 lines | Same cover as 50k map | GEOCATMIN terms | Count, samples, statistics |
| Folds 1:50,000 | Fold axes. Fields: `TIPO`, `SIMETRIA`, `NOMBRE`, `VERGENCIA` | `R/SERV_GEOLOGIA_50K_INTEGRADA/MapServer/3` | same | 17,526 lines | Same | Same | Count, statistics |
| Dikes 1:50,000 | Dike lines. Fields: `TIPO`, `LITOLOGIA` | `R/SERV_GEOLOGIA_50K_INTEGRADA/MapServer/5` | same | 7,650 lines | Same | Same | Count, statistics |
| Field observation points 1:50,000 | Points with strike, dip, rock type, unit | `R/SERV_GEOLOGIA_50K_INTEGRADA/MapServer/0` | same | 127,908 points | Same | Same | Count, field list |
| Faults 1:100,000 | Lines. Field `DESCRIP` has 14 classes: normal 14,583, lineament 7,548, inferred 5,796, reverse 2,216, strike-slip about 1,480 | `R/SERV_GEOLOGIA_100K_INTEGRADA/MapServer/3` | JSON, GeoJSON | 34,753 lines | National | Same | Count, statistics |
| Folds 1:100,000 | Fold axes, 11 classes | `R/SERV_GEOLOGIA_100K_INTEGRADA/MapServer/4` | JSON, GeoJSON | 11,085 lines | National | Same | Count, statistics |
| Bedding symbols 1:100,000 | Strike and dip symbols stored as short lines | `R/SERV_GEOLOGIA_100K_INTEGRADA/MapServer/2` | JSON, GeoJSON | 58,205 | National | Same | Count |
| Structures 1:1,000,000 | Faults and lineaments, 15 classes | `R/SERV_GEOLOGIA_AUX/MapServer/16` (also `R/SERV_GEOLOGIA_FALLAS/MapServer/0`) | JSON, GeoJSON | 3,889 lines | National | Same | Count, statistics |
| Regional fault systems | Named systems. Fields: `DESCRIP`, `NOMBRE`, `SISTEMA` (79 systems), `CINEMATICA`, `REFERENCIA` | `R/SERV_GEOLOGIA_REGIONAL/MapServer/8` | JSON, GeoJSON, PBF | 9,380 lines | National, regional scale | Same | Count, samples, statistics |
| Transfer zones | Major cross-structures and structural corridors | `R/SERV_GEOLOGIA_REGIONAL/MapServer/10` | same | 44 lines | National | Same | Count, field list |
| Tectonic domains | Polygons. Fields: `NOMBRE`, `DOMINIO` | `R/SERV_GEOLOGIA_REGIONAL/MapServer/11` | same | 48 polygons | National | Same | Count, 3 samples |
| Neotectonic (Quaternary) faults | Lines with kinematics, slip rate, last movement | `R/SERV_NEOTECTONICO/MapServer/1` | same | 7,268 lines | National | Same | Count, field list |
| Metallogenic map structures | Fault lines and 287 circular structures | `R/SERV_METALOGENETICO/MapServer/2` | same | 1,938 lines | National | Same | Count, statistics |
| Regional faults table (no geometry) | CSV of the regional fault attributes only. The `Shape` column just says "Polyline" | Direct file: `https://www.datosabiertos.gob.pe/sites/default/files/FALLAS%20REGIONALES.csv` | CSV | 1,940,924 bytes | National | Open Data Commons Attribution License, stated at `https://www.datosabiertos.gob.pe/dataset/geolog%C3%ADa-regional-litogeoqu%C3%ADmica-petrograf%C3%ADa-geocronolog%C3%ADa-fallas-regionales-estratigraf%C3%ADa` | HTTP HEAD 200, first 1,500 bytes read |

#### C. Metallogenic belts, intrusions, alteration

| Name | What it is | Access and exact URL | Format | Count | Coverage and scale | Licence | How verified |
|---|---|---|---|---|---|---|---|
| Metallogenic belts ("Franja Metalogenética") | Polygons. Fields: `FRANJA` (belt number I to XXIII), `TIPO` (deposit style and age), `ETIQUETA` | `R/SERV_METALOGENETICO/MapServer/4` | JSON, GeoJSON, PBF | 62 polygons, 23 belts | National. Layer text gives scale 1:3,000,000 | GEOCATMIN terms. The spreadsheet copy on the open-data portal is under Open Data Commons Attribution License (`https://www.datosabiertos.gob.pe/dataset/mapa-metalogen%C3%A9tico`) | Count, all 62 attribute rows read |
| Intrusive bodies (no separate layer) | Filter the geology layers. 50k: `TIPO_UNIDAD` = Plutónica (12,760), Subvolcánica (3,181), plus spelling variants. 1M: 24 `DESCRIP_M` classes with plutons or porphyries (6,548 polygons) | Same URLs as section A | same | See left | Same as parent map | Same | Group-by statistics |
| Geochronology points | Dated samples with method, age, rock type | `R/SERV_GEOLOGIA_REGIONAL/MapServer/4`. CSV copy: `https://www.datosabiertos.gob.pe/sites/default/files/GEOCRONOLOG%C3%8DA.csv` (1,616,737 bytes) | JSON, GeoJSON, CSV | 4,466 points | National | REST: GEOCATMIN terms. CSV: Open Data Commons Attribution License | Count, field list, HEAD |
| Spectral anomalies (alteration proxy) | Polygons from Landsat. `TIPO`: Arcillas (clays) 418, Óxidos (iron oxides) 402, both 198 | `R/SERV_ANOMALIA_ESPECTRAL/MapServer/0` | JSON, GeoJSON | 1,018 polygons over 222 sheets | lon -81.3 to -68.9, lat -18.3 to -3.6. Not full cover | GEOCATMIN terms | Count, samples, statistics |
| ASTER products (display only) | 8-bit colour mosaics: ASTER bands 9-3-1 (30 m) and quartz, carbonate, mafic index (90 m) | `R/PRODUCTO_SATELITAL/MD_ASTER_931/ImageServer` and `R/PRODUCTO_SATELITAL/MD_QICIMI/ImageServer` | Image service | 3 bands each | Peru | GEOCATMIN terms | Service metadata only |
| INGEMMET AI prospectivity rasters | Existing model outputs. One is gold: "Au_IRD_BLEND_percentiles" for the central coastal belt | `R/SERV_Prospectividad_Minera_con_IA/MapServer` | Raster layers in a map service | 30 layers, no feature layers | Parts of Peru only | GEOCATMIN terms. Spreadsheet on open-data portal: Open Data Commons Attribution License | Service metadata, layer list |

#### D. Mining cadastre (commercial layer only)

| Name | What it is | Access and exact URL | Format | Count | Coverage and scale | Licence | How verified |
|---|---|---|---|---|---|---|---|
| Mining cadastre | Concession polygons. Fields: `CODIGOU`, `CONCESION`, `LEYENDA`, `D_ESTADO`, `SUSTANCIA`, `HECTAGIS`, `FEC_DENU`, `FECHA_ACTUALIZACION`, plus holder name and address | `R/SERV_CATASTRO_MINERO_WGS84/MapServer/0` | JSON, GeoJSON, PBF | 68,989 polygons. Titled 43,273. In process 19,122. Extinct 2,757. Blocked 1,504. Other 2,333. Metallic 55,448. Non-metallic 13,537. OBJECTID 101858 to 218854 | National. All rows show today's update date | GEOCATMIN terms. The service text says the data is for reference and consultation only | Count, per-class counts, 2 sample rows |
| Mining rights by department (table) | Summary spreadsheet, no geometry | `https://www.datosabiertos.gob.pe/sites/default/files/DATASET1.xlsx` | xlsx | 12,600 bytes | National summary | Open Database License (ODbL), stated at `https://www.datosabiertos.gob.pe/dataset/derechos-mineros-ubicados-por-departamento-nivel-nacional` | Page read, HEAD 200 |

#### E. Continental fallback

| Name | Provider | What it is | Access and exact URL | Format | Count | Coverage and scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| Geological Map of South America 2019 | CGMW, Colombian Geological Survey (SGC), Geological Survey of Brazil. Hosted by SGC | Layer 69 chronostratigraphic units (`UNIT_CODE`, `PERIOD_MAX`, `PERIOD_MIN`, `ROCK_TYPE`, `TYPE`). Layer 67 faults. Layer 66 folds | ArcGIS REST: `https://srvags.sgc.gov.co/arcgis/rest/services/Mapa_Geologico_Sur_America/GeologicalMapSouthAmerican/MapServer` | JSON, GeoJSON | 8,601 polygons, 2,555 faults, 260 folds. In a Peru box: 1,282 polygons, 377 faults, 45 folds. maxRecordCount 40,000 | South America, 1:5,000,000 | No open licence. The ArcGIS item points to SGC terms at `https://miig.sgc.gov.co/Paginas/PaginaAcercaMiig.aspx`. Those say SGC owns the data and must be credited. Citation is requested | Service metadata, counts, bounding-box counts, sample row |
| Macrostrat map API | Macrostrat (University of Wisconsin) | Point lookup of map units. At Cusco it returned the South America 2018 map (source 1087) and a world map | API: `https://macrostrat.org/api/v2/geologic_units/map?lat=<lat>&lng=<lng>` | JSON | Source 1087 has 8,599 features | Global | Response field says CC-BY 4.0 | One point query, HTTP 200, 1,336 bytes. Source record read |
| World geological map (CGMW) held by INGEMMET | INGEMMET copy of a CGMW world map | Layer 11 onshore units, layer 7 structures | `R/SERV_GEOLOGIA_MUNDIAL/MapServer` | JSON, GeoJSON | 10,743 polygons worldwide. Only 62 in a Peru box | World, very coarse | GEOCATMIN terms. Original CGMW licence not stated | Metadata, counts, 3 samples |

### Paging plan (tested)

- `maxRecordCount` is 2,000 on the 50k, regional, metallogenic and cadastre services. It is 1,000 on the 100k, 1M, fault-compilation and spectral services.
- `resultOffset` fails on the 50k, 100k, 1M, belt and cadastre layers. The server answered error 400, "Pagination is not supported". Only `SERV_GEOLOGIA_FALLAS` layer 5 reports pagination support.
- What works: `returnIdsOnly=true` returns every OBJECTID in one call (157,105 ids in 988,676 bytes for the 50k map). Then query by ranges, for example `where=OBJECTID>=1 AND OBJECTID<=250`.
- `f=geojson&outSR=4326` works and returns lon/lat.
- Polygons are heavy. 100 polygons with all fields: 8,656,399 bytes for 50k and 7,433,216 bytes for 100k (about 2.5 MB gzipped on the wire, 3.6 seconds each). These two test pulls went over the 5 MB guide once unpacked.
- `geometryPrecision=5` cut 20 polygons from 2,072,018 to 1,084,257 bytes. Adding `maxAllowableOffset=0.0005` (about 55 m) cut them to 15,811 bytes and from 49,689 to 624 vertices. For 500 m cells that is enough.
- Group-by statistics work on geology layers but results are capped at `maxRecordCount`. They failed on the cadastre layer (error 400). `returnDistinctValues` worked there.
- WFS: `GetCapabilities` and `resultType=hits` work. `count` with GML output works. `outputFormat=GEOJSON` returned an empty collection. Use REST, not WFS.
- WMS and WFS endpoints follow the pattern `https://geocatmin.ingemmet.gob.pe/arcgis/services/<SERVICE>/MapServer/WMSServer` and `/WFSServer`. Checked for the 50k, 100k, 1M, metallogenic and cadastre services (all HTTP 200).

### Licence

- **GEOCATMIN terms.** Shown on `https://geocatmin.ingemmet.gob.pe/geocatmin/` as a click-through before entering the viewer. Key phrase: "creation of works derived from the system and data are authorized" on condition that INGEMMET is referenced. The terms also say INGEMMET owns the data, gives no warranty, and can end the licence if terms are broken. Copying or reselling the software is banned. I read the terms but did not click accept. The REST services answer without it.
- **No licence is stated inside the REST service metadata.** `copyrightText` is just "INGEMMET". The ISO metadata record I read lists the constraint type as "license" but names no licence.
- **Open-data portal (datosabiertos.gob.pe).** INGEMMET tables there carry Open Data Commons Attribution License or ODbL. But these are attribute tables only. The geological map itself is not on that portal (search for "geologico" returned no results).
- **SGC South America map.** Terms are restrictive (SGC ownership, credit required, changes limited). Treat as "cite and do not redistribute" until checked.

### Not verified or blocked

- `R/DGAR/SERV_NEOTECTONICA_FALLAS` and folder `R/GEOCATMIN_SOCIAL`: error 499 "Token Required". Manual: needs login.
- Bulk download menu inside the GEOCATMIN viewer (news item says cadastre download by UTM zone exists): sits behind the terms click-through. Not opened.
- Base URL for the per-sheet 1:50,000 shapefile zips. The index layer only gives file names such as `27-r2.zip`. Three guessed folders returned 404.
- 1:50,000 geodatabase packages (`.mpk`) attached to INGEMMET GeoNetwork records, for example `https://metadatos.ingemmet.gob.pe:8443/geonetwork/srv/api/records/6675ab7f-18ca-4ab2-8966-71b4f6cbec19/attachments/28x1_50k.mpk`: HEAD returned 200 but no size. Not downloaded. The catalogue search API returned an empty body.
- OneGeology portal: its status page says the portal is unavailable. `portal.onegeology.org` failed the TLS certificate check. The catalogue at `hosted-metadata.bgs.ac.uk` lists 3 Peru records, but the registered WMS (`.../SERV_GEOLOGIA/MapServer/WMSServer`) is dead (HTTP 499, and REST says service not found).
- Geological Survey of Brazil servers (`geoportal.sgb.gov.br`, `geoservicos.sgb.gov.br`): reachable, but I found no South America map layer there. Only Brazil layers.
- USGS South America geology shapefile (`certmapper.cr.usgs.gov/.../geo6ag.zip`): HTTP 403.
- Total download size of the full maps: not measured. Per-polygon size varied from about 3.6 KB to 86 KB in my samples.
- Whether the 50k and 100k maps overlap cleanly or disagree at the edge of 50k cover: not tested.
- Spelling and coding of class values is messy (for example `TIPO_UNIDAD` has "Plutónica", "Plutónico", "Intrusivo"; 50k fault `TIPO` mixes numeric codes and text). I did not find the code dictionary.
- The 100k service description text still says "27 maps". The layer has 501 sheets. I trust the counts, not the text.
- Hydrothermal alteration maps as mapped polygons from field work: none found. Only the Landsat anomaly layer and ASTER display mosaics.

### What this means for a Peru gold model

| Australian layer | Peru replacement | Notes |
|---|---|---|
| Geological map rock units (lithology, age) | 50k "Litologia" where it exists, else 100k "Geología" | 50k has numeric age and split lithology fields. 100k needs the label code parsed to get age. Tested gold districts all have 50k cover: Pataz, La Rinconada, Huepetuhe, Nazca-Ocoña, Yanacocha |
| Faults | 50k faults plus 100k faults, plus regional fault systems for "distance to major structure" | 100k has a clean 14-class type field. About 7,500 of the 100k lines are lineaments and 2,677 are arrow symbols. Filter them |
| Contacts | 100k "Contactos" (302,400 lines) | The 50k service has no contact layer. Derive contacts from polygon edges there. Drop non-geology classes (rivers, lakes, borders) |
| Folds | 50k and 100k fold axes | New feature not in the Yilgarn set. Useful for sediment-hosted orogenic gold in the Eastern Cordillera |
| Intrusions | Filter of rock units by class | Good for intrusion-related and Pataz-style gold |
| Regolith | No match found in this topic | Quaternary cover classes in the 50k map (52,707 "Sedimento" polygons) can stand in as a cover mask |
| Extra, Peru only | Metallogenic belts, tectonic domains, tectonostratigraphic 250k | Belts I, II and III are the orogenic and intrusion-related gold belts. Belt polygons were drawn using known deposits, so using them as a feature leaks label information. Use them for stratified validation or as a region mask, not as a model input |
| Alteration | Landsat spectral anomaly polygons | Partial cover and coarse. Better to compute alteration indices from raw ASTER or Sentinel-2 (other topic) |
| Commercial layer | Mining cadastre | Daily update. Drop holder name and address fields at download. They are personal data |

Missing or weak:

- No single national file. Everything must be pulled through paged REST queries, or sheet by sheet.
- No 50k map for the northern Amazon lowlands. Low impact for hard-rock gold. Placer gold in Madre de Dios is covered.
- Two map scales must be merged. Class names differ between them. A crosswalk table is needed.
- No explicit open licence on the map services. Attribution to INGEMMET is the stated condition. Redistribution of raw data in a commercial product should be checked with INGEMMET.
- Peru gold is mostly epithermal, porphyry-related and intrusion-related, not only orogenic. Labels and features should be split by deposit style using the belt and deposit-type fields. A Yilgarn-trained model will not transfer directly.
- INGEMMET already publishes its own AI prospectivity rasters, including one for gold. Use them as a benchmark only.

---

## Peru gold: open geophysics, elevation and satellite data

Probed on 2026-12-30. Research and verification only. Nothing was bulk downloaded.
Probe output is in `D:/earthmine_data/scratch/peru_probe/geophysics/`.

### 1. Summary

- **Peru has no open equivalent of the Western Australia 80 m magnetic and gravity grids.** INGEMMET publishes its airborne magnetic maps only as coloured pictures (RGB, 8-bit), not as numbers. They come from surveys flown in 1971 and 1975 with flight lines 1 to 2.5 km apart. They cover the eastern lowlands and strips of the south. The northern and central Andes are blank.
- **No open radiometric (K, Th, U) data was found for Peru at all.** There is no global fallback for radiometrics.
- **The best open magnetic grid is EMAG2 v3 (NOAA), 2 arc-minute, about 3.7 km.** That is 46 times coarser than 80 m. I read a small window over Peru. The 4 km altitude grid has no data in 67% of a Cajamarca to La Libertad box, 25% of a central Andes box, 18% of a southern box and 0.2% of an Amazon box. The onshore data comes from one compiled source (code 19, "Getech").
- **Gravity is a little better but still regional.** INGEMMET serves 7,659 gravity stations with Bouguer values (Fukao et al. 1999). That is one station per about 168 km2, a mean spacing of about 13 km (using Peru's land area of about 1.285 million km2, a general figure I did not probe). GGMplus (Curtin) gives a 220 m grid with direct tile URLs, but its own readme says detail finer than about 10 km is computed from topography, not measured. WGM2012 (BGI) is 2 arc-minute; I could not find a direct file URL and BGI terms are non-commercial.
- **Elevation is fully solved.** Copernicus DEM GLO-30 tiles are public on AWS with no login (40 MB for the tile I tested). SRTM 1 arc-second tiles are also public on AWS.
- **Satellite alteration data is the strongest open layer for Peru.** Sentinel-2 (10 to 20 m) is directly readable from AWS with no login. Landsat and ASTER L1T (15 to 90 m) are readable from Microsoft Planetary Computer using a token that the service hands out with no login. INGEMMET also publishes two ready-made products: Landsat iron-oxide and clay anomaly polygons for 222 map sheets, and a 90 m ASTER quartz / carbonate / mafic index mosaic (picture only).
- **Needs a login, so not usable under the rules:** ASTER Global Emissivity (AG100), EMIT mineral maps, ASTER GDEM (all NASA Earthdata), WDMAM magnetic grid (site now says sign in), OpenTopography (API key).
- **Licence wording.** A quoting limit applies to this report, so licence terms are given in my own words with the URL where they are stated, plus exact licence field values (for example `cc-by-4.0`, `Publico`). One clause is quoted exactly because it matters most: the BGI non-commercial term (section 3).

### 2. Verified datasets

Resolution at Peru's latitude: 1 arc-second is about 31 m, 2 arc-minutes is about 3.69 km north-south and 3.65 km east-west at 10 degrees south.

#### 2a. Peruvian sources (INGEMMET)

| Name | Provider | What it is | Access and exact URL | Format | Size or count | Coverage and scale | Licence (where stated) | How I verified it |
|---|---|---|---|---|---|---|---|---|
| SERV_AEROMAGNETIICO | INGEMMET (GEOCATMIN) | Airborne magnetic maps: total field, reduced to pole, analytic signal. Pictures only. | ArcGIS ImageServer. `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_AEROMAGNETIICO/ImageServer` (add `?f=json`; `exportImage` works) | RGB image, 3 bands, unsigned 8-bit. Not magnetic values. | 7 rasters: CampoTotalHuanuco, CampoTotalSelva, CampoTotalSur, ReducidoAlPoloHuanuco, ReducidoAlPoloSur, SenalAnaliticaHuanuco, SenalAnaliticaSur | Three blocks: "Sur" lon -76.7 to -68.9, lat -18.8 to -13.2; "Huanuco" lon -76.4 to -75.5, lat -9.9 to -8.9; "Selva" lon -79.1 to -67.4, lat -14.7 to 0.6. Pixel 63.5 m (Selva 212 m), but flown 1975 at 2.5 km line spacing and 5,791 m altitude (1971 block SW of Cusco at 1 km spacing). Preview images show the northern and central Andes blank. | Service text gives only a copyright line (INGEMMET cooperation). No licence stated on the service. | HTTP 200 on `?f=json`. `query?where=1=1&returnCountOnly=true` returned count 7. Read names and footprints. Exported two small PNG previews (124 KB and 144 KB) and looked at them. |
| SERV_GEOFISICA | INGEMMET (GEOCATMIN) | Geophysics map service: gravity stations, Bouguer contours, Bouguer raster, Moho contours and raster, magnetotelluric stations | ArcGIS MapServer. `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_GEOFISICA/MapServer` | Feature layers (JSON, geoJSON, PBF); raster layers are draw-only | Layer 4 gravity points: 7,659. Layer 3 Bouguer contours every 25 mGal: 117. Layer 7 Moho contours: 178. Layer 1 MT stations: 178. Layer 0 local gravity (geothermal, Tacna): 114. Max 2,000 records per request; no paging (use OBJECTID ranges). | Gravity points span lon -81.27 to -69.03, lat -18.22 to -3.48. Bouguer values -452.5 to 124.8 mGal. Mean station spacing about 13 km. Moho from interpolated regional seismic data. | ArcGIS Online item for this service has licence field `Publico`. `https://www.arcgis.com/sharing/rest/content/items/798746290b574576bc685e6267b6bf0d?f=json` | HTTP 200. Counted each layer with `returnCountOnly=true`. Pulled 3 sample records per layer. Ran a statistics query for min and max. |
| Anomalias Bouguer del Peru (hosted copy) | INGEMMET (ArcGIS Online) | Same 7,659 gravity stations with station height, observed gravity and Bouguer anomaly | ArcGIS FeatureServer. `https://services1.arcgis.com/IOnDXYLCAWAfoO54/arcgis/rest/services/Anomalias_Bouguer_del_Peru/FeatureServer/0` (twin: `.../Gravimetria/FeatureServer/0`) | Points. Fields: point, XX, YY, height, Grav_mgal, Boug_mgal, locacion | 7,659 points | All Peru, along roads. Source: Fukao et al. 1999. | Item licence field says public access, for reference use (`Acceso publico Uso referencial`). Item `0d477e52115849d2a65177997c2c5ada`. | HTTP 200. Count query returned 7,659. Read 2 sample records. |
| SERV_GEOTERMICO_GEOFISICA | INGEMMET (GEOCATMIN) | Local geothermal geophysics in the far south: gravity, MT resistivity slices, local reduced-to-pole magnetics | ArcGIS MapServer. `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_GEOTERMICO_GEOFISICA/MapServer` | Feature and draw-only raster layers | 70 layers | Small areas only (Ticsani, Tutupaca, Kovire, Casiri and others in Moquegua and Tacna) | Copyright line INGEMMET. No licence stated. | HTTP 200. Read the layer list. Not counted layer by layer. |
| SERV_ANOMALIA_ESPECTRAL | INGEMMET (GEOCATMIN) | Ready-made alteration product: iron-oxide and clay spectral anomalies from Landsat 7 and Landsat 8, by principal components. Qualitative. | ArcGIS MapServer. `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_ANOMALIA_ESPECTRAL/MapServer/0` (hosted twin: `https://services1.arcgis.com/IOnDXYLCAWAfoO54/arcgis/rest/services/Anomalias_Espectrales/FeatureServer/0`) | Polygons. Fields: QDR_CODIGO, QDR_NOMBRE, TIPO, VALOR | 1,018 multi-polygons across 222 map sheets: 418 clay, 402 oxide, 198 oxide plus clay | lon -81.3 to -68.9, lat -18.3 to -3.6. Service text says all of Peru except the jungle. 30 m source imagery. | Copyright line INGEMMET. Hosted item has an empty licence field. No licence stated. | HTTP 200. Count query returned 1,018 on both copies. Grouped count by TIPO. Distinct sheet query returned 222. |
| MD_QICIMI | INGEMMET (GEOCATMIN) | Ready-made ASTER thermal index mosaic: quartz, carbonate and mafic indices shown as red, green, blue | ArcGIS ImageServer. `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/PRODUCTO_SATELITAL/MD_QICIMI/ImageServer` | RGB image, unsigned 8-bit. Capabilities include Download. | 15 catalogue rasters: 10 primary blocks plus 5 overviews | 90.5 m pixel. Blocks span lon -81.5 to -68.5, lat -18.5 to -3.3. Visible scene striping. | Copyright line INGEMMET. No licence stated. | HTTP 200. Count 15. Read block footprints. Exported one 600 by 600 preview (855 KB) and looked at it. |
| MD_ASTER_931 and MD_ASTERB3 | INGEMMET (GEOCATMIN) | ASTER band 9-3-1 colour mosaic and band 3 mosaic | `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/PRODUCTO_SATELITAL/MD_ASTER_931/ImageServer` and `.../MD_ASTERB3/ImageServer` | 8-bit images | 31 and 34 catalogue rasters | 30 m and 15 m pixels | No licence stated on the services. A related INGEMMET ASTER catalogue item on ArcGIS Online carries a non-commercial licence. | HTTP 200. Count queries. |

#### 2b. Global magnetic, gravity and crust

| Name | Provider | What it is | Access and exact URL | Format | Size or count | Coverage and scale | Licence (where stated) | How I verified it |
|---|---|---|---|---|---|---|---|---|
| EMAG2 v3 | NOAA NCEI | Global magnetic anomaly grid. Two versions: at 4 km altitude ("UpCont") and at sea level (oceans and coasts only). Plus source-code and error grids. | Direct files. `https://www.ngdc.noaa.gov/geomag/data/EMAG2/EMAG2_V3_20170530/EMAG2_V3_20170530_UpCont.tif`, `..._Sealevel.tif`, `..._Code.tif`, `..._Error.tif`, and `EMAG2_V3_20170530.zip` (CSV) | GeoTIFF float32, uncompressed, 128 by 128 internal tiles, 10800 by 5399, longitudes 0 to 360. Range requests work. | UpCont.tif 239,593,097 bytes. Zip 1,167,583,749 bytes. | Global, 2 arc-minute, about 3.69 km. 46 times coarser than 80 m. Peru box (lon -81.5 to -68.5, lat -18.5 to 0): UpCont 12.7% no data, sea-level grid 60.4% no data. Northern Andes box 66.8% no data. Central box 25.2%. Southern box 17.8%. Amazon box 0.2%. | NCEI metadata says the product is not subject to copyright protection in the United States. `https://www.ncei.noaa.gov/access/metadata/landing-page/bin/iso?id=gov.noaa.ngdc.mgg.geophysical_models:EMAG2_V3` | Directory listing HTTP 200. HEAD for sizes. Parsed the TIFF header by range request. Fetched a 24-tile window from three grids (1.57 MB each) and counted no-data cells and source codes. |
| GGMplus | Curtin University and TU Munich | Gravity acceleration, gravity disturbance, deflections, quasigeoid at the land surface | Direct tiles. `https://ddfe.curtin.edu.au/gravitymodels/GGMplus/data/dg/S15W075.dg` (pattern: folder `dg`, `ga`, `xi`, `eta`, `geoid`; name is the south-west corner in 5 degree steps) | Raw binary, big-endian. `dg` int16, 0.1 mGal. `ga` int32. 2500 by 2500 per tile, rows south to north. | `dg` tile 12,500,000 bytes. `ga` tile 25,000,000 bytes. 14 tiles cover lat -20 to 0, lon -85 to -65 (rows S05 and S10: W085, W080, W075, W070; rows S15 and S20: W080, W075, W070). `dg.zip` for the world 4,177,039,135 bytes. | 0.002 degree, about 221 m. 2.8 times coarser than 80 m on paper. The readme says detail under about 10 km comes from modelling topography at fixed density, not from measurements. | Readme says the model is freely available and carries a no-liability disclaimer. No formal licence. `https://ddfe.curtin.edu.au/gravitymodels/GGMplus/GGMplus_readme.dat` | Directory listing HTTP 200. Read the readme and tile list. HEAD on two Peru tiles and the zip. |
| Sandwell and Smith marine gravity V34.1 | Scripps (UCSD) | Free-air gravity and vertical gravity gradient from satellite altimetry | Direct files. `https://topex.ucsd.edu/pub/global_grav_1min/grav_34.1.nc` (also `curv_34.1.nc`, `grav_error_34.1.nc`) | netCDF | grav_34.1.nc 627,693,146 bytes | Global, 1 arc-minute, about 1.8 km. An ocean product: the readme describes sea-surface altimetry only and masks data within 3 km of land. | No licence stated in the directory or readme. | Directory listing HTTP 200. Read README_V34.txt. HEAD for size. |
| XGM2019e_2159 | ICGEM (GFZ) | Global gravity field model as spherical harmonic coefficients, to degree 2190 | Direct file. `https://icgem.gfz.de/getmodel/zip/eeb03971cf6e533e6eeb6b010336463286dcda0846684248d5530acf8e800055/XGM2019e_2159.zip` | Coefficients (`.gfc`), not a grid | Zip 86,577,584 bytes. gfc 280,962,214 bytes. | Global. Needs synthesis software or the ICGEM web form to make a Bouguer grid. | No licence stated on the model table page. | Model table page HTTP 200. HEAD on both files. |
| CRUST1.0 | Laske, Masters, Ma, Pasyanos (UCSD) | Global crust model: Moho depth, crust and sediment thickness | Direct files. `https://igppweb.ucsd.edu/~gabi/crust1/depthtomoho.xyz.zip`, `.../crsthk.xyz.zip`, `.../sedthk.xyz.zip`, `.../crust1.0.tar.gz` | ASCII lon, lat, value | 282,753; 267,130; 227,804; 1,155,392 bytes | Global, 1 degree, about 111 km. One value covers about 48,000 cells of 500 m. | No licence stated. The page asks for a citation. | Page HTTP 200. HEAD on four files. |
| LITHO1.0 | Pasyanos, Masters, Laske, Ma | Global lithosphere model including lithosphere-asthenosphere boundary depth | Direct file. `https://igppweb.ucsd.edu/~gabi/litho1/litho1.0.tar.gz` | Model files with access code | 12,419,118 bytes | Global, about 1 degree node spacing | No licence stated. | Page HTTP 200. HEAD for size. |
| South America crustal thickness (Rivadeneyra-Vera et al. 2019) | Zenodo record 2604359 | Moho depth grid for South America from receiver functions, plus station compilations | Direct file. `https://zenodo.org/api/records/2604359/files/Moho_SAm_Rivadeneyra_etal_JGR_v2019Mar25.grd/content` | netCDF classic grid, 121 by 121 | 61,132 bytes | lon -90 to -30, lat -45 to 15, 0.5 degree, about 55 km. Peru box fully filled, values 10 to 80 km. | `cc-by-4.0` (Zenodo record field) | Zenodo API HTTP 200. Downloaded the 61 KB grid, opened it, checked extent and Peru values. |
| ThermoRef26 Curie depth | Zenodo record 22620322 | Global Curie depth and geotherm grids derived from WDMAM | Direct file. `https://zenodo.org/api/records/22620322/files/grids.zip/content` | 37 netCDF4 grids | grids.zip 90,938,111 bytes | Global, 0.25 degree, about 28 km. Inherits WDMAM gaps over Peru (not checked). | `cc-by-4.0` (Zenodo record field) | Zenodo API HTTP 200. Read the record and file list. Did not open the grids. |

#### 2c. Elevation

| Name | Provider | What it is | Access and exact URL | Format | Size or count | Coverage and scale | Licence (where stated) | How I verified it |
|---|---|---|---|---|---|---|---|---|
| Copernicus DEM GLO-30 | ESA / Sinergise on AWS | Surface elevation model | Direct tiles. `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S12_00_W077_00_DEM/Copernicus_DSM_COG_10_S12_00_W077_00_DEM.tif`. Tile list: `https://copernicus-dem-30m.s3.amazonaws.com/tileList.txt` | Cloud-optimised GeoTIFF, float32, 3600 by 3600 | Test tile 40,184,982 bytes. 203 tiles have a south-west corner inside lat -19 to -1, lon -82 to -69 (includes neighbours; ocean has no tiles). | 1 arc-second, about 31 m. Finer than 80 m. | Readme says GLO-30 Public and GLO-90 are free for the general public under the Copernicus licence. `https://copernicus-dem-30m.s3.amazonaws.com/readme.html` | HEAD HTTP 200. Listed the tile folder. Read the readme. Counted tiles in tileList.txt (26,450 lines). |
| Copernicus DEM GLO-90 | same | Same, coarser | `https://copernicus-dem-90m.s3.amazonaws.com/Copernicus_DSM_COG_30_S12_00_W077_00_DEM/Copernicus_DSM_COG_30_S12_00_W077_00_DEM.tif` | COG | 4,980,542 bytes | 3 arc-second, about 92 m | Same as above | HEAD HTTP 200 |
| SRTM 1 arc-second (Terrain Tiles "skadi") | Mapzen / AWS open data | SRTM elevation in HGT tiles | Direct tiles. `https://elevation-tiles-prod.s3.amazonaws.com/skadi/S12/S12W077.hgt.gz` | Gzipped HGT, int16, 3601 by 3601 | 17,941,346 bytes for the test tile. Ten tiles in the S12 row are 4 to 18 MB each. | 1 arc-second, about 31 m | Attribution file credits SRTM to the U.S. Geological Survey and asks for attribution. `https://github.com/tilezen/joerd/blob/master/docs/attribution.md` | HEAD HTTP 200. Listed the S12 prefix. Read the attribution file. |
| NASADEM | NASA, hosted by Microsoft Planetary Computer | Reprocessed SRTM | STAC plus token. Search `https://planetarycomputer.microsoft.com/api/stac/v1/search` (collection `nasadem`), then append the token from `https://planetarycomputer.microsoft.com/api/sas/v1/token/nasadem` to `https://nasademeuwest.blob.core.windows.net/nasadem-cog/v001/NASADEM_HGT_s16w073.tif` | COG | 20,920,463 bytes | 1 arc-second, about 31 m | STAC licence field is `proprietary`. Licence page not checked. | STAC search HTTP 200. Unsigned HEAD 409. Signed HEAD 200. The token came back with no login. |

#### 2d. Satellite imagery for alteration mapping

| Name | Provider | What it is | Access and exact URL | Format | Size or count | Coverage and scale | Licence (where stated) | How I verified it |
|---|---|---|---|---|---|---|---|---|
| Sentinel-2 L2A (Earth Search) | ESA, hosted by Element 84 on AWS | Surface reflectance, 12 bands | STAC `https://earth-search.aws.element84.com/v1/search`, collections `sentinel-2-l2a` and `sentinel-2-c1-l2a`. Asset example: `https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/18/L/YJ/2026/12/S2A_18LYJ_20261226_0_L2A/B12.tif` | COG per band, 110 km tiles | B12 (20 m) 48,051,293 bytes. B04 (10 m) 188,457,717 bytes. 842 scenes under 10% cloud for one 0.2 degree test box. | 10 m visible and near infrared, 20 m red edge and short-wave infrared, 60 m atmospheric bands | AWS registry says access to Sentinel data is free, full and open. `https://registry.opendata.aws/sentinel-2-l2a-cogs/` | STAC POST HTTP 200 with match counts. HEAD 200 on three band files with no credentials. |
| Landsat Collection 2 Level-2 (Planetary Computer) | USGS, hosted by Microsoft | Surface reflectance and surface temperature, Landsat 4 to 9, 1982 to now | STAC `https://planetarycomputer.microsoft.com/api/stac/v1/search` (collection `landsat-c2-l2`), token from `https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2`. Assets under `https://landsateuwest.blob.core.windows.net/landsat-c2/level-2/standard/...` | COG per band | SR_B7 95,650,782 bytes. ST_B10 89,329,541 bytes. Over 100 scenes for the test box. | 30 m reflective, 100 m thermal resampled | AWS registry says there are no restrictions on Landsat data from USGS and asks for a source statement. `https://registry.opendata.aws/usgs-landsat/` | STAC search HTTP 200. Unsigned HEAD 409. Signed HEAD 200. |
| Landsat Collection 2 Level-2 (Earth Search) | USGS on AWS | Same data, catalogue only | STAC `https://earth-search.aws.element84.com/v1/search` (collection `landsat-c2-l2`) | Asset links are `s3://usgs-landsat/...` | 547 scenes under 10% cloud for the test box | 30 m | Same as above | STAC search HTTP 200. Anonymous HEAD on the bucket returned 403. Use the Planetary Computer copy instead. |
| ASTER L1T | NASA / USGS, hosted by Microsoft Planetary Computer | Terrain-corrected at-sensor radiance. 3 visible and near infrared, 6 short-wave infrared, 5 thermal bands. | STAC collection `aster-l1t`, token from `https://planetarycomputer.microsoft.com/api/sas/v1/token/aster-l1t`. Asset example: `https://astersa.blob.core.windows.net/aster/images/L1T/2006/11/23/AST_L1T_00311232006151022_20150517041107_110870.SWIR.tif` | COG, one file per sensor group, 60 km scenes | VNIR 38,826,804; SWIR 19,074,912; TIR 3,638,593 bytes. 25 scenes for the test box, 9 under 10% cloud. | 15 m, 30 m, 90 m. Years 2000 to 2006 only. | STAC licence field is `proprietary`; NASA and USGS are named as licensors. No licence link in the collection record. | STAC search HTTP 200. Unsigned HEAD 409. Signed HEAD 200 on all three files. |

### 3. Not verified or blocked

- **WDMAM v2.x (World Digital Magnetic Anomaly Map).** `https://wdmam.org/` loads (HTTP 200) but the page says sign in to download. Manual: needs login. The old file path now returns the site shell (3,901 bytes of HTML), not data.
- **WGM2012 (BGI) grids.** The landing record is reachable: `https://doi.org/10.18168/bgi.23` redirects to `https://bgi.obs-mip.fr/catalogue/?uuid=df2dab2d-a826-4776-b49f-61e8b284c409`. Its metadata says no registration and no authentication are needed. I could not find a direct file URL. A guessed CDN path returned 404. The catalogue page timed out twice in the headless browser. The extraction tool at `https://bgi.obs-mip.fr/data-products/outils/wgm2012-visualizationextraction/` is a bounding-box form (limit 100 by 100 degrees); I did not submit it. BGI terms of use (`https://bgi.obs-mip.fr/data-products/terms-of-use/`) say gravity data are "free of charge for non-commercial use to public research or academic institutions" and that other users are charged. The WGM2012 section itself says the products are for academic purposes. Treat WGM2012 as not cleared for commercial use.
- **EGM2008 Bouguer extraction at BGI.** The tool link redirects with a login-required error. Manual: needs login.
- **ASTER Global Emissivity (AG100, 100 m; AG1km).** NASA CMR lists them (275 AG100 granules for the Peru box, 42 MB each for the one I checked). The file URL redirects to the Earthdata login page. Manual: needs login.
- **EMIT L2B mineral maps (60 m).** 3,864 granules for the Peru box in CMR (118 MB for the one I checked). Same Earthdata login. Manual: needs login.
- **ASTER GDEM v3 and ASTER surface reflectance (AST_07XT).** Listed in CMR (54,663 AST_07XT granules for the Peru box). Same Earthdata login.
- **OpenTopography API.** Returned HTTP 401 with a message that an API key is required. Manual: needs login.
- **INGEMMET metadata catalogue.** `https://metadatos.ingemmet.gob.pe:8443/geonetwork/` loads, but the page reports that the search service is not available. I could not search it for geophysics records.
- **Newer INGEMMET airborne magnetic or radiometric grids.** None found. I scanned all 72 root services on the GEOCATMIN REST server, its sub-folders, and all 295 public ArcGIS Online items owned by INGEMMET. Two web searches failed (one blocked, one returned unrelated results). So this is "not found", not "proven absent".
- **Numeric values behind the INGEMMET magnetic, Bouguer and Moho rasters.** The services only draw pictures. The Bouguer legend shows a range of -439.9 to 120.0 mGal, but pixel values cannot be queried as numbers through the image export I tested.
- **Ready-made USGS or other alteration maps for the Andes.** Three keyword queries to the USGS ScienceBase API returned zero hits. Weak evidence; the query form may be wrong.
- **ICGEM grid calculation service.** `https://icgem.gfz.de/calcgrid` loads with no login prompt. It is a web form; I did not submit it. Output size and limits not checked.
- **Total size of all Peru tiles** for Copernicus DEM, SRTM and GGMplus. I checked single tiles only.
- **Lithosphere thickness grid with an open licence.** Only LITHO1.0 was verified. Zenodo keyword searches returned no global lithosphere-thickness grid that I opened and confirmed.

### 4. What this means for a Peru gold model

#### How much coarser, in plain numbers

| Layer | Cell size at Peru | Versus an 80 m grid | Versus a 500 m model cell |
|---|---|---|---|
| EMAG2 v3 magnetics | 3.69 km | 46 times coarser | One value spread over about 54 cells. Large gaps in the Andes. |
| INGEMMET magnetic pictures | 63.5 m pixel, but 2.5 km flight lines at 5.8 km altitude | Real detail is several km | Picture only. Not usable as a number without colour inversion. |
| INGEMMET gravity stations | about 13 km mean spacing | about 160 times coarser | One station per about 670 cells |
| GGMplus gravity | 221 m | 2.8 times coarser on paper | Sub-cell on paper, but real measured detail is about 10 km (20 cells) |
| WGM2012 Bouguer | 3.69 km | 46 times coarser | About 54 cells per value. Non-commercial terms. |
| CRUST1.0 Moho | 111 km | about 1,380 times coarser | About 48,000 cells per value |
| South America Moho grid | 55 km | about 690 times coarser | About 12,000 cells per value |
| Copernicus DEM | 31 m | 2.6 times finer | About 260 samples per cell |
| Sentinel-2 | 10 to 20 m | 4 to 8 times finer | 625 to 2,500 samples per cell |
| Landsat | 30 m | 2.7 times finer | About 280 samples per cell |
| ASTER L1T | 15, 30, 90 m | finer to about equal | 30 to 1,100 samples per cell |

#### Which Australian layer each dataset can replace

| Yilgarn layer | Peru replacement | Honest assessment |
|---|---|---|
| 80 m magnetics (structure, dykes, magnetite destruction) | EMAG2 v3 UpCont at 3.7 km; INGEMMET pictures as a visual check | **Not a real replacement.** In Yilgarn the magnetic grid resolves features a few hundred metres wide. EMAG2 can only say "this 4 km block sits in a magnetic high or low". It cannot see shear zones, dykes or alteration haloes. Two thirds of the northern Andes test box has no data at all. |
| Gravity (greenstone belts, granite margins) | INGEMMET 7,659 Bouguer stations, gridded by us; GGMplus gravity disturbance | **Regional only.** Good for the big Andean crustal root and broad domains. Not for district-scale targeting. GGMplus fine detail is a copy of the DEM, so it adds terrain, not geology. Do not count it as independent of elevation. |
| Regolith map (cover versus outcrop) | Sentinel-2 and Landsat band ratios, DEM slope and relief, INGEMMET spectral anomaly polygons | **Workable proxy.** No regolith map equivalent was found in this topic. Bare rock in the arid west and south is well imaged. Cloud and forest in the east and north will hide the surface. |
| (Not used in Yilgarn) alteration from satellites | ASTER L1T short-wave infrared (clay, alunite, sericite ratios), ASTER thermal (quartz, carbonate), Sentinel-2 iron oxide and hydroxyl ratios, INGEMMET ready-made anomalies and QICIMI | **The one place Peru is better served than a deeply weathered craton.** These are at 15 to 90 m, far finer than a 500 m cell, and free with no login. This should carry most of the "geophysics" weight in the Peru model. |
| DEM derivatives | Copernicus GLO-30 | **Fully replaced, and better.** |
| Deep crust context | CRUST1.0, South America Moho grid, INGEMMET Moho contours, LITHO1.0 | **Too coarse to rank cells.** One value covers a whole district. In a tree model such layers act like a location label and can leak geography. Use only for country-wide trend tests, and check with spatial block cross-validation. |

#### What is missing

1. **A real magnetic grid.** Nothing open at better than 3.7 km, and that has holes exactly where the Andean gold districts sit (the northern test box covers Cajamarca and La Libertad).
2. **Any radiometric data.** None found, no global fallback.
3. **Gravity finer than about 10 km of real measurement.**
4. **Numeric versions of INGEMMET's own geophysical maps.** They exist only as pictures on the public server.
5. **ASTER emissivity and EMIT mineral maps** without a login. Both sit behind NASA Earthdata. A free account would unlock them, but that is a manual step for the user.
6. **Clear commercial-use licences** for WGM2012 (non-commercial terms), most INGEMMET services (no licence or "reference use" wording), CRUST1.0, LITHO1.0, GGMplus and Sandwell and Smith (no formal licence).

#### What I would do

- Build the Peru model's physical-property features from **DEM derivatives and satellite alteration indices first**. They are the only open layers finer than the 500 m cell.
- Add **EMAG2 UpCont, gridded INGEMMET Bouguer and a no-data mask** as low-resolution context features. Test them by ablation. Expect small gains and drop them if they do not help under spatial cross-validation.
- **Do not expect magnetics and gravity to matter the way they do in Yilgarn.** Feature importance from the Australian model will not transfer.
- Keep **CRUST1.0 and Moho** out of the first model. Add them only for a country-wide run and only with spatial blocking.
- For ASTER, remember that L1T is radiance at the sensor, not surface reflectance, and that the archive on Planetary Computer stops in 2006. Use band ratios that are robust to this, or do an atmospheric correction.

### 5. How to fetch for a bounding box, no login

- **Copernicus DEM.** For each whole degree in the box, build `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{S|N}{lat:02d}_00_{W|E}{lon:03d}_00_DEM/Copernicus_DSM_COG_10_{...}_DEM.tif`. The name is the south-west corner. Check `tileList.txt` first; ocean tiles do not exist.
- **SRTM.** `https://elevation-tiles-prod.s3.amazonaws.com/skadi/{S12}/{S12W077}.hgt.gz`, same south-west corner rule.
- **Sentinel-2.** POST to `https://earth-search.aws.element84.com/v1/search` with `collections`, `bbox`, `datetime` and a cloud filter such as `{"eo:cloud_cover":{"lt":10}}`. Asset links are plain HTTPS COGs; read windows with range requests.
- **Landsat and ASTER.** POST to `https://planetarycomputer.microsoft.com/api/stac/v1/search`. GET `https://planetarycomputer.microsoft.com/api/sas/v1/token/{collection}` (no login; the token I got expired after about one hour). Append the token as the query string of each asset URL.
- **GGMplus.** Tile name is the south-west corner in 5 degree steps. Read 2500 by 2500 big-endian int16, divide by 10 for mGal, rows run south to north.
- **EMAG2.** The GeoTIFF is uncompressed with 128-pixel tiles and longitudes from 0 to 360. A Peru window is 24 tiles, 1.57 MB per grid, by range request.
- **INGEMMET points and polygons.** Standard ArcGIS `query` with `where`, `outFields`, `f=json`. SERV_GEOFISICA does not support paging; step through OBJECTID ranges of 2,000.

### 6. Probe files kept

In `D:/earthmine_data/scratch/peru_probe/geophysics/`: service metadata JSON for the INGEMMET services, STAC responses, the EMAG2 Peru windows (`*_peru_window.npz`), four small preview PNGs, the 61 KB South America Moho grid (`dl_moho/`), and the probe scripts (`scripts/`).
