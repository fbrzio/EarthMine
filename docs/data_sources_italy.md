# Data sources: Italy

Gold geology and study design for Italy, then every open Italian dataset that was looked at, with links and licences.

Parts of this document:

1. Italy gold: geology and study design
2. Italy gold labels: open lists of gold mines, deposits and occurrences
3. Italy data research: national geology and structure
4. Italy gold model: open geochemistry data
5. Italy gold model: geophysics, elevation and satellite data
6. Italy gold model: open data from the northern regional geoportals
7. Italy gold data: regional geoportals of central and southern Italy and the islands

---

## Italy gold: geology and study design

Research date: 2026-12-30. Label: `gold_geology_design`. Probe output is in `D:/earthmine_data/scratch/italy_probe/gold_geology_design/`.

Everything in this file was reached in this session unless it is in the "not verified or blocked" list. Paper findings are paraphrased from abstracts or open full text, with the DOI. Numbers from ISPRA services are counts I ran myself.

### 1. Summary

- Italy is not the Yilgarn. It has several small, unrelated gold systems of different type and age. One national model would be wrong.
- The national mine register (ISPRA GeMMA, 3,009 mine sites, 1870 to 2023) holds only 53 sites where gold is listed as a mined mineral. 45 of them are in Piemonte, and 33 of those are in one province (Verbano-Cusio-Ossola, the Monte Rosa gold district). Tuscany, Lazio, Liguria, Calabria and Sicily have zero gold mine sites in that register.
- Sardinia is the second place with real label support. The ISPRA metallogenic map layer for Sardinia has 634 points; 50 list gold among their commodities (19 in Tertiary volcanic rocks, 30 in Paleozoic basement, 1 unknown).
- Southern Tuscany and northern Lazio have a gold type that was never mined for gold. Gold there sits in old antimony mines. The register has 11 antimony sites and 43 cinnabar (mercury) sites in Tuscany. These must stand in as labels.
- Recommendation: three separate regional models (Western Alps orogenic; Sardinia, split in two sub-types; southern Tuscany and northern Lazio antimony-gold), plus a rule-based placer layer, plus an honest "no model" class for the rest of the country. The national map is a mosaic. Scores are ranked inside each model area, not across them.
- Expect weak statistics. A held-out district will have 4 to 7 gold sites. With 6 test sites, "4 of 6 in the best 10% of land" has a 95% range of 22% to 96%. The score will show whether the model is better than chance, not much more.
- I found no published prospectivity or machine-learning study for gold in Italy. I found Europe-wide studies by BRGM and partners that include Italy; none reports a test score in the text I could read.

### 2. Gold deposit types and districts of Italy

#### 2.1 Orogenic gold-quartz veins, Western Alps (Monte Rosa gold district and neighbours)

Where: Valle Anzasca (Macugnaga, Pestarena, Ceppo Morelli, Vanzone, Calasca), Valle Antrona, the lower Ossola valley (Pieve Vergonte, Val Toppa, Vogogna), Crodo, Valsesia (Alagna), Val d'Ayas (Brusson, Challand).

Hosts and style:
- Quartz veins and mineralized cataclasites that cut the metamorphic fabric. At Pestarena the ore bodies are post-metamorphic structures, discontinuous, with complex geometry; the mine had about 40 km of tunnels over 4 km2 and closed in 1961 (Giuliani et al. 2015, https://doi.org/10.3844/ajessp.2015.145.156).
- Host rocks are paragneiss and micaschist at Pestarena and orthogneiss at Crocette. Gold goes with pyrite and arsenopyrite, with minor galena, sphalerite, pyrrhotite and chalcopyrite (Zaniboni et al. 2026, https://doi.org/10.1007/s11356-026-38241-6).
- The ISPRA GeMMA register gives the host rock for each gold mine: `tipo_lito_incass` is "Gneiss, Micascisti" for almost all Anzasca sites; "Fillade, Anfibolite, Scisti" at Val Toppa; "Serpentina, Gneiss" or "Scisti, Fillade, Gneiss" at Alagna, Brusson and Challand.
- The ISPRA 1973 ore-body layer gives vein strike: `direzione` = 135 at Pestarena-Lavanchetto, Antrona, Crodo and Brusson; 120 at Kreas (Alagna); 30 at Val Toppa. Host units in that layer: "cristallino M. Rosa (gneiss e micascisti)", "cristallino Arceza Brusson (gneiss ghiandolari)", "scisti di Fobello e Rimella (scisti filladici)".

Age and source:
- Hydrothermal muscovite dating shows that "gold lodes in the northwestern Alps formed from 31.6 to 10.6 Ma" (Pettke, Diamond and Villa 1999, Geology, https://doi.org/10.1130/0091-7613(1999)027<0641:MGVAMD>2.3.CO;2). The veins get younger along the belt, in step with metamorphic grade and uplift. The authors tie the fluid to metamorphic devolatilization of calc-schists at depth. This is the single direct quote in this file.
- The late Oligocene brittle stage built the east-west Aosta-Ranzola half-graben and the north-east Ospizio Sottile fault system, with hydrothermal activity and dyke intrusion at the same time (Bistacchi et al. 2001, https://doi.org/10.1007/s005310000178). Brusson sits on the Aosta-Ranzola system.
- Leads I reached by title only (publisher pages are behind a click-through): Curti 1987 on lead and oxygen isotopes of the Monte Rosa lodes (https://doi.org/10.2113/gsecongeo.82.8.2115); Pettke and Diamond 1997 on the Brusson veins and a fluid source near 10 km depth (https://doi.org/10.2113/gsecongeo.92.4.389); Diamond 1990 on Brusson fluid inclusions (https://doi.org/10.2475/ajs.290.8.912).

Other nearby styles (do not mix into the same label set without a flag):
- Cannero Riviera (Lake Maggiore, Southern Alps). Never mined, found in 2015. Arsenopyrite-pyrite-pyrrhotite with scheelite and gold, tied to the Rio Cannero fault. The authors suggest it may be pre-Alpine (Oberto and Petroccia 2021, https://doi.org/10.3301/rol.2021.01).
- Traversella (Torino). Skarn-type iron-copper with gold as a listed mineral in GeMMA. Tied to an Oligocene intrusion. Different type.
- Punta Corna (Lanzo valleys). Cobalt-nickel-arsenide veins in meta-ophiolite on late Alpine brittle faults (Domenighini et al. 2025, https://doi.org/10.1016/j.oregeorev.2025.107034). Not gold, but the same fault generation.

Mappable controls:
- Tectonic unit: Monte Rosa nappe basement, Sesia zone, Antrona and Piemonte ophiolite and calc-schist units.
- Late brittle faults, mainly north-west (about 135 degrees) and east-west; second-order structures near major late faults (Aosta-Ranzola, Simplon, Canavese line).
- Position along the metamorphic grade and uplift gradient (age of peak metamorphism falls toward the Lepontine dome).
- Oligocene dykes and intrusions as markers of the same extensional stage.
- Pathfinders: As (very strong), then W, Sb, Bi (Zaniboni et al. 2026 found As, W, Sb and Bi enriched in the Anzasca waste), Pb, Te.

#### 2.2 Gold in carbonated ultramafic rocks, Ligurian Alps (Voltri Massif, Ovada-Lavagnina)

- Historical gold veins near Casaleggio Boiro, Lerma and Mornese (Alessandria), worked from 1589 to the late 1800s. A studied example, the Bisciarelle fault, is a 16 m thick brittle thrust in lherzolite with a 4 m alteration halo, gold in dolomite and chalcedony, and gain of CO2, Ca, Sb and W. The authors class it as an epizonal orogenic vein (Garofalo et al. 2022, https://doi.org/10.1007/s00126-022-01142-y). A 1:10,000 geological map of the Lavagnina Lakes area exists (Scarsi et al. 2019, https://doi.org/10.3390/geosciences9050229).
- GeMMA lists 4 gold mines here, host "Serpentina" or "Prasinite, Serpentina, Anfibolite".
- Controls: serpentinite and peridotite of the Voltri unit, brittle thrusts and faults, thick carbonate (listvenite-like) alteration halos, Sb and W.
- Other ophiolite-related sulphide deposits of Liguria and Emilia (copper-rich massive sulphides) are a different type. Two exploration permits there name gold among many metals (Corchia, Monte Bianco), but I found no gold mine label.

#### 2.3 Epithermal gold in Tertiary volcanic rocks, Sardinia

- Two districts were recognised only in the late 1980s. Furtei is high-sulfidation and was mined (GeMMA: Santu Miali I, 1994 to 2009). Osilo is low-sulfidation and was drilled but not mined. Furtei holds at least six tonnes of gold (Lattanzi 1999, https://doi.org/10.1007/s001260050224).
- Furtei: Oligocene-Miocene andesite domes and a diatreme breccia; K-Ar ages 23.6 to 25.5 Ma; alteration over about 5 km2, zoned from vuggy silica through advanced argillic (kaolinite-dickite) and argillic to propylitic; silica bodies follow N140, N40 and north-south directions and dome contacts; pyrite-enargite-luzonite-gold above, tennantite and tellurides below; geophysics suggests an intrusion at 1 to 1.5 km depth (Ruggieri et al. 1997, https://doi.org/10.2113/gsecongeo.92.1.1).
- Osilo: steep quartz veins 1 to 3 km long and 1 to 10 m wide in high-K calc-alkaline volcanics; quartz-adularia-illite near the vein, a wider chlorite-albite-illite-pyrite zone; electrum with minor arsenopyrite and stibnite (Simeone and Simmons 1999, https://doi.org/10.1007/s001260050229). The ISPRA Sardinia layer gives `strike_1` = 70 for the Osilo veins.
- Alteration halos are widespread in the Tertiary volcanic belt and gold-silver outcrops were found in a few places (Fadda 2017, https://doi.org/10.5593/sgem2017/13/s03.065).
- Controls: Oligocene-Miocene calc-alkaline andesite and dacite, domes and diatremes, silica and clay alteration (mappable from satellite where vegetation is thin), faults, As-Sb-Te-Cu-Hg-Ba.

#### 2.4 Variscan gold-arsenic-antimony-tungsten veins, Sardinia basement

- Monte Ollasteddu (south-east Sardinia) is a gold discovery in the Variscan basement: gold in late-Variscan extensional brittle structures in meta-volcanic and meta-sedimentary rocks, quartz with arsenopyrite, vein K-feldspar near 260 Ma (Dini et al. 2005, https://doi.org/10.1007/s00126-005-0021-y). This is the closest thing in Italy to a classic orogenic gold setting.
- More than 33,000 stream-sediment samples were taken across Sardinia from the 1970s to the early 2000s. Metamorphic areas have more than twice the rate of samples above 20 ppb Au than granite areas, and the highs cluster on ore-bearing structures (Valera et al. 2018, https://doi.org/10.1144/geochem2017-066).
- The ISPRA Sardinia layer lists 30 gold-bearing points in Paleozoic hosts (schist, "Porfiroidi", mylonite, metasandstone), mostly in the Gerrei, Sarrabus and Quirra area, with strikes from 30 to 180 degrees.
- Controls: low-grade Paleozoic metavolcanic and metasedimentary rocks (not granite), shear and mylonite zones (for example the Baccu Locci shear zone), late-Variscan faults and dykes, As-Sb-W-Pb.

#### 2.5 Antimony-gold (Carlin-like, epithermal) with mercury, southern Tuscany and northern Lazio

- Carbonate-hosted gold showings sit at the edges of the Larderello, Amiata and Latera geothermal fields. Many are old antimony mines. Gold is invisible, with stibnite and pyrite. Fluids were 132 to 245 degrees C and low salinity (Lattanzi 1999, DOI above).
- Sillitoe and Brogi (2021, https://doi.org/10.5382/econgeo.4883) describe these systems as Pliocene to present analogues of Carlin-style deposits: jasperoid with stibnite and submicroscopic gold in pyrite, Au/Ag below 0.5, anomalous As, Hg, Tl and Ba; hosted in permeable carbonate rocks, mainly stratabound breccias, where steep normal or oblique faults cut them under tectonic seals; linked to buried plutons. They judge the prospects unlikely to become giant deposits.
- Antimony stays in the liquid and mercury goes to the gas phase when the geothermal fluid boils, which explains why Hg and Sb deposits are found apart (Morteani et al. 2010, https://doi.org/10.1007/s00126-010-0316-5).
- Controls: carbonate breccia units under flysch seals, steep normal faults, distance to geothermal fields and Neogene intrusions, hot and CO2-rich springs, jasperoid and silica, Sb-As-Hg-Tl-Ba.

#### 2.6 Volcanic and geothermal systems of Lazio, Campania and the islands

- Tolfa and Allumiere (Lazio): old alunite and kaolin mines (4 alunite sites in Lazio in the ISPRA abandoned-mine layer). This is advanced argillic alteration of the high-sulfidation kind. I found a 2024 conference title on Tolfa alteration, but no verified gold resource.
- Vulcano (Aeolian Islands): native gold and tellurium reported in the active high-sulfidation system of La Fossa (Fulignati and Sbrana 1998, https://doi.org/10.1016/s0377-0273(98)00078-x; title only, text blocked).
- Campi Flegrei and Ischia: my searches returned geothermal papers but nothing on gold. Not verified as gold-bearing.
- These are active volcanoes, parks and towns. Treat as scientific notes, not as model areas.

#### 2.7 Calabria and Sicily basement

- Sila and Serre (Calabria): polymetallic veins tied to late-Variscan history. A 2023 review says the literature is old and incomplete and that origin and age are open questions (Fregola et al. 2023, https://doi.org/10.3390/min13030439). I could not read the full text (HTTP 403), so I cannot confirm gold grades.
- Peloritani (north-east Sicily): stratabound Pb-Zn-F-(Ag)-Cu-W-(As-Sb) ores in Variscan metamorphic units (https://doi.org/10.1478/c1a0701009); an antimony mine at Montagnareale is in the ISPRA layer; a geochemical survey title reports gold anomalies (De Vivo et al. 1993, https://doi.org/10.1016/0375-6742(93)90027-j, title only).
- Zero gold mine sites in GeMMA for Calabria and Sicily.

#### 2.8 Placer gold, Alpine rivers and the Po plain

- Gold placers lie along the outer edge of the Ivrea morainic amphitheatre. They are proglacial deposits. The Bessa Roman workings cover about 10 km2 and date to the 2nd to 1st century BC (Gianotti 2011, https://amq.aiqua.it/index.php/amq/article/view/964).
- Roman workings also exist in the upper Ticino valley (Gheza and Nascimbene 2024, https://doi.org/10.4081/nhs.2024.734).
- GeMMA lists two 20th-century placer mines on the Ticino: "FIUME TICINO I" (Varallo Pombia, 1946 to 1952) and "FIUME TICINO II" (Pavia, 1944 to 1958), host "Sabbia, Argilla, Conglomerato".
- Controls: Pleistocene glacial outwash and river terraces downstream of the Western Alps gold belt. This is a sediment-routing problem, not a bedrock problem.

#### 2.9 Eastern Alps

- GeMMA lists 4 sites in Trentino-Alto Adige where gold is a by-product (Predoi copper, Calceranica, Nogare', Bedovina tungsten-copper). No gold district. No model.

### 3. Published prospectivity and machine-learning studies

I searched OpenAlex and Crossref for prospectivity, mineral potential and machine-learning studies on gold or other metals in Italy, Sardinia, Tuscany, Calabria and the Alps.

| Study | Area and target | Method | How tested, score | Status |
|---|---|---|---|---|
| Gourcerol et al. 2022, J. Geochem. Explor., https://doi.org/10.1016/j.gexplo.2022.106966 | Europe, by-product metals of Cu-Ag-Au deposits (Te, Bi, Co, Sb and others); also grouped into "metallogenic signatures" such as orogenic and epithermal | DataBase Querying (DBQ) on existing European deposit databases, in ArcGIS | The abstract gives no test and no score | Abstract read; full text blocked |
| Bertrand et al. 2020, EAGE Mineral Exploration Symposium, https://doi.org/10.3997/2214-4609.202089012 | Europe, energy-critical elements | Cell Based Association | Not read | Title only |
| Vella et al. 2025, EGU abstract, https://doi.org/10.5194/egusphere-egu25-21303 | Europe, critical raw materials | "continent-scale data-driven approach" (title) | Not read; the host site was down | Title only |
| Bertrand et al. 2025, Adv. Geosci., https://doi.org/10.5194/adgeo-67-45-2025 | Europe, critical raw materials map (GSEU) | Compilation of over 800 deposits in 33 countries, with a four-class confidence rating of known resources | Not a predictive model | Abstract read |
| Valera et al. 2018 (DOI above) | Sardinia, gold | Statistics of 33,000 stream-sediment samples over 110 districts | Descriptive, no predictive test | Abstract read |

Result: no Italy-specific prospectivity model for gold was found, and no Italian or Alpine study with a spatial hold-out score. That is a finding, with the limit that OpenAlex cut me off part-way (see section 8) and I could not open ISPRA's main website. The closest national products are the ISPRA metallogenic map of Sardinia and the list of current exploration permits, both probed below.

### 4. Verified datasets (probed only as far as needed for this topic)

All are ArcGIS REST services on `sinacloud.isprambiente.it`, version 10.91. I asked for `?f=json` metadata, `returnCountOnly`, small attribute queries, and one paging test each.

| Name | Provider | What it is | Access and exact URL | Format | Count | Coverage and scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| Dataset Siti minerari 1870 - 2023 (GeMMA) | ISPRA | National register of mine sites (concessions), with minerals, deposit type and host rock | ArcGIS REST: https://sinacloud.isprambiente.it/arcgisina/rest/services/db_minerario_inspire/gemma_db4/MapServer/1 | JSON, geoJSON, PBF | 3,009 points; 53 with gold | All Italy; point per mine site | "Creative Commons – Attribuzione – versione 4.0", stated in the `licenseInfo` of https://sinacloud.isprambiente.it/portal/sharing/rest/content/items/2a9503a3acce4e85bad4798e8a6a2fb4?f=json | HTTP 200 metadata; count 3009; query `minerali_estratti LIKE '%ORO%' OR LIKE '%AURIF%'` returned 53 rows; paging tested |
| Siti minerari dismessi (2006 census) | ISPRA (was APAT) | Older census of abandoned mine sites since 1870 | ArcGIS REST: https://sinacloud.isprambiente.it/arcgisgeo/rest/services/servizi/siti_minerari_dismessi/MapServer/0 | JSON, geoJSON | 2,342 points; 43 with gold; 20 with antimony; 48 with cinnabar; 7 with alunite | All Italy | "Creative Commons – Attribuzione – versione 4.0", in `licenseInfo` of https://sinacloud.isprambiente.it/portal/sharing/rest/content/items/f698f19a9b2e45ecba61d82e77d52d4f?f=json | HTTP 200; counts by `Minerali` and `Regione` statistics queries; paging tested |
| Dataset Minerali estratti 1870 - 2023 (GeMMA) | ISPRA | One row per mine and mineral | ArcGIS REST: https://sinacloud.isprambiente.it/arcgisina/rest/services/db_minerario_inspire/Minerali_gemma/FeatureServer (layers 0, 1) | JSON | 4,153 points per layer | All Italy | "Creative Commons – Attribuzione – versione 4.0", item 95f211d228294ac5b4fbdb886c7243d4 on the same portal | HTTP 200 metadata and count only |
| Carta mineraria - corpi minerari anno 1973 | ISPRA | Ore bodies from the 1973 mineral map of Italy, with strike, host unit, host age, genetic process, tectonic unit | ArcGIS REST: https://sinacloud.isprambiente.it/arcgisadv/rest/services/Hosted/CorpiMinerari1973_point_tot/FeatureServer/0 | JSON, geoJSON, PBF | 475 points; 7 with `compon1` = Au | All Italy; national-map scale | No licence stated (item 1d65c5a2806742edb3c5b465f8110b8f, `licenseInfo` empty) | HTTP 200; sample rows; statistics on `compon1`; the 7 gold rows read; paging tested |
| mappa_metallogenica_status (metallogenic map of Sardinia) | ISPRA | Deposits and showings of Sardinia with up to 10 commodities, class, strike, dip, host rock and age, genesis, status | ArcGIS REST: https://sinacloud.isprambiente.it/arcgisadv/rest/services/Hosted/mappa_metallogenica_status/FeatureServer/0 | JSON, geoJSON, PBF | 634 points; 50 with Au in any of `mat_1`..`mat_10` (45 distinct coordinates); 36 with `mat_1` Sb or As | Sardinia only | No licence stated (item 400e83c128d94ee0889ae3c803ad08e4, `licenseInfo` empty) | HTTP 200; counts; the 50 gold rows read; paging tested |
| Dataset Permessi e istanze | ISPRA | Current, expired and applied-for mineral exploration permits, with target elements and company | ArcGIS REST: https://sinacloud.isprambiente.it/arcgisadv/rest/services/Hosted/permessi_istanze/FeatureServer/0 | JSON, geoJSON, PBF | 49 polygons; 16 name gold (Piemonte 9, Toscana 4, Emilia-Romagna 1, Liguria 1, Sardegna 1) | Italy, onshore | No licence stated (item 462626b34b1a466484dca3e54c787999, `licenseInfo` empty) | HTTP 200; all 49 attribute rows read (8.8 kB) |
| Carta Geologica d'Italia 1:1.000.000 | ISPRA | Geological units, faults, tectonic contacts and tectonic units | ArcGIS REST: https://sinacloud.isprambiente.it/arcgisgeo/rest/services/geo/SGI_ISPRA_Geologia1M/MapServer | JSON, geoJSON, PBF | Layer 2: 10,249 polygons; layer 1: 7,072 fault lines (whole country, from another agent's probe that I re-ran inside my boxes) | All Italy; 1:1,000,000 | No licence stated on the portal item (0442dca7b2bd4b17b1bdad41d231a20e) | HTTP 200; envelope count queries in six boxes (section 4.2); paging tested on layer 2 |
| hydrotermal_springs (in CII_500K_completa) | ISPRA | Thermal springs with temperature and water chemistry fields, including Antimony, Arsenic, Mercury | ArcGIS REST: https://sinacloud.isprambiente.it/arcgisgeo/rest/services/CII_500K/CII_500K_completa/MapServer/2 | JSON, geoJSON, PBF | 241 points | All Italy; 1:500,000 | Not checked by me | HTTP 200; count only. Field list taken from another agent's probe file, not re-read by me |

#### 4.1 Service details

| Service | Layer ids | Key fields | Max records | Paging |
|---|---|---|---|---|
| `db_minerario_inspire/gemma_db4/MapServer` | 0 `Strutture deposito` (28), 1 `Siti minerari` (3,009) | `codice`, `nome`, `comune`, `provincia`, `regione`, `periodo_di_coltivazione`, `minerali_estratti`, `giacimento`, `tipo_giac`, `tipo_lito_incass`, `tipo_lito_superf`, `morfo_giac`, `gruppi_minerali`, `longitude`, `latitude`, `x_25832`, `y_25832`, `status` | 2000 | Works (offset 3005 returned 4 rows) |
| `servizi/siti_minerari_dismessi/MapServer` | 0 `Siti minerari dismessi` (2,342), 1 `Regioni` (20) | `Nome`, `Regione`, `Provincia`, `Comune`, `Minerali`, `Giacimento`, `Periodo_di`, `Situazione`, `Scarti`, `Codice` | 1000 | Works (offset 2340 returned 2 rows) |
| `Hosted/CorpiMinerari1973_point_tot/FeatureServer` | 0 (475) | `nome`, `tipo_corpo`, `direzione`, `importanza`, `compon1`..`compon3`, `elementi_minerali`, `morfologia`, `tipologia_rocce_incassanti`, `eta_rocce_incassanti`, `processo_genetico`, `genesi_eta`, `unita_geostrutturali`, `id_gemma`, `regione`, `xx`, `yy` | 2000 | Works (offset 470 returned 5 rows) |
| `Hosted/mappa_metallogenica_status/FeatureServer` | 0 `mappa_metallogenica_della_sardegna_v17_corretta` (634) | `nome`, `mat_1`..`mat_10`, `classe_1`..`3`, `morfo_1`..`3`, `strike_1`..`4`, `dip_1`..`3`, `inc_1`..`3` (host rock), `eta_inc_1`..`3` (host age), `gen_1`..`3`, `eta_gen_1`..`3`, `min_1`..`10`, `status_1`, `status_2`, `x`, `y` | 2000 | Works (offset 630 returned 4 rows) |
| `Hosted/permessi_istanze/FeatureServer` | 0 `permessi istanze` (49) | `name`, `tipo`, `societa`, `elem1`..`elem7`, `descriptio`, `regione`, `link_via` | 2000 | Not needed (49 rows) |
| `geo/SGI_ISPRA_Geologia1M/MapServer` | 1 `Faglie\Faults`, 2 `Unita' Geologiche\Geologic units`, 4 `Tettonica\Tectonics`, 5 `Unita' tettoniche\Tectonics units` | Layer 2: `Litho1`, `Litho2`, `Descrizione`, `eta_inf`, `eta_sup`, `Genetica`, `Ciclo_Orog`. Layer 1: `TIPO`, `TIPOLOGIA`, `VERGENZA`. Layer 5: `orogenesi`, `Sistema`, `dominio`, `Unita` | 2000 | Works (layer 2, offset 10245 returned 4 rows) |

#### 4.2 Does the national geology cover the areas I recommend? Yes.

Envelope count queries on `SGI_ISPRA_Geologia1M` (all HTTP 200):

| Box (lon min, lat min, lon max, lat max) | Geological unit polygons | Fault lines | Tectonic unit polygons | Notes on `Litho1` and `Unita` values returned |
|---|---|---|---|---|
| Western Alps 6.6, 44.9, 8.8, 46.5 | 627 | 283 | 29 | gneiss, schist, eclogite, gabbro, granite, diorite, tonalite; units include "Unità pennidiche", "Unità austroalpine (basamento metamorfico)", "liguri-piemontesi", "sud-alpine" |
| Voltri 8.4, 44.3, 9.1, 44.75 | 78 | 71 | 5 | eclogite, gabbro, schist, gneiss; "pennidiche/liguri-piemontesi e liguri" |
| Sardinia 8.0, 38.8, 9.9, 41.3 | 999 | 376 | 91 | andesitic rock, rhyolitic rock, basaltic rock, schist, shale, granite; "Rocce vulcaniche", "Zona a falde: Unità interne / esterne" |
| Tuscany and north Lazio 10.3, 42.2, 12.3, 43.6 | 952 | 753 | 67 | calcareous carbonate rock, dolomitic rock, phillite, quartzite, granite, rhyolitic and tephritic rock; "Unità appenniniche interne", "liguri" |
| Calabria and Peloritani 15.0, 37.8, 17.3, 39.8 | 509 | 333 | 51 | gneiss, phillite, schist, granite, tonalite; "Unità calabro-peloritane (basamento metamorfico)" |
| Eastern Alps 10.3, 45.8, 12.6, 47.1 | 1,002 | 226 | 19 | not a model area; checked for completeness |

Limit: `Litho1` has no serpentinite or peridotite class in the Western Alps or Voltri boxes. At 1:1,000,000 the ultramafic hosts are folded into other classes or sit in `Litho2` or `Descrizione`. A finer map is needed for the Voltri and Brusson hosts. Another agent covers the 1:100,000 and regional maps.

#### 4.3 Gold label counts I can stand behind

GeMMA `Siti minerari`, gold listed in `minerali_estratti` (53 rows):

| Region | Province | Sites | What they are |
|---|---|---|---|
| Piemonte | Verbano-Cusio-Ossola | 33 | Monte Rosa district: Macugnaga, Ceppo Morelli, Vanzone, Calasca, Antrona, Pieve Vergonte, Vogogna, Crodo |
| Piemonte | Vercelli | 4 | Alagna Valsesia (Kreas, Mud, Dell'Oro e Creas) and Gula (pyrrhotite with gold) |
| Piemonte | Alessandria | 4 | Voltri gold in serpentinite (Casaleggio Boiro, Lerma) |
| Piemonte | Torino | 3 | Traversella skarn (2) and Borra di Vandigliana ("Cuprite aurifera") |
| Piemonte | Novara | 1 | Ticino placer |
| Lombardia | Pavia | 1 | Ticino placer |
| Valle d'Aosta | Aosta | 2 | Brusson (Ciamusera-Fenillaz) and Challand (Arbaz) |
| Trentino-Alto Adige | Trento, Bolzano | 4 | Gold as by-product |
| Sardegna | Medio Campidano | 1 | Furtei (Santu Miali I) |

Cautions:
- These are concessions, not ore bodies. Several share one coordinate (three Macugnaga sites sit at 7.9691, 45.9687). Tagliata I, II, III and "I e II" at Pieve Vergonte are one small area. After merging points closer than about 500 m the Western Alps set is nearer 25 to 30 independent sites than 39. I did not compute the exact merged count.
- "Pisse" is filed under Macugnaga but its coordinates (7.889, 45.882) put it at Alagna.
- Prospects and showings are missing. Brusson has more veins than the 2 register rows.

Sardinia metallogenic layer, Au in any commodity field (50 rows): 19 with a Tertiary volcanic host (11 "Deposito", 8 "Indizio"; box 8.335 to 8.965 E, 39.318 to 40.798 N), 30 with a Paleozoic host (14 "Deposito", 16 "Indizio"; box 8.586 to 9.565 E, 39.399 to 40.979 N), 1 unknown. Only 3 rows have gold or tellurium as the first commodity. In the others gold is a secondary metal, so label quality is mixed.

### 5. Recommendation for a country-wide prediction map

Do not train one national model. Reasons:
- 45 of 53 national gold mine labels are in Piemonte. A national model would learn "Alpine basement in the north-west" and nothing else.
- The deposit types have opposite controls. Alpine orogenic veins want metamorphic basement and late brittle faults. Sardinian epithermal gold wants young volcanic rocks and clay-silica alteration. Tuscan gold wants carbonate breccia near geothermal fields.
- Label sources differ by region (mines in the Alps, a metallogenic map in Sardinia, antimony mines as stand-ins in Tuscany). Mixing them mixes label meaning.

Build regional models and stitch them. Rank cells inside each model area (percentile). Do not compare raw scores across areas. Show areas with no model as "not assessed", not as "low".

| Model | Deposit type | Box (lon min, lat min, lon max, lat max), WGS84 | Verified label count | Label source | District to keep apart as unseen test | Why |
|---|---|---|---|---|---|---|
| A. Western Alps orogenic | Late-Alpine gold-quartz veins in gneiss, micaschist and ophiolite | 6.6, 44.9, 8.8, 46.5 (Italian side only) | 39 register sites in VCO, Vercelli and Aosta (nearer 25 to 30 after merging duplicates); plus 7 ore bodies in the 1973 layer for strike | GeMMA `Siti minerari`; `CorpiMinerari1973` | South side of Monte Rosa: Valsesia (Alagna) and Val d'Ayas (Brusson, Challand). Test box about 7.6, 45.65, 8.0, 45.92. About 6 sites (Kreas, Mud, Dell'Oro e Creas, Pisse, Ciamusera-Fenillaz, Arbaz) | Same deposit type, but a different valley system across a high ridge from the Anzasca and Ossola training cluster. Brusson is the best-studied vein field. Tests transfer, not memory |
| A2. Voltri check (no training) | Epizonal orogenic veins in carbonated ultramafics | 8.4, 44.3, 9.1, 44.75 | 4 | GeMMA | All 4 are test only | Too few to train. Different host. Use to see if model A carries over to ophiolite hosts. Expect it may not |
| B1. Sardinia epithermal | High- and low-sulfidation gold in Oligocene-Miocene volcanics | 8.1, 39.0, 9.2, 41.0 | 19 (11 deposits, 8 showings) | ISPRA Sardinia metallogenic layer; GeMMA has only Furtei | Osilo district, north: Osilo, Sa Pala de Sa Fae, Pedra Bianca, Pianu Pedrosu. Test box about 8.55, 40.60, 8.85, 40.90 | Far from Furtei (over 100 km) and from the Bosa and Montiferru group. Well described in the literature. But the 4 points are 1 or 2 independent systems |
| B2. Sardinia Variscan | As-Au-Sb-W veins in Paleozoic metavolcanic and metasedimentary rocks | 8.5, 39.2, 9.8, 41.1 (main cluster 9.1 to 9.6 E, 39.4 to 39.9 N) | 30 (14 deposits, 16 showings) | ISPRA Sardinia metallogenic layer | Gerrei antimony-tungsten-gold group near Villasalto and Ballao (Su Suergiu, Genna Ureu, and neighbours), about 9.15, 39.45, 9.42, 39.70 | Leaves the Quirra and Monte Ollasteddu group for training. Roughly 4 to 6 test sites |
| C. South Tuscany and north Lazio antimony-gold | Carbonate-hosted (Carlin-like) and epithermal gold with Sb and Hg | 10.3, 42.2, 12.3, 43.6 | 0 gold sites in the registers. Stand-ins: 11 antimony sites in Toscana in the abandoned-mine layer (7 in the southern group, 4 in the northern group); 43 cinnabar sites; 3 alunite sites in Toscana and 4 in Lazio; 4 permit applications that name gold | ISPRA `Siti minerari dismessi` (`Minerali` field); `permessi_istanze` | Northern group toward Larderello and Siena: Cetine di Cotorniano, Selva, La Selva di Casal di Pari, Pietratonda II. Test box about 11.0, 42.85, 11.4, 43.30. 4 sites | Trains on the Manciano, Capalbio and Scansano group near Amiata and Latera, tests on the Larderello side. Cetine is the type locality for this style |
| D. Placer layer (rules, no training) | Pleistocene and recent alluvial gold | Piemonte and Lombardy plain edge, about 7.5, 44.9, 9.4, 45.8 | 2 register sites (Ticino) plus Bessa and upper Ticino Roman workings from papers | GeMMA; literature | None. Not scored | Too few labels. Map glacial outwash and terraces downstream of model A source areas |
| E. Calabria and Peloritani | Basement polymetallic veins, gold only as anomalies | 15.0, 37.8, 17.3, 39.8 | 0 | None | None | No labels. At most apply model B2 unchanged and call it a hypothesis |
| Rest of Italy | No known gold system | — | 0 | — | — | Show as "not assessed" |

A note on model C labels. The 11 Toscana antimony sites are: Cetine di Cotorniano, Selva o Greppoli, La Selva di Casal di Pari, Pietratonda II (north); Tafone, Macchia Casella, Poggio Monticchio, Capita, Poggio Bellino, Pereta, I Salaioli (south). Three of the southern sites list stibnite together with cinnabar or sulphur.

How to validate each model:
- Use leave-one-valley-out (model A) or leave-one-cluster-out (B, C) as the main cross-validation, plus the named unseen district at the end, once.
- Report the top-10% capture with its binomial range. For 6 test sites: 4 of 6 gives 22% to 96%; 3 of 6 gives 12% to 88%. For 4 test sites: 3 of 4 gives 19% to 99%. Even the whole Western Alps set scored by cross-validation (39 sites) gives about plus or minus 16 points.
- Also report mean percentile rank of held-out sites. It uses more of the information than a single cut-off.
- Count clusters, not points. Register rows that are one mine field must be merged before scoring.

### 6. What carries over from the Australian pipeline

Carries over unchanged:
- The grid-cell frame, label buffering, spatial block validation, top-10% capture, and the model code.
- Distance to faults, fault density, distance to lithological contacts, fault orientation relative to a preferred strike.
- Magnetics and gravity as features, if national grids exist at useful resolution (another agent checks this).
- Terrain derivatives from a DEM.

Needs an Italian equivalent:

| Australian feature | Italian equivalent | Source seen in this session |
|---|---|---|
| Greenstone (mafic-ultramafic volcanic host) | Model A: Monte Rosa and Sesia gneiss and micaschist; Piemonte calc-schist with ophiolite ("calcescisti con pietre verdi") as fluid source and host. A2: serpentinite and peridotite of the Voltri unit. B1: Oligocene-Miocene andesite and dacite. B2: Paleozoic "Porfiroidi", schist and mylonite, as opposed to granite. C: carbonate breccia units under flysch | `Unita' tettoniche` and `Litho1` in the 1:1M service; `tipo_lito_incass` in GeMMA; `inc_1` and `eta_inc_1` in the Sardinia layer |
| Granite-greenstone contacts | Nappe contacts and late faults (A); dome and diatreme margins (B1); shear zones (B2); fault and seal intersections (C) | Layer 4 `Tettonica` and layer 1 `Faglie` in the 1:1M service |
| Craton-scale shear zones | Aosta-Ranzola, Ospizio Sottile, Simplon and Canavese systems (A); Baccu Locci shear zone (B2); normal faults of the Tuscan extensional province (C) | Papers above; 1:1M faults |
| Preferred structural strike | 135 degrees for most Monte Rosa veins, 30 at Val Toppa; N140, N40 and north-south at Furtei; 70 at Osilo | `direzione` in the 1973 layer; `strike_1` in the Sardinia layer; Ruggieri et al. 1997 |
| Metamorphic grade | Alpine metamorphic facies and age of peak metamorphism | Not in the 1:1M attributes. Needs a metamorphic map of the Alps. Not verified |
| Intrusions | Oligocene dykes and plutons (A); Tertiary domes (B1); late-Variscan granite and dykes (B2); Neogene Tuscan plutons and geothermal fields (C) | `Litho1` granite, tonalite, diorite classes; papers |
| Regolith | Quaternary cover, glacial deposits, ice and lakes as a mask of hidden bedrock | Quaternary units in the geology service |
| Surface geochemistry | Stream sediments (Sardinia has 33,000 historic samples; open access not verified); pathfinders As, W, Sb, Bi (A); As, Sb, Te, Cu, Hg, Ba (B1); As, Sb, W, Pb (B2); Sb, As, Hg, Tl, Ba (C) | Another agent covers geochemistry |
| Mines and occurrences register | GeMMA mine sites; Sardinia metallogenic layer; antimony and mercury mines as stand-ins in Tuscany; exploration permits as an independent check | Section 4 |

New features the Australian model did not need:
- Thermal springs with Sb, As and Hg chemistry and distance to geothermal fields (model C). The ISPRA `hydrotermal_springs` layer has 241 points.
- Satellite alteration (clay, alunite, silica, iron oxide) for Sardinia and parts of Tuscany. Useless under forest and snow in the Alps.
- Elevation, slope, glacier and permanent snow mask (model A).
- Catchment position downstream of bedrock gold (placer layer).

No equivalent:
- Dense open drilling. I found no open national mineral drillhole layer in the ISPRA mining items I listed. Not proven absent.
- Regolith-landform mapping and laterite geochemistry.
- Archean rock types (komatiite, banded iron formation) and craton-scale high-resolution aeromagnetics as a lithology proxy.
- A large, uniform label set. The Yilgarn has thousands of gold points; Italy has tens.

### 7. Main risks

1. Very few labels. 53 gold mine sites nationally, 39 in the main district, fewer after merging duplicates. Any model with more than a handful of free parameters will overfit. Prefer simple models (weights of evidence, logistic regression, shallow trees) and report ranges.
2. Label bias. Registers hold mines with concessions since 1870. They miss showings, Roman and medieval workings, and modern discoveries (Cannero is not in GeMMA; Monte Ollasteddu is in the Sardinia layer but not in GeMMA). Coordinates are concession points, not vein traces.
3. Mixed deposit types. Gold as a by-product of copper, tungsten or lead-zinc sits in the same field as true gold lodes. Each label needs a type flag before training.
4. Stand-in labels in Tuscany. Antimony mines are not gold deposits. A model trained on them maps the antimony system. Say so on the map.
5. Map scale. The national geology is 1:1,000,000. Veins are 1 to 10 m wide and 1 to 3 km long. Ultramafic hosts are not resolved in `Litho1`. A 500 m cell on 1:1M polygons mostly encodes the tectonic unit.
6. Steep terrain. In the Alps a 500 m cell can span 400 m of relief and several nappes. Map faults are projected traces; dip matters and is not in the national layer.
7. Forest, snow and ice. Remote-sensing alteration and surface geochemistry are weak or missing over most of model A.
8. National border. The Monte Rosa belt continues into Switzerland. Italian layers stop at the border, so distance and density features have edge effects in the best ground.
9. Protected areas and towns. Much of the Alpine ground is in parks or Natura 2000 sites (the Lavagnina gold area is inside a regional park per Scarsi et al. 2019). Tolfa, Campi Flegrei and Vulcano are settled or protected. Keep these cells in training, mask them only when reporting targets.
10. Honest expectation. Italy's verified gold endowment is small: at least six tonnes at Furtei, an old district at Monte Rosa that closed in 1961, and unmined prospects elsewhere. The map will rank ground inside known belts. It should not be read as a forecast of new economic deposits.

### 8. Not verified or blocked

- OpenAlex API: worked for about 40 searches, then HTTP 429. The response said the free daily budget for this network address was used up and resets at 09:50 UTC. Remaining searches went through Crossref.
- `https://www.isprambiente.gov.it` (ISPRA main site, including the mines and quarries project pages and the GeoMin page): connection failed after 21 s on three tries. So the ISPRA text pages on GeMMA, GeoMin and the national exploration programme were not read. The portal page https://portalesgi.isprambiente.it/?page_id=7419 says GeoMin is available only for some regions; I could not open its target.
- `https://gemma.isprambiente.it` and `https://geoportale.isprambiente.it`: host name does not resolve. They were guesses and may not exist.
- `https://sgi2.isprambiente.it/arcgis/rest/services`: no response (code 000).
- ScienceDirect pages (Fulignati and Sbrana 1998; Gourcerol et al. 2022 full text; Horn et al. 2021 on cobalt in Europe; Monna et al. 2014): the browser returned an empty page. Not read.
- MDPI pages (Fregola et al. 2023; Mondlane et al. 2026): HTTP 403. Only the OpenAlex abstracts were read.
- GeoScienceWorld and Lyell Collection pages (Curti 1987; Pettke and Diamond 1997; Valera et al. 2018 full text): the DOI led to a Crossref chooser page. I did not click through. Valera's abstract came from the Crossref API.
- American Journal of Science page for Diamond 1990: only 775 bytes of text came back. Not read.
- Copernicus meeting pages (Vella et al. 2025): the site showed an outage notice instead of the abstract.
- ISPRA legal notes page (https://portalesgi.isprambiente.it/?page_id=6700): reached, but it is a privacy and cookie text. I found no data licence statement on it. Licences in section 4 come from the portal item records only.
- Licence of the `hydrotermal_springs` layer and of the 1:1M geology: no licence on the portal items I found. The geology agent should confirm.
- Whether the Sardinia stream-sediment data (33,000 samples) is open: not checked.
- A metamorphic facies map of the Alps in digital form: not searched.
- Exact number of independent gold systems after merging duplicate register points: not computed.
- Gold in Campi Flegrei, Ischia or Tolfa: no verified source found.
- Calabria gold: no verified gold-specific source. Only a review abstract on polymetallic veins.
- Published prospectivity scores for Italy: none found. Absence is not proven; the search was cut short by the OpenAlex limit and by blocked full texts.

### 9. What this means for an Italy gold model

- The Australian label layer (state register of gold mines, deposits and occurrences) is replaced by three things: GeMMA `Siti minerari` for the Alps, the ISPRA Sardinia metallogenic layer for Sardinia, and antimony and mercury mine sites as stand-ins for Tuscany. The 1973 ore-body layer adds strike and host unit for the main lodes.
- The Australian geological map layer is replaced, at national level, by the ISPRA 1:1M units, faults and tectonic units. It covers every proposed model area. It is too coarse for host-rock detail; finer maps are needed and are another agent's topic.
- The exploration permit layer has no Australian twin in the pipeline but is useful here as an outside check: 16 of 49 permits name gold, 9 of them in Piemonte and 4 in Toscana, which matches the model areas chosen above.
- Missing: an open drillhole layer, a national gold occurrence (not mine) layer, a digital metamorphic grade map, and any prior Italian prospectivity benchmark to compare against.
- The honest deliverable is a mosaic of three or four small regional maps with wide error bars, plus a placer layer and a large "not assessed" area. That is still "a prediction map for all of Italy", but it says where the data can support a prediction and where it cannot.

---

## Italy gold labels: open lists of gold mines, deposits and occurrences

Research date: 2026-12-30. Probes only, no bulk download. Probe output is in `D:/earthmine_data/scratch/italy_probe/gold_labels/`.

### Summary

- Italy has open gold labels, but few. The best sources are all on one public ISPRA ArcGIS server (`sinacloud.isprambiente.it`).
- **GeMMA "Siti minerari 1870 - 2023"** (ISPRA, CC BY 4.0): 3,009 mining sites, **53 list gold**. Almost all are in Piemonte (45). These are old mining concessions, not occurrences.
- **RIMIN / GEOMITAL** (the 1980s to 2005 state basic mineral exploration programme, served by ISPRA): 5,304 mineral occurrence points. **593 are flagged for gold** (583 have a point). About 138 are river placers. **No licence is stated** and the gold element code had to be inferred. This is the largest gold point list found.
- **Carta metallogenica della Sardegna** (ISPRA server): 634 points, **50 list gold**. No licence stated.
- **EGDI / Minerals4EU** (CC BY 4.0): 34 Italian gold records. All 34 are copies of ISPRA GeMMA sites. It adds nothing new for Italy.
- USGS MRDS could not be reached (host timed out on every try). Mindat is blocked by a bot check and its API needs a key. Wikidata is CC0 but was not queried.
- Open drillholes: collar locations only (8,185 RIMIN drillhole points, mostly Sardinia). No open logs or assays were found.
- **Usable count:** roughly 650 to 700 gold points before de-duplication, falling on about 500 distinct 500 m cells in mainland Italy plus about 50 points in Sardinia. Only about 100 of these carry a clear open licence or are true mines. Western Australia had about 14,000. Italy has about 3% to 5% of that, heavily clustered in one district (Monte Rosa, Piemonte).

### How to read the counts

- "Gold" means the commodity text holds `Oro`, `Au` or `aurifer*` as a whole word or token. A plain `LIKE '%oro%'` also matches `fluoro`, `cloro`, so each match list was checked by eye.
- Region counts come from server-side grouped counts where the layer has a region field. For GEOMITAL the layer only has a two-letter province code, so regions were mapped from provinces by hand.

### Verified datasets

All ISPRA REST layers below answered anonymous requests with HTTP 200. All support `returnCountOnly`, `outStatistics` with `groupByFieldsForStatistics`, and paging (`resultOffset`, `resultRecordCount`), unless noted. Paging was tested on GeMMA layer 1 (offset 3000) and RIMIN layer 1 (offset 5300).

| # | Name | Provider | What it is | Access and exact URL | Format | Count | Coverage and scale | Licence (quote, URL) | How verified |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Dataset Siti minerari 1870 - 2023 (GeMMA, layer `Siti minerari`) | ISPRA, Servizio Geologico d'Italia | National inventory of mining concessions since 1870, all solid first-category minerals | ArcGIS REST: `https://sinacloud.isprambiente.it/arcgisina/rest/services/db_minerario_inspire/gemma_db4/MapServer/1` | JSON, geoJSON, PBF | 3,009 points. Gold: 53 | All Italy. Point per concession. | "Creative Commons – Attribuzione – versione 4.0". Item page: `https://sinacloud.isprambiente.it/portal/home/item.html?id=2a9503a3acce4e85bad4798e8a6a2fb4` | `?f=json` metadata, count query, grouped counts, fetched the 53 gold records (88 KB) |
| 2 | Dataset - Minerali estratti 1870 - 2023 | ISPRA | Same sites, one row per site and mineral | ArcGIS REST: `https://sinacloud.isprambiente.it/arcgisina/rest/services/db_minerario_inspire/Minerali_gemma/MapServer/1` (layer 0 is identical) | JSON, geoJSON, PBF | 4,153 rows. `Oro` 52, `Cuprite aurifera` 1 | All Italy | "Creative Commons – Attribuzione – versione 4.0". Portal item `95f211d228294ac5b4fbdb886c7243d4` | metadata, grouped count on `minerali_estratti_` (106 values) |
| 3 | Siti minerari dismessi (census, update 2006) | ISPRA (ex APAT) | Older version of dataset 1 | ArcGIS REST: `https://sinacloud.isprambiente.it/arcgisgeo/rest/services/servizi/siti_minerari_dismessi/MapServer/0` | JSON, geoJSON | 2,342 points. Gold: 43 | All Italy | "Creative Commons – Attribuzione – versione 4.0". Portal item `f698f19a9b2e45ecba61d82e77d52d4f` | metadata, counts, fetched 43 gold records (30 KB) |
| 4 | RIMIN `rimin_2023_` (GEOMITAL occurrences, indications, drillholes, sample sites) | ISPRA server. Source: RIMIN, Ricerca mineraria di base (MASE-UNMIG, 1982-2005) | State exploration programme archive: occurrence points with minerals, elements, morphology, host rock, notes | ArcGIS REST: `https://sinacloud.isprambiente.it/arcgisina/rest/services/db_minerario_inspire/rimin_2023_/MapServer` | JSON, geoJSON | Layer 1 `geomital`: 5,304 points. Gold-flagged: 593 ids, 583 with a point | Mainland Italy and Sicily for GEOMITAL. Sardinia only as points without commodity. | **No licence stated** (portal item `546e2d10bb474a9e912232a1534b9118` has empty licence field) | metadata for 60 layers and tables, counts, grouped counts, fetched the gold subset (about 450 KB) |
| 5 | Dataset Aree indiziate RIMIN | ISPRA server, RIMIN source | Municipalities flagged as mineral-indicated, by element | ArcGIS REST: `https://sinacloud.isprambiente.it/arcgisadv/rest/services/db_minerario/Tot_aree_indiziate_rimin/MapServer/0` | JSON, geoJSON, PBF | 1,710 polygon rows. `minerale_n = 'Au'`: 71 | All Italy, municipality polygons | **No licence stated** (item `4d967298226941f7b2264f857e3e4ee0`) | metadata, grouped counts, attribute-only fetch of 71 rows |
| 6 | Mappa metallogenica della Sardegna (`mappa_metallogenica_della_sardegna_v17_corretta`) | ISPRA server | Sardinian deposits and indications with up to 10 commodities, class, morphology, genesis, works | ArcGIS REST: `https://sinacloud.isprambiente.it/arcgisadv/rest/services/Hosted/mappa_metallogenica_status/FeatureServer/0` | JSON, geoJSON, PBF | 634 points. Gold in any `mat_*`: 50 | Sardinia only. EPSG:3003. | **No licence stated** (item `400e83c128d94ee0889ae3c803ad08e4`) | metadata, grouped counts, fetched 50 gold records |
| 7 | Dataset Carta mineraria - corpi minerari anno 1973 | ISPRA | Ore bodies digitised from the 1973 Carta Mineraria d'Italia | ArcGIS REST: `https://sinacloud.isprambiente.it/arcgisadv/rest/services/Hosted/CorpiMinerari1973_point_tot/FeatureServer/0` | JSON, geoJSON, PBF | 475 points. `compon1 = 'Au'`: 7 | All Italy, national map scale | **No licence stated** (item `1d65c5a2806742edb3c5b465f8110b8f`) | metadata, grouped count, fetched 8 records |
| 8 | Dataset Permessi e istanze | ISPRA | Current and recent exploration permits and applications (the commercial layer) | ArcGIS REST: `https://sinacloud.isprambiente.it/arcgisadv/rest/services/Hosted/permessi_istanze/FeatureServer/0` | JSON, geoJSON, PBF | 49 polygons. 16 name gold | All Italy | **No licence stated** (item `462626b34b1a466484dca3e54c787999`) | metadata, attribute-only fetch of all 49 rows |
| 9 | Miniere attive | ISPRA | Active mines | ArcGIS REST: `https://sinacloud.isprambiente.it/arcgisina/rest/services/db_minerario_inspire/miniere_attive/MapServer/0`. WFS and WMS GetCapabilities also return 200. | JSON, geoJSON, PBF, WFS | 76 points. Gold: 0 | All Italy | "Creative Commons – Attribuzione – versione 4.0" (item `c48c495286244342b9d68bc9a6abedae`) | metadata, grouped count on `commoditytype` |
| 10 | Prospezioni e risorse 25k (CARG), layer `Risorse e prospezioni` | Servizio Geologico d'Italia - ISPRA | Point features from the CARG geological sheets: mines, quarries, springs, boreholes | ArcGIS REST: `https://sinacloud.isprambiente.it/arcgisgeo/rest/services/geo/SGI_ISPRA_Prospezioni_e_risorse25k/MapServer/1` | JSON, geoJSON | 29,895 points. Gold-like `mineralizzazione`: 3 | Only where CARG 1:50,000 sheets exist | **No licence stated** (item `bf0327090f9946c8a6f5a22788e12950`). Copyright text: "Servizio Geologico d'Italia - ISPRA" | metadata, grouped counts on `tipo` and `mineralizzazione` |
| 11 | MIN4EU harmonized dataset "Minerals Inventory" (`ms:egdi_mineraloccurrences_inspire`) | EuroGeoSurveys / EGDI (hosted by GEUS) | Pan-European mineral occurrences in INSPIRE form | WFS 2.0: `https://maps.europe-geology.eu/wfs/` (the old `data.geus.dk/egdi/wfs` redirects to a 404). File: `https://maps.europe-geology.eu/egdidatasets/mintell4eu/m4eu20211209.gpkg` | GML, geojson; GeoPackage | 187,386 features. `country = 'Italy'`: 2,610. Italy gold: 34. GeoPackage is 227,598,336 bytes (HEAD) | Europe | "Creative Commons BY 4.0". `https://metadata.europe-geology.eu/record/basic/5f8008e9-7928-4ef3-a0d2-42e70a010833?language=eng` | GetCapabilities (568 types), DescribeFeatureType, `resultType=hits`, fetched 34 gold records (41 KB), HEAD on file |
| 12 | `ms:egdi_mineraloccurr_precious_metals` | EGDI | Older precious metals occurrence layer | Same WFS | GML, geojson | 6,014 features. `country = 'ITA'`: 36 (34 gold, 2 silver) | Europe | Not checked for this layer | hits and fetch of 36 records (17 KB) |
| 13 | Regione Toscana - Banca Dati Risorse Minerarie (BD_RIMI) | Regione Toscana, Consorzio LaMMA | Mining sites of Tuscany with tables and scanned sheets | File: `https://www502.regione.toscana.it/geoscopio/download/geologia/bd_rimi/BD_RIMI.zip` | zip | 965,227,704 bytes (HEAD). Contents not opened. | Tuscany | **No licence stated** in the catalogue record (`https://data.europa.eu/api/hub/search/datasets/r_toscan-69506fc1-d275-441f-af4d-d17aa310c4a4`) | catalogue record read, HEAD 200 |
| 14 | Sardegna SIRA mining cadastre (`Sito minerario`, `Gallerie minerarie`, `Pozzi minerari`, `Scavi a cielo aperto`, `Aree minerarie 2011`) | Regione Sardegna | Mine sites and workings. No commodity field. | ArcGIS REST: `https://www.sardegnasira.it/arcgiswa/rest/services/metadati/Metadati/MapServer` layers 104, 47, 93, 106, 180 | JSON | 183 polygons, 354 points, 24 points, 87 polygons, 103 polygons | Sardinia | Catalogue record gives `https://creativecommons.org/licenses/by/4.0/` (`https://data.europa.eu/api/hub/search/datasets/r_sardeg-20200228-143522`) | metadata and counts |
| 15 | Wikidata | Wikimedia | Community knowledge base | Not queried (licence check only) | - | - | - | "available under the Creative Commons CC0 License". `https://www.wikidata.org/wiki/Wikidata:Copyright` | page read |

### Service details

#### 1. GeMMA `gemma_db4/MapServer` (maxRecordCount 2000, paging yes, statistics yes)

- Layer 1 `Siti minerari` (points, 3,009). Layer 0 `Strutture deposito` (28 points, waste facilities). Tables 2 to 29 include `Giacimenti` (2,763), `Decreti` (1,653), `Concessionari` (1,526), `Scarti` (993), `Piani_minerari` (2,866), `Minerali` (122), `Litologie` (63).
- Fields on layer 1: `codice`, `nome`, `località`, `comune`, `provincia`, `regione`, `quota`, `estensione`, `periodo_di_coltivazione`, `max_produzione_annuale`, `profondità_max_coltivazione`, `profondità_min_coltivazione`, `minerali_estratti`, `giacimento`, `scarti`, `situazione`, `status`, `gruppi_minerali`, `x_25832`, `y_25832`, `tipo_giac`, `tipo_lito_incass`, `tipo_lito_superf`, `morfo_giac`, `dim_longitudinale`, `dim_trasversale`, `spessore`, `sist_colt`, `trattam_minerale`, `fonte`, `riferimento`, `longitude`, `latitude`, plus risk and land-use fields.
- All sites by `status`: abbandonato 2,348; cura e manutenzione 447; non operativo 89; operativo 68; storico 34; fattibilità 1; blank or null 22.
- **Gold (53 sites)** by `regione`: PIEMONTE 45, TRENTINO ALTO ADIGE 4, VALLE D`AOSTA 2, LOMBARDIA 1, SARDEGNA 1. Toscana, Liguria and Calabria have none.
- Gold as the only mineral (`minerali_estratti = 'Oro'`): 39. Gold listed first: 44. The rest list gold as a by-product (for example Traversella, Predoi, Calceranica).
- Gold sites by `status`: abbandonato 38, cura e manutenzione 13, non operativo 2. No operating gold mine.
- Deposit type: `tipo_giac` metamorfico 42 of 53; `morfo_giac` mostly filone (vein). This fits orogenic vein gold.
- Dates: `periodo_di_coltivazione` filled for all 53 (for example `1852/1951`). Production: `max_produzione_annuale` filled for 15 of 53. Area: `estensione` filled for 51.
- Coordinates: UTM 32N metres plus lat/long. The source values look rounded to 5 or 10 m, but the point is one per concession, so real position error is hundreds of metres. Five gold sites share a coordinate pair with another (one group of 3, one of 2). Across all 3,009 sites, 421 share coordinates with another site and 22 have no coordinates.

#### 3. Siti minerari dismessi 2006 (maxRecordCount 1000, paging yes)

- Fields: `Name` (code), `Situazione`, `Provincia`, `Regione`, `Nome`, `Estensione`, `Giacimento`, `Comune`, `Minerali`, `Quota`, `Max_produz`, `Latitudine`, `Longitudin`, `Periodo_di`, `Scarti`, `IGM`, risk fields.
- Gold 43 by `Regione`: PIEMONTE 37, TRENTINO ALTO ADIGE 3, VALLE D`AOSTA 2, SARDEGNA 1. Use dataset 1 instead; this is the older copy.

#### 4. RIMIN `rimin_2023_/MapServer` (maxRecordCount 1000, paging yes, statistics yes)

Layers:

| id | Layer | Geometry | Count | Fields |
|---|---|---|---|---|
| 0 | fondo_marino | point | 373 | seabed sample sites |
| 1 | geomital | point | 5,304 | `codice`, `x_coord`, `y_coord` |
| 2 | sardegna_batea | point | 1,449 | pan concentrate sample sites: `num_conv`, `convenzion`, `codice_cam`, `coord_x`, `coord_y` |
| 3 | sardegna_geoc | point | 16,325 | geochemical sample sites, same fields |
| 4 | sched_b | point | 117,669 | sample sites: `num_conv`, `camp_ric`, `tipo_camp`, `ncamp`, `nigm`, coordinates |
| 5 | indizi_TUTTI | point | 7,820 | `codice`, `geolog`, `zona` (italia 5,305; sardegna 2,295; pcn 220) |
| 6 | sondaggi | point | 8,185 | drillhole collars: `num_conv`, `prov`, `num`, `long`, `lat` |
| 7 | convenzioni | line | 68 | project area outlines |
| 8 | carta_geologica | polygon | 23,678 | `geologia`, `cod_geo`, `legenda` |

Tables 9 to 59 hold the attributes. The useful ones for labels (join on `id` = `codice`):

- 21 `tab_geomital` (5,450): `id`, `zona`, `sottoz`, `tipom` (M 3,605; I 1,836), `deno` (name), `comu`, `prov`, `classec` (1 to 6), `tipologia`, `etat`, `litotit` (host rock), `note`.
- 25 `tab_geomital_elupr` (6,851): main useful elements, as numeric codes. 26 `tab_geomital_eluse` (1,428): secondary elements. 24 `tab_geomital_ele` (203).
- 29 `tab_geomital_miner` (9,806): minerals by name. 28 `giaci`, 31 `morfo`, 23 `distrmin`: body shape and ore texture. 22 `tab_geomital_bib` (11,686): references.
- 57 `tab_miniere_rimin` (465 mines) with 49 `tab_miniera_PRODUZIONE` (1,409 rows) and 48 `OCCUPAZIONE`.
- 9 `geomin_00_convenzioni` (68 project names). Gold projects include "Mineralizzazioni ad oro invisibile nella Toscana meridionale", "L'oro nelle Alpi Occidentali", "Oro alluvionale della Pianura Padana".
- 10 to 20 `tab_geomin_*`: lists of work done per project (surveys, sampling, drilling) with report references. No data values.

Gold in GEOMITAL:

- The service has **no lookup table for the element codes**. Code `134` was taken as gold by inference: 418 occurrences name a gold mineral in `miner` (`ORO` 308, `PIRITE Au` 54, `ORO ?` 25 and similar) and 399 of them carry code 134. Codes 135, 121, 122, 123 behave like Ag, Pb, Zn, Cu. Treat this as likely, not confirmed.
- Flagged for gold by any route: **593 occurrence ids**. Main element 134: 451. Secondary element 134: 123. Gold mineral named: 418. A point exists in layer 1 for 583.
- `tipologia`: PLACER 138 (river gold in the Po plain), blank 411, STRATABOUND 30, others 14. **Non-placer: 455. Non-placer with gold as a main element: 313.**
- `classec`: class 3: 364; class 2: 118; class 1: 67; class 4: 42; class 5: 2. The meaning of the classes is not defined in the service. Class 1 includes known mines (Pestarena). Class 4 notes read like stream-sediment signals.
- By region (from `prov`): Piemonte 388, Lombardia 71, Valle d'Aosta 53, Trentino-Alto Adige 23, Liguria 22, Emilia-Romagna 10, Toscana 7, Lazio 3, Veneto 3, Calabria 2, Sicilia 2, Marche 1, Switzerland (TI) 1, no province 7.
- `zona` for all GEOMITAL rows: IS 3,240; IC 1,539; IM 407; SI 251. **Sardinia is not in the GEOMITAL attribute tables.** The 2,295 Sardinian points in `indizi_TUTTI` have no commodity in this service.
- Coordinates: `y_coord` is rounded to 10 m on all 583 gold points. Only 458 distinct locations: 125 points share a location with another. Some notes say "UBICAZIONE INCERTA". Expect errors of 100 m to 1 km.

#### 5. Aree indiziate RIMIN (maxRecordCount 2000)

- Fields: `cod_reg`, `cod_prov`, `pro_com`, `comune`, decree flags `dm_1983` to `dm_2005`, `minerali`, `minerale_n`, `minerale_ordin`.
- `minerale_n = 'Au'`: 71 rows by `cod_reg`: 9 (Toscana) 42; 20 (Sardegna) 18; 4 (Trentino-Alto Adige) 3; 12 (Lazio) 3; 2 (Valle d'Aosta) 2; 1 (Piemonte) 1; 3 (Lombardia) 1; 18 (Calabria) 1.
- This is the only source that marks southern Tuscany and Sardinia as gold ground at national scale. It is whole municipalities, not points.

#### 6. Mappa metallogenica della Sardegna (maxRecordCount 2000)

- Fields: `nome`, `mat_1` to `mat_10` (commodities), `classe_1..3` (Vene, Skarn, Idrotermale, Porphyry, Epitermale and others), `morfo_*`, `gen_*`, `eta_*`, `min_1..10` (minerals), `lavori_1..3` (Miniera inattiva, Ricerca), `status_1` (Indizio 373, Deposito 243, Giacimento 15), `x`, `y`.
- Gold in any `mat_*`: 50 (Indizio 25, Deposito 25). Gold as `mat_1`: 3. Classes: Vene 27, Porphyry 7, Epitermale 3. Named sites include Furtei - Santu Miali, Osilo, Monte Ollasteddu, Baccu Locci.
- The `x`, `y` attribute fields are broken on some rows (values like 1.5e23). The geometry is fine. A few points share one location.

#### 8. Permessi e istanze (maxRecordCount 2000)

- Fields: `name`, `tipo`, `societa`, `elem1` to `elem6`, `descriptio`, `link_via`, `regione`.
- `tipo`: Permesso di ricerca 29, Istanza di permesso 10, Permesso di ricerca - scaduto 6, Concessione 3, Istanza di concessione 1.
- 16 name gold: Piemonte 9, Toscana 4, Emilia Romagna 1, Liguria 1, Sardegna 1.

#### 10. CARG `Risorse e prospezioni` (maxRecordCount 2000)

- Fields: `foglio`, `codice`, `tipo`, `mineralizzazione`, `temperatura`.
- `tipo` counts of interest: miniera inattiva 518, miniera attiva 49, manifestazioni di interesse minerario 57, sondaggio per ricerca mineraria 213, pozzo per ricerca mineraria 113.
- `mineralizzazione` is free text and often misused. Gold-like values: `Au` 1, `Au-Ag` 1, `Af,Sb,W,Au` 1.

#### 11. EGDI WFS (`https://maps.europe-geology.eu/wfs/`)

- MapServer WFS 2.0. `resultType=hits` works. FES filters work. `outputFormat=geojson` works.
- `ms:egdi_mineraloccurrences_inspire` fields: `inspireid`, `inspirens`, `country`, `name`, `longitude`, `latitude`, `occurrence_type`, `deposit_group`, `deposit_type`, `commodity`, `commodity_importance`, `rank`, `commodity_group`, `mine_status`, `mining_activity_types`, `endownment`, `reserves`, `resources`, `unfc`, `totalproduction`.
- Italy gold: 34 records, all `inspirens = ISPRA.IT`, ids like `MS01103033_mo` (the GeMMA codes). `occurrence_type`: occurrence 32, mineral deposit 2. `deposit_type`, reserves, resources and production are all empty.
- Other counts for Italy: `ms:egdi_mines` 2,373; `ms:egdi_mineraloccurr_base_metals` 425 (`country = 'ITA'`).

### Not verified or blocked

- **USGS MRDS (`mrdata.usgs.gov`)**: `https://mrdata.usgs.gov/mrds/` and the WFS at `/services/wfs/mrds` timed out with 0 bytes on six tries (curl and the headless browser, 30 to 90 s). `http://` returns a 301 to https, then the same timeout. No Italian count obtained. ScienceBase catalogue search returned only US regional MRDS items. Needs a retry from another network.
- **USGS global gold compilations**: the GIS versions sit on the same unreachable host. `https://pubs.usgs.gov/of/2005/1294/` returned 200 but it is PDF reports, not a point file.
- **Mindat**: `https://www.mindat.org/copyright.php` returned 403 behind a Cloudflare bot check. Not bypassed. The API (`https://api.mindat.org/v1/`) returns 401 without a token: **manual: needs login (API key)**. Licence not verified.
- **Wikidata**: licence verified (CC0). Content not queried by instruction.
- **ISPRA main website** (`www.isprambiente.gov.it`, GeMMA project page): 403 "Web Page Blocked" in the browser; curl connection closed. The data services on `sinacloud.isprambiente.it` were used instead.
- **ISPRA portal RIMIN page** (`.../sites/#/miniere/pages/aree_indiziate_per_comuni`): "This site requires ArcGIS credentials." **manual: needs login.** The RIMIN REST service itself answers without login but states no licence. Ask ISPRA before publishing anything built on it.
- **GeMMA file download and metadata sheet**: the portal items show "Download" and "Scheda Metadati" text, but the link targets are stripped in the REST response. The REST query route works, so this does not block anything.
- **Token required**: `arcgisgeo/rest/services/Hosted` and `arcgisadv/rest/services/dbmin_DB_gemma/minerali_estratti` return error 499.
- **`sgi2.isprambiente.it`**: TLS certificate name mismatch. Not used.
- **Minerals4EU-schema views** on ISPRA (`db_minerario_inspire/db_minerario_inspire`, `webgis_miniere_2023`): grouped statistics fail with error 400. Simple filters work and show the same 52 gold rows.
- **ProMine and MINVENTORY**: no separate open service was found. `ms:egdi_mineraloccurr_precious_metals` may be the ProMine layer; that was not confirmed.
- **EGDI terms of use** (`https://maps.europe-geology.eu/terms.pdf`): 404. The licence quote comes from the layer metadata record.
- **Toscana BD_RIMI**: file exists (965 MB) but was not opened, so the number of gold sites and the licence are unknown.
- **GEOMITAL element code table and `classec` definitions**: not in the service. The RIMIN documentation is needed.
- **OpenAlex**: rate limit hit ("Insufficient budget"). No key was requested. No literature check done.
- **Web search**: a search-engine query was denied by the session permission system, so sources were found by probing known hosts and catalogue APIs (ISPRA portal search, data.europa.eu). Other regional lists may exist and were not found.
- **Exploration reports and drill logs**: none found open. RIMIN tables list reports by number only.

### What this means for an Italy gold model

Which Australian layer each dataset can replace:

| Western Australia layer | Italian replacement | Fit |
|---|---|---|
| State register of gold mines, deposits, occurrences (labels, about 14,000) | GeMMA gold sites (53) + GEOMITAL gold occurrences (455 non-placer, 138 placer) + Sardinia metallogenic map (50) + 1973 ore bodies (7, the same mines as GeMMA by name) | Weak. About 20 to 25 times fewer points. |
| Mine status and size | GeMMA `status`, `max_produzione_annuale` (15 of 53), `estensione`; RIMIN `tab_miniera_PRODUZIONE`; GEOMITAL `classec` | Partial. No resource or grade figures. |
| Deposit type | GeMMA `tipo_giac`, `morfo_giac`; GEOMITAL `tipologia`, `morfo`, `giaci`; Sardinia `classe_*` | Usable to split vein, placer, epithermal, porphyry. |
| Drilling (separate evidence) | RIMIN `sondaggi` (8,185 collars; CA 3,531, SS 1,477, NU 1,400) and CARG mineral boreholes (326) | Locations only. No depth, logs or assays. |
| Surface geochemistry (separate evidence) | RIMIN sample sites: `sched_b` 117,669, `sardegna_geoc` 16,325, `sardegna_batea` 1,449 | Locations only in this service. Values not served. |
| Tenements (commercial layer) | `permessi_istanze` (49 polygons, 16 for gold) | Small but current. |
| Prospective-ground hint | Aree indiziate RIMIN, `Au` municipalities (71 rows) | Coarse. Good for a sanity check in Toscana and Sardegna. |

What is missing or risky:

1. **Volume.** After removing placers and merging GeMMA with GEOMITAL, there are about 500 hard-rock gold points on about 370 distinct 500 m cells in mainland Italy, plus about 50 in Sardinia. Only 13 GEOMITAL gold points lie within 500 m of a GeMMA gold site (47 within 1 km), so the two lists are mostly different places, but many are neighbours in the same vein fields.
2. **Clustering.** About two thirds of all gold points are in Piemonte, mainly the Monte Rosa, Valle Anzasca and Ossola vein fields, with a second group in the Ovada area and Valle d'Aosta. Spatial block validation will have few independent blocks. A national score will mostly measure "is this the Western Alps".
3. **Different gold systems.** Western Alps veins are orogenic. Sardinia (Furtei, Osilo) and southern Tuscany are epithermal or Carlin-like. The Po plain points are placers and should not be used as bedrock labels. One model for all of Italy mixes these. Tuscany has almost no point labels (7) even though RIMIN flagged 42 municipalities for gold.
4. **Licence.** Only GeMMA, its older census copy and EGDI carry a clear CC BY 4.0 licence. That covers about 53 gold sites. The larger RIMIN, Sardinia and 1973 layers are public on the server but state no licence.
5. **Position quality.** Concession points and 10 m rounded map readings. About one in five GEOMITAL gold points shares a location with another. At 500 m cells, expect labels to fall in a neighbour cell fairly often. Buffering labels by one cell is sensible.
6. **Element coding.** The gold flag in GEOMITAL rests on an inferred code (134). The mineral-name route (418 ids) does not depend on it and gives almost the same set.
7. **No open drill results and no exploration report archive.** This is a plain gap. Italy has nothing like WAMEX.

#### Bottom line

Italy offers about **650 to 700 open gold points** in total (GeMMA 53, GEOMITAL 593, Sardinia 50, with some overlap). About **500 are bedrock gold on the mainland, about 50 more in Sardinia, and about 138 are placers**. Only **53 are confirmed past gold mines under a clear open licence**. Against the roughly **14,000** gold sites used in Western Australia this is about **3% to 5% of the label count**, with worse position accuracy, no size or grade data, and strong clustering in one Alpine district. A prediction map can be made, but it should be scored and presented by district (Western Alps first, Sardinia second), not as one national number.

---

## Italy data research: national geology and structure

Date of probes: 2026-12-30. Label: `geology`. Probe output: `D:/earthmine_data/scratch/italy_probe/geology/out/`.
Research and verification only. Nothing was bulk downloaded. No login, no form, no terms accepted.

### 1. Short summary

- Italy has a **full national geological map as open vector data at 1:100,000**. Provider: ISPRA (Servizio Geologico d'Italia). Licence: CC BY 4.0.
- It can be taken two ways:
  1. **Three zip files** (INSPIRE GML), 116 MB + 79 MB + 85 MB, from ISPRA's ATOM feed. The same three files are also on Zenodo with a DOI.
  2. **ArcGIS REST query** on `sinacloud.isprambiente.it/arcgisgeo`. 2,000 records per request, paging works, GeoJSON works.
- The 1:100,000 map has about **294,000 rock polygons**. The harmonised version has **105 lithology classes**, age in international terms, and a simple "low grade / high grade metamorphic" legend.
- Mapped faults at the same scale: **66,327 lines** (`CGI100K_Tettonica`), typed as normal, reverse, thrust, uncertain.
- Smaller scales are also open as vector: **1:1,000,000** (10,249 polygons, 7,072 fault lines, 460 tectonic-unit polygons, metamorphic grade class) and **1:500,000** (10,400 polygons).
- **CARG 1:50,000** (surveyed at 1:25,000) is open but **covers only about one third of the country**: 210 sheets have vector units. Fold axes exist only here.
- Active faults: **ITHACA** (ISPRA, 3,929 lines, CC BY 4.0) and **DISS 3.3.1** (INGV, WFS, CC BY 4.0). Both verified.
- **Not available as vector**: the Structural Model of Italy 1:500,000 (picture only). **No open national metamorphic map** was found.
- Several old ISPRA endpoints (`sgi2.isprambiente.it`) that the portal and the national catalogue still list are dead or have a bad certificate. Use `sinacloud` and `sgi3`.

**Map to use for a 500 m cell model: the ISPRA 1:100,000 harmonised geology** (zip download), with the 1:100,000 fault lines, plus the 1:1,000,000 map for regional context (tectonic domain, orogenic cycle, metamorphic grade, major faults).

### 2. Verified datasets

All counts are from `returnCountOnly=true` (ArcGIS) or `resultType=hits` / `numberMatched` (WFS, OGC API) in this session.
Base URL for ISPRA ArcGIS: `R = https://sinacloud.isprambiente.it/arcgisgeo/rest/services`

| # | Name | Provider | What it is | Access and exact URL | Format | Size or count | Coverage and scale | Licence (quote, page) | How verified |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Carta Geologica d'Italia 1:100.000, INSPIRE harmonised (download) | ISPRA SGI | Rock unit polygons, lithology, age, event | Direct files. Feed: `https://sgi3.isprambiente.it/download/GE.atom.TOP.en.xml`. Files: `https://sgi3.isprambiente.it/download/gml_zip/Carta_geologica_100k_INSPIRE-GE_nord.zip`, `..._centro.zip`, `..._sud-isole.zip` (also `..._GeoSciML_nord/centro/sud-isole.zip`) | GML in zip | 116,242,765 + 78,835,618 + 84,750,873 bytes (INSPIRE set). GeoSciML set: 117,082,516 + 79,361,424 + 85,357,123 | All Italy, 1:100,000, 277 sheets | "Licence CC-BY 4.0" in the ATOM feed `<rights>` | GET feed 200; HTTP HEAD on all six zips 200 with Content-Length. Zips not opened |
| 2 | Same dataset, Zenodo copy | ISPRA (on Zenodo) | Same three INSPIRE zips | `https://doi.org/10.5281/zenodo.7599556` | GML in zip | Same three file sizes as row 1 | All Italy | cc-by-4.0 (Zenodo record licence field) | Zenodo API search returned the record with the three files and sizes |
| 3 | Geologia_Terra_Mare / ONSHORE | ISPRA SGI | The harmonised 1:100,000 map as a service | ArcGIS REST `R/Geologia_Terra_Mare/MapServer/0` | JSON, GeoJSON, PBF | 285,465 polygons | All Italy, 1:100,000 | No licence on the service. Dataset is CC BY 4.0 (row 1) | `?f=json`, count, point query at Monte Rosa, distinct values, 50-record GeoJSON |
| 4 | SGI_ISPRA_geologia100K | ISPRA SGI | Original 1:100,000 map: units, faults, dips, map points | ArcGIS REST `R/geo/SGI_ISPRA_geologia100K/MapServer` | JSON, GeoJSON, PBF | Units 294,266; faults 66,327; dips 85,998 (see section 3) | All Italy, 1:100,000 | "Dato concesso con licenza CC-BY-4.0" (RNDT record `ispra_rm:Geologia100K_DT`, `https://geodati.gov.it/RNDT/csw`) | `?f=json` per layer, counts, 10 point queries across Italy all returned a unit, 200-record GeoJSON page |
| 5 | SGI_ISPRA_Litologica100k | ISPRA SGI | Lithology map from the 1:100,000 map, 50 classes | ArcGIS REST `R/geo/SGI_ISPRA_Litologica100k/MapServer/1` | JSON, GeoJSON, PBF | 287,776 polygons | All Italy, 1:100,000 | "Dato concesso con licenza CC-BY-4.0", but the same record also says access is "soggetto a richiesta formale" (RNDT, "Carta Litologica 1:100K Dataset") | Count, distinct values, 10 point queries, paged GeoJSON at offset 250,000 |
| 6 | SGI_ISPRA_Geologia1M | ISPRA SGI | 1:1,000,000 map: units, faults, tectonic units | ArcGIS REST `R/geo/SGI_ISPRA_Geologia1M/MapServer` | JSON, GeoJSON, PBF | Units 10,249; faults 7,072; tectonic lines 223; tectonic units 460 | All Italy (lineage says 100%), 1:1,000,000 | "Dato concesso con licenza CC-BY-4.0" (RNDT record `ispra_rm:Meta_Geo_DT000004_RN`). Same record adds "l'accesso è soggetto a richiesta formale" | `?f=json`, counts, group-by statistics, GeoJSON with paging at offset 10,000 |
| 7 | geologicUnits (1:1M) on sgi3 | ISPRA SGI | Same 1:1M units, other server | OGC API Features `https://sgi3.isprambiente.it/geoserver_api/ogc/features/v1/collections/GEO:geologicUnits/items` ; WFS 2.0 `https://sgi3.isprambiente.it/geoserver_api/ows?service=WFS&version=2.0.0&request=GetCapabilities` | GeoJSON, GeoPackage, KML, GML | numberMatched 10,249 | All Italy, 1:1,000,000 | WFS capabilities: Fees "NONE", AccessConstraints "NONE". Dataset CC BY 4.0 (row 6) | Collections list (3 collections), 2-feature GeoJSON request |
| 8 | CG500k_unita_geology500k | ISPRA SGI | 1:500,000 geological map polygons | ArcGIS REST `R/geo/SGI_ISPRA_geologia100K/MapServer/15` | JSON, GeoJSON, PBF | 10,400 polygons | All Italy, 1:500,000 | CC BY 4.0 on dati.gov.it record `carta-geologica-500k-dataset` (harvested from RNDT) | Count, group-by statistics |
| 9 | Carta geologica d'Italia 1:500.000 (PCN) | Geoportale Nazionale (MASE) | Same 1:500,000 polygons | WFS 1.1.0 `http://wms.pcn.minambiente.it/ogc?map=/ms_ogc/wfs/Carta_geologica.map` type `GE.CARTAGEOLOGICA`; WMS `http://wms.pcn.minambiente.it/ogc?map=/ms_ogc/WMS_v1.3/Vettoriali/Carta_geologica.map` | GML 2 / GML 3.1.1 only | numberOfFeatures 10,400 | All Italy, 1:500,000 | WMS capabilities: Fees "Nessuna condizione applicata", AccessConstraints "Nessuno". No licence name stated | GetCapabilities 200, DescribeFeatureType, hits, 2 features |
| 10 | CARG geology 1:25,000 database (for 1:50,000 sheets) | ISPRA SGI | Detailed units, contacts, faults, folds, dips, Quaternary deposits | ArcGIS REST `R/geo/SGI_ISPRA_Geologia25k/MapServer` | JSON, GeoJSON, PBF | Units 598,354; faults 371,667; contacts 1,445,067 (see section 3) | **Partial**: 210 sheet names have units; sheet index has 648 rows, 220 flagged `bd` | CC BY 4.0 on dati.gov.it record `carta-geologica-1-25k-dataset`; CARG-Gate site: "licenza CC-BY 4.0" | `?f=json`, counts, distinct `foglio`, sheet index pull |
| 11 | CARG per-sheet database zips | ISPRA SGI (CARG-Gate) | One zip per sheet | Direct file, e.g. `https://progetto-carg.isprambiente.it/cartografiaCARG/download/bd/619_S._MARGHERITA_DI_BELICE.zip` | zip (content not opened) | That file: 6,108,697 bytes | Per sheet | Site footer: "distribuiti con licenza CC-BY 4.0" (`https://progetto-carg.isprambiente.it/`) | HEAD 200 on the one URL listed in dati.gov.it. Other sheet URLs not checked |
| 12 | METIQ_quaternary | ISPRA SGI | Quaternary map of Italy: cover lithology, genesis, age, Quaternary faults, volcanic units | ArcGIS REST `R/servizi/METIQ_quaternary/MapServer` | JSON, GeoJSON, PBF | `Ltologia` 17,343 polygons; `Tettonica` 1,943 lines; `Vulcanico` 221; `Eta geologica` 8,236 | All Italy and seas, about 1:500,000 (service name; scale not stated in metadata) | No licence stated on the service | `?f=json`, counts, distinct values |
| 13 | ITHACA capable faults (2023 version) | ISPRA SGI | Active and capable fault traces | ArcGIS REST `https://sinacloud.isprambiente.it/arcgisadv/rest/services/Hosted/ITHACA_2023_gdb/FeatureServer/0` ; also `R/ITHACA_3857/MapServer/0` | JSON, GeoJSON, PBF | 3,929 lines | All Italy | "Dato concesso con licenza CC-BY-4.0" (RNDT record "ITHACA - ITaly HAzards from CApable faulting - Dataset") | `?f=json`, count, 2-record GeoJSON at offset 3,000 |
| 14 | ITHACA-MEET faults | ISPRA SGI | ITHACA in INSPIRE form, with reference fields | WFS 2.0 `https://sgi3.isprambiente.it/meetgeoservice/nz-core6/ows` type `nz-core6:faults` | GML, GeoJSON | numberMatched 4,092 | All Italy | "Dato concesso con licenza CC-BY-4.0" (RNDT record "ITHACA-MEET"); WFS Fees "NONE" | GetCapabilities, hits, 1 feature as JSON |
| 15 | DISS 3.3.1 seismogenic sources | INGV | Deep fault sources for M > 5.5 earthquakes | WFS `https://services.seismofaults.eu/DISS_current/ows` (workspace `DISS331`); download page `https://diss.ingv.it/download-diss-3-3-1` | GML, GeoJSON | `csstop331` 201; `csspln331` 201; `iss331` 132; `dss331` 44; `csscnt331` 2,193; `subdcnt331` 354; `subdzon331` 6 | Italy and nearby areas | "licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) license" (`https://diss.ingv.it/data`) | GetCapabilities, hits per layer, 1 feature as JSON |
| 16 | CII_500K_completa / tectonic_lineaments | ISPRA SGI | Fault lines used in the 1:500,000 hydrogeological map | ArcGIS REST `R/CII_500K/CII_500K_completa/MapServer/6` | JSON, GeoJSON, PBF | 6,510 lines | All Italy, 1:500,000 | No licence stated on the service | `?f=json`, count, distinct `FAULT` |
| 17 | IGME 5000 | BGR (Germany) | Geological map of Europe 1:5,000,000 | Direct file `https://download.bgr.de/bgr/geologie/IGME5000/shp/IGME5000.zip`; WMS `https://services.bgr.de/wms/geologie/igme5000/` | Shapefile zip; WMS | 47,487,638 bytes | Europe, 1:5,000,000 | WMS AccessConstraints: BGR general terms, `https://www.bgr.bund.de/AGB_en`; cite "IGME5000, (c) BGR Hannover, 2007". Not a CC licence | HEAD 200 on zip; WMS GetCapabilities 200. WFS at the same path returned 404 |
| 18 | Geo_Piemonte_250k (regional, bonus) | ARPA Piemonte, CNR IGG | Modern harmonised geology of Piemonte with tectonic domain and a metamorphic flag | ArcGIS REST `https://webgis.arpa.piemonte.it/ags/rest/services/geologia/Geo_Piemonte_250k/MapServer` | JSON, GeoJSON, PBF | `Substrato` 5,530; `Quaternario` 2,386; `Contatti tettonici e faglie` 1,921 | Piemonte only, 1:250,000 | "Licenza CCBY 2.5 Italia" (service item info) | `?f=json`, counts, item info, group-by statistics |
| 19 | Structural Model of Italy 1:500,000 (picture) | CNR, served by ISPRA | Scanned map | ImageServer `R/servizi/strutturale_italia_500k_web/ImageServer`; WMS at `https://sinacloud.isprambiente.it/arcgisgeo/services/servizi/strutturale_italia_500k_web/ImageServer/WMSServer` | RGB image only | 3 bands, 8 bit, pixel about 65 m | All Italy, 1:500,000 | No licence stated on the service | `?f=json`: capabilities "Image,Metadata,Mensuration", 3-band U8. No attribute table |

Other ISPRA layers seen on the same server that belong to other topics (not studied here): `R/servizi/siti_minerari_dismessi/MapServer/0` (2,342 abandoned mine points, field `Minerali`), `R/geo/SGI_ISPRA_Prospezioni_e_risorse25k/MapServer/1` (29,895 points, field `mineralizzazione`), and on `arcgisadv/Hosted`: `CorpiMinerari1973_point_tot`, `carta_mineraria_raster`.

### 3. Service details

#### 3.1 ISPRA ArcGIS server `sinacloud.isprambiente.it/arcgisgeo` (version 10.91)

Common behaviour, tested:
- `maxRecordCount` 2,000 on the `geo/` services (1,000 on the older `servizi/` copies).
- `supportsPagination` true. `resultOffset` + `resultRecordCount` worked on every plain layer tested, up to offset 250,000.
- `f=geojson` works. `outSR=4326` and `geometryPrecision` work.
- Statistics (`outStatistics`) work on plain layers but are capped at 2,000 groups. They fail (HTTP 400) on layers whose id field is `SHAPE.fid`. `returnDistinctValues=true` works there.
- No WFS: `.../MapServer/WFSServer` returned HTTP 400 for the 1M and 100K services. WMS exists (pictures).
- The server is slow at times. Several count requests returned HTTP 504 after 50 s and worked on retry.
- Folders `MOSAICO`, `geo_raster`, `raster`, `Hosted`, `basemap`, `TDF_BRANCH` answer "Token Required".

**`geo/SGI_ISPRA_Geologia1M/MapServer`** (spatial reference EPSG:4326)

| id | Layer | Geometry | Count | Fields |
|---|---|---|---|---|
| 1 | Faglie\Faults | line | 7,072 | `TIPO`, `TIPOLOGIA` (certo 6,689 / incerto 383), `VERGENZA`, `DESCRIZION`, `FAULT` |
| 2 | Unita' Geologiche\Geologic units | polygon | 10,249 | `Genetica`, `Ambiente`, `Ciclo_Orog`, `Descrizione`, `eta_inf`, `eta_sup`, `Litho1`, `Litho2`, `Cod_Lege` |
| 4 | Tettonica\Tectonics | line | 223 | `DESCRIZIONE`, `SIGLA`, `TIPO` |
| 5 | Unita' tettoniche\Tectonics units | polygon | 460 | `orogenesi`, `Sistema`, `dominio`, `Unita`, `codice` |

- `FAULT`: generic tectonics contact 3,005; thrust fault and inverse fault 2,914; normal fault 1,049; Strike-slip fault 84; caldera rim 20.
- `Genetica`: Rocce Sedimentarie 8,622; Metamorfiche 646; Vulcaniche 577; Plutoniche 314; null 90.
- `Ambiente` has 15 values. Four give **metamorphic grade**: Metamorfico - Basso grado 92; Medio grado 217; Alto grado 194; Vario grado 143. Also Vulcanico-intrusivo 314, Vulcanico-effusivo 577, and a class for basin deposits on oceanic crust with "Ofioliti associate" 660.
- `Litho1`: 27 values (English terms, e.g. gneiss 177, schist 190, eclogite 98, gabbro 228, granite 199).
- `Cod_Lege`: 105 legend codes. `Ciclo_Orog`: 18 values. `eta_inf`: 53 values.
- Tectonic units `dominio`: 13 values, including Tethys ocean units 42 and European continental crust units 31.

**`geo/SGI_ISPRA_geologia100K/MapServer`** (EPSG:3857)

| id | Layer | Geometry | Count | Fields |
|---|---|---|---|---|
| 0 | Regioni | polygon | 347 | `REGIONE` |
| 2 | CGI100K_stratimetria | point | 85,998 | `direzio`, `immersio`, `inclina` |
| 3 | CGI100K_Sorgenti | point | 12,235 | `Descrizione`, `Tipologia` |
| 4 | CGI100K_localita'_dinteresse | point | 4,834 | `Descr`, `Tipologia` |
| 5 | CGI100K_forma_carsiche | point | 944 | `Descrizione`, `Tipologia` |
| 6 | CGI100K_cave | point | 6,177 | `Descr`, `Tipologia` |
| 7 | CGI100K_emissioni_gassose | point | 213 | `Descrizione`, `Tipologia` |
| 8 | CGI100K_miniere | point | 886 | `Descr`, `Tipologia` |
| 9 | CGI100K_pozzi_acqua | point | 2,363 | `Descrizione`, `Tipologia`, `Prof` |
| 10 | CGI100K_pozzi_idrocarburi | point | 1,380 | `descrizione`, `Tipologia`, `Prof` |
| 11 | CGI100K_sondaggi | point | 233 | `Descrizione`, `Tipologia`, `Prof` |
| 12 | CGI100K_Traccia_sezioni | line | 631 | `sigla`, `url` |
| 13 | CGI100K_Tettonica | line | 66,327 | `Descrizione`, `Stato` (Certa / Incerta), `Sepolto`, `Tipologia` |
| 14 | CGI100K_unita'_geologiche | polygon | 294,266 | `chiave_ulf`, `nome_ulf`, `eta_geol`, `ETAINF`, `ETASUP`, `LEGENDA` |
| 15 | CG500k_unita_geology500k | polygon | 10,400 | `FORMAZIONE`, `FORMATION_1`, `LITHOUNIT`, `ETAINF`, `ETASUP`, `COMPOSIZIONE`, `TIPO_MAT`, `LITHO1`, `LITHO2`, `cod_lege`, `URN_LITHO` |

- Layer 13 `Tipologia` has 11 values: Faglia, Faglia diretta, Faglia inversa, Faglia a cinematica mista, Faglia presunta, Faglia diretta presunta, Sovrascorrimento, Sovrascorrimento presunto, Linea di contatto tettonico, Linea di dislocazione, Linea di frattura e/o fessurazione. `Descrizione` has 177 free-text values. **No fold axes.**
- Layer 14: `nome_ulf` and `LEGENDA` have more than 2,000 different values each (the statistics cap was hit). `ETAINF` has 193 values. Unit names come from each paper sheet. They are not matched across sheet edges.
- Layer 15 (1:500,000): `LITHOUNIT` 5 values (Sedimentary 6,878; Unconsolidated 1,517; Metamorphic 1,261; Igneous 565; Lake and Ice 179). `COMPOSIZIONE` 32 values, including "Ofioliti e pietre verdi" 348 and pre-Alpine metamorphics of low (111), medium (443) and high (76) grade. `cod_lege` 128 codes.
- Size probe: 200 unit polygons as GeoJSON with 5 decimals = 414,002 bytes. So the full unit layer would be roughly 600 MB as GeoJSON (estimate). The zip download is smaller.
- An older copy with the same layers is at `R/servizi/geologica100k/MapServer` (maxRecordCount 1,000; portal item carries the CC-BY-4.0 text).

**`geo/SGI_ISPRA_Litologica100k/MapServer`** (EPSG:3857). Layer 1 `Litologica`, polygon, 287,776. Fields: `cod_lito`, `nome_ulf`, `eta_geol`, `litologia`, `classi_litologiche`. Layer 0 `Quadro d'unione 100K`, 278 sheet outlines.
- `litologia` and `classi_litologiche` have 50 values each. Useful ones for gold: gneiss; filladi e micascisti; metamorfiti di basso grado; granuliti (and eclogiti); marmi; quarziti; prasiniti; ofioliti; serpentiniti; rocce granitoidi; plutoniti intermedie; cornubianiti; lave acide / neutre / basiche; and "Mineralizzazioni di particolare interesse".
- A copy in EPSG:4326 is at `R/geo/SGI_ISPRA_Litologica100k_1/MapServer/0`.

**`Geologia_Terra_Mare/MapServer`** (EPSG:32632). Layer 0 `ONSHORE`, polygon, 285,465. Layer 1 `OFFSHORE`, 264.
- This is the INSPIRE-harmonised 1:100,000 map joined to a simple legend table. Field names carry a table prefix, e.g. `Litologia.LithologyValue`.
- Fields: `Litologia.CHIAVE_ULF`, `Nome_foglio`, `Nome_ulf`, `OldAge`, `YoungAge`, `LithologyValue`, `LithologyValue2`, `LithologyValue3`, `EventENV`, `EventProc`, `legenda`, `ROCKTYPE1`, `Foliation`, `ConsolidationDegree`, `CompositionPartRole`, each with a URI field; plus `Legenda_atlante.Legenda`.
- `LithologyValue`: 105 INSPIRE terms (gneiss, orthogneiss, paragneiss, micaSchist, schist, phyllite, amphibolite, eclogite, granulite, glaucophaneLawsoniteEpidoteMetamorphicRock, serpentinite, peridotite, gabbro, granite, granodiorite, tonalite, myloniticRock, faultRelatedMaterial, mineralizedZone, and others).
- `OldAge`: 99 ICS terms. `EventProc`: 21 values (metamorphicProcess, intrusion, eruption, faulting, alteration, ...). `EventENV`: 26 values. `Foliation`: 29 values (schistosity, gneissic_layering, mylonite_foliation, slaty_cleavage, ...).
- `Legenda_atlante.Legenda`: 8 classes: Rocce metamorfiche di basso grado; Rocce metamorfiche di alto grado; Rocce ignee intrusive; Rocce ignee effusive; Rocce carbonatico-dolomitiche; Rocce arenaceo-marnose; Rocce evaporitiche e residuali; Depositi fluvio-glaciali.
- **Paging problem**: `resultOffset` at 200,000 and 280,000 gave HTTP 504 after 50 s. A range filter on `Litologia.OBJECTID` (50 records) returned in 1.4 s. For bulk use, take the zip files instead.

**`geo/SGI_ISPRA_Geologia25k/MapServer`** (CARG, EPSG:3857)

| id | Layer | Geometry | Count | Fields |
|---|---|---|---|---|
| 1 | Quadro unione Fogli | polygon | 648 | `foglio`, `nome`, `stato`, `url`, `raster` |
| 2 | Giaciture | point | 220,421 | `foglio`, `tipo`, `immersione`, `direzione`, `inclinazione` |
| 3 | Campioni geologici | point | 38,755 | `sigl_cam`, `analisi`, `url` |
| 4 | Livelli guida, fossiliferi e dicchi | line | 4,962 | `tipo`, `tipologia` |
| 5 | Elementi strutturali e plicativi | line | 12,217 | `tipo`, `tipologia`, `direzio`, `fase` |
| 6 | Elementi tettonici | line | 371,667 | `foglio`, `tipo`, `tipologia`, `direzio`, `affiora` |
| 7 | Limiti geologici | line | 1,445,067 | `foglio`, `tipo`, `tipologia`, `affiora` |
| 8 | Depositi quaternari | polygon | 277,331 | `foglio`, `tipo`, `stato` |
| 9 | Unità geologiche | polygon | 598,354 | `foglio`, `sigla_unita_geologica`, `nome`, `siglatipo`, `eta_inferiore`, `inizio_eta_inferiore`, `eta_superiore`, `fine_eta_superiore`, `sommerso`, `url` |

- Sheet index `stato`: `bd` 220; `finanziati` 64; empty 361; `<Null>` 3. Layer 9 has **210 distinct `foglio` names**.
- Layer 5 `tipo`: axial traces of anticline, syncline, antiform, synform (certain and uncertain). This is the only verified vector source of **fold axes**.
- Layer 6 `tipo`: 31 values, including main and minor thrusts, normal, reverse, strike-slip, transpressive and transtensive faults, "contatto tettonico sinmetamorfico", master joints.
- Layer 8 `tipo`: 27 Quaternary deposit types (till, debris flow, landslide, alluvial and glacio-fluvial, colluvial, and others).
- Sheets with data in the gold-bearing Western Alps include Monte Cervino, Chatillon, Aosta, Courmayeur, Susa, Bardonecchia. The Monte Rosa sheet was not in the list.
- Two older copies exist: `R/geo/Geologia25k/MapServer` and `R/GeosciencesIR_Geologia_25k/MapServer` (fewer features; several counts timed out).

**`servizi/METIQ_quaternary/MapServer`** (EPSG:3857). `Ltologia` (id 94) and `Genesi` (id 96): 17,343 polygons, fields `eta_inf`, `eta_sup`, `genesi` (23 values: Alluvial, Glacial, Slope, Landslides, Volcanic, ...), `litologia` (20 values). `Tettonica` (id 93): 1,943 lines, `type2` 10 values (normal, reverse, strike-slip, with or without surface rupture), `faultname`, `age`. `Vulcanico` (id 108): 221 polygons with `volc_compl`, `genesis`, `chemistry`, `date_ini`, `date_end`. `Eta geologica` (id 109): 8,236 polygons.

**ITHACA.** `arcgisadv/.../Hosted/ITHACA_2023_gdb/FeatureServer/0` `Faults`: 3,929 lines; capabilities "Query" only; maxRecordCount 2,000; paging true. Fields include `faultname`, `kinematics`, `rank`, `tectonicenvironment`, `averagestrike`, `dip`, `faultlength`, `lastactivity`, `sliprate`, `studyquality`. `kinematics` is mostly numeric codes (16 values); the WFS in row 14 carries `Kinematics_label`. Older copies: `R/servizi/ithaca_new/MapServer` (2,676 lines), `.../Hosted/ithaca_gdb/FeatureServer/1` (2,659 lines; this one advertises editing, so read only and do not write).

#### 3.2 Other services

- **sgi3 GeoServer** (`https://sgi3.isprambiente.it/geoserver_api`): 3 collections: `GEO:geologicUnits` (1:1M, 10,249), `GEO:Rete-GNSS`, `GEO:R3D-faults-main-deriverd-attributes` (central Italy only). Paging by `limit` and `startIndex`. Output GeoJSON and GeoPackage offered. Storage CRS EPSG:23032.
- **PCN WFS**: one feature type `GE.CARTAGEOLOGICA`, default SRS EPSG:4326, GML only, WFS 1.0.0 and 1.1.0. Fields: `formazione`, `formation_`, `lithounit`, `etainf`, `etasup`, `composizio`, `tipo_mat`, `litho1`, `litho2`, `cod_lege`, `urn_litho`. No fault layer.
- **DISS WFS**: 8 feature types, default CRS EPSG:4326, `outputFormat=application/json` works. `csstop331` fields: `idsource`, `sourcename`, `mindepth`, `maxdepth`, `strikemin/max`, `dipmin/max`, `rakemin/max`, `srmin/max`, `maxmag`.
- **GeoPiemonte**: maxRecordCount 2,000, paging true, GeoJSON. `Substrato` fields: `SIGLA`, `LITHO_UNIT`, `DOMAIN` (122 values), `DESCRIPT`, `AGE`, `LITHOLOGY`, `PALEOGEO`, `GEOL_UNIT1..4`, `METAMORF` (Meta_Unit 3,098; Non-Meta_Unit 2,261), `LITHO_CODE`.

### 4. Not verified or blocked

1. **`sgi2.isprambiente.it`** (old ISPRA server). HTTPS fails with a certificate name mismatch. HTTP returns 404 for `/arcgis` and `/geoserver`. Certificate checking was left on. Affected endpoints, all still listed on the ISPRA portal or in the national catalogue: 1:1M WFS (`geoserver/ge-core7`), lithological WFS (`ge-core8`), ITHACA WFS (`ge-core1`), `servizi/cartageologica500k` (with the "Contatti geologici" line layer), `servizi/strutturale1M`, `servizi/CARG_Litologica`, raster ImageServers for the 1:500k, 1:100k and 1:50k sheets, and the viewer `viewersgi2`.
2. **`www.isprambiente.gov.it`**. Headless browser got "Error 403 Web Page Blocked". curl got no connection. So the ISPRA pages for ITHACA, CARG and the legal notes were not read. Licences for ISPRA data were taken from the RNDT catalogue, dati.gov.it, the ATOM feed and the ArcGIS portal instead.
3. **`sdi.isprambiente.it/geoserver`**. HTTP 503 twice. A "Radon - Schema litologico nazionale" layer is listed there in dati.gov.it. Not seen.
4. **EGDI / OneGeology-Europe 1:1M**. `https://data.geus.dk/egdi/wfs` redirects to `maps.europe-geology.eu`, which returned 404 without a layer and 500 ("No layers match your request") for `igme5000`. The pan-European 1:1M layer name was not found. Not verified. Low value anyway: ISPRA's own 1:1M map is open.
5. **Structural Model of Italy 1:500,000 as vector**. Not found. Only the RGB image (row 19). Zenodo search for the title returned no dataset.
6. **National metamorphic map (grade or facies) as vector**. Not found. RNDT search for "metamorf" returned 0 records. Zenodo searches returned nothing usable.
7. **CARG-Gate web pages** (`progetto-carg.isprambiente.it`). The site shows a legal-notes and cookie box that must be accepted to continue. It was not accepted. Record as **manual: needs acceptance of site terms in a browser**. Only one direct zip URL (from dati.gov.it) was checked with HEAD. The list of sheets that have a zip was not pulled from the site.
8. **Contents of the zip files** (rows 1, 2, 11, 17). Not opened. Field names inside are not verified. Row 3 shows the likely schema for row 1.
9. **ISPRA portal "Riusa i dati" page**. It says the page is being updated and checked, and the site shows a notice that services are under extraordinary maintenance. Its tables point at dead `sgi2` URLs.
10. **`catalogosgi.isprambiente.it`** (ISPRA metadata catalogue). Home page returned 200. Not searched; RNDT was used.
11. **Licence wording conflict.** The RNDT records for the 1:1M map and the 1:100K lithological map say CC-BY-4.0 and also say the database is ISPRA property with access by formal request. The services are public and answer without a token. Treat as CC BY 4.0 with attribution, and keep this note.
12. **No licence stated** on the services for METIQ_quaternary, CII_500K and the structural image. They are public ISPRA services, but no licence text was found for them.
13. **PCN licence**. Only "no conditions" text in the WMS capabilities. No named licence found.

### 5. What this means for an Italy gold model

#### Which map to use for 500 m cells

Use the **ISPRA 1:100,000 harmonised geology** (rows 1 to 3).

- It is the most detailed map with full national cover. The catalogue lineage says so, and all 10 test points (Alps, Sardinia, Tuscany, Calabria, Sicily, Friuli, Puglia, Rome) returned a unit.
- Detail: about 294,000 polygons over about 300,000 km² of land. That is about 1 km² per polygon on average, or about 4 cells of 500 m. This suits a 500 m grid.
- Compared with the 1:1,000,000 map: 10,249 polygons, about 29 km² each on average (about 120 cells). The 1:100,000 map has about 29 times more polygons. The 1:500,000 map (10,400 polygons) is no finer than the 1:1M.
- Compared with CARG: about 598,000 polygons on 210 sheets only. Finer, but partial.

Limits to plan for:
- The sheets were surveyed over more than 100 years and digitised from paper. Unit names differ from sheet to sheet and do not match at sheet edges. **Do not use unit names as features.** Use the harmonised classes: `LithologyValue` (105), `OldAge` / `YoungAge`, `EventProc`, `Foliation`, and the simple `Legenda_atlante.Legenda`.
- Expect visible sheet-edge steps in the features. Spatial block validation should use blocks larger than one sheet.
- Faults on old sheets are uneven. Some sheets show many, some few.

#### Replacement table

| Australian (Yilgarn) layer | Italy replacement | Notes |
|---|---|---|
| Geological map: rock units, lithology, age | Row 1 (zip) or row 3/4/5 (REST), 1:100,000 | Full cover. Use harmonised classes |
| Faults | `CGI100K_Tettonica` (66,327 lines, typed) + 1:1M `Faglie\Faults` (7,072, major structures) | Distance to fault, fault density, fault type. Add ITHACA and DISS only as "young fault" context |
| Contacts | Derive from 1:100,000 polygon boundaries (contrast in `LithologyValue` or age) | No national contact line layer. CARG `Limiti geologici` only on 210 sheets |
| Regional tectonic setting (greenstone belt / domain) | 1:1M `Unita' tettoniche` (`dominio`, `orogenesi`, `Sistema`) and unit `Ciclo_Orog` | Separates Alpine, Hercynian, Tethys ocean units, forelands |
| Metamorphic grade | 1:1M `Ambiente` (Basso / Medio / Alto / Vario grado); 1:500k `COMPOSIZIONE`; 1:100k `Legenda_atlante.Legenda` (low / high grade) and `Foliation` | Coarse. No facies map. In Piemonte add GeoPiemonte `METAMORF` and `DOMAIN` |
| Intrusions and volcanic rocks | 1:100k lithology classes (granite, tonalite, gabbro, porphyry, rhyolite ...); 1:1M `Genetica`; METIQ `Vulcanico` (221 dated volcanic units) | Enough for distance-to-intrusion features |
| Ophiolites and greenstones | 1:100k `ofioliti`, `serpentiniti`, `prasiniti` classes; 1:500k "Ofioliti e pietre verdi" (348 polygons); 1:1M Tethys ocean domain (42 units) | Important for Alpine gold |
| Regolith / cover | 1:100k Quaternary classes; METIQ_quaternary (`genesi`, `litologia`); CARG `Depositi quaternari` where present | Use as a cover mask: alluvium, till, scree hide bedrock |
| Structural measurements | `CGI100K_stratimetria` (85,998 dips); CARG `Giaciture` (220,421) | Optional |
| Fold axes | CARG layer 5 only (12,217 lines, partial) | **National gap** |

#### What is missing

- **No national vector fold layer and no vector Structural Model.** Shear zones are not mapped as a class at national scale (only "contatto tettonico", plus `myloniticRock` and `faultRelatedMaterial` polygons at 1:100k).
- **No national metamorphic facies or grade map** beyond the coarse classes above. For Alpine orogenic gold this is a real gap. Regional maps (GeoPiemonte and others) can fill parts.
- **CARG covers about one third.** If CARG features are used, the model can learn "where detailed mapping exists" instead of geology. Either leave CARG out of the national model or use it only in a pilot area with full CARG cover.
- **Sheet-to-sheet inconsistency** in the 1:100,000 map (names, level of detail, fault density).
- The dead `sgi2` endpoints mean the WFS forms of the 1:1M, lithological and ITHACA data are not reachable. The ArcGIS REST and sgi3 routes replace them.

#### Suggested download plan (for the build step, not done here)

1. Rows 1 or 2: three INSPIRE zips (about 280 MB). Base rock layer.
2. Row 4, layers 13 and 2: faults and dips by paged REST query.
3. Row 6, layers 1, 2, 4, 5: the whole 1:1M service (small).
4. Row 8 or 9: 1:500k polygons (small), for the `COMPOSIZIONE` classes.
5. Row 12: METIQ Quaternary layers (small).
6. Rows 13 and 15: ITHACA and DISS (small).
7. Optional: row 10 CARG for a pilot area; row 18 GeoPiemonte for the Western Alps.

Attribution needed for all ISPRA data: "Servizio Geologico d'Italia - ISPRA", CC BY 4.0.

---

## Italy gold model: open geochemistry data

Probed on 2026-12-30. Research and verification only. No bulk data was downloaded.
Probe output is in `D:/earthmine_data/scratch/italy_probe/geochemistry/`.

### Summary

- There is **no open national geochemical point dataset for Italy**. ISPRA (the national geological survey) publishes no geochemistry service and has no geochemistry record in its catalogue.
- The only open data that covers all of Italy **and reports gold** is **GEMAS** (European farm and grazing soils). It has 118 + 118 samples in Italy. That is one sample per about 2,550 km2, or about 50 km between samples. It is far too coarse for 500 m cells.
- **FOREGS** (Geochemical Atlas of Europe) has 52 stream sediment samples in Italy and **does not report gold**. About 76 km between samples.
- **LUCAS** topsoil heavy metals (JRC) could not be checked. The whole JRC/ESDAC site was offline today. Its catalogue record lists 21,684 records for the EU and a CC BY 4.0 licence. It is a heavy-metal survey. Whether it has gold is not stated in the record.
- One dense regional dataset was found and verified: **GEOBASI (Tuscany)**. It has **20,191 stream sediment samples** from 1985 in southern Tuscany (about 100 km by 105 km). That is about 0.7 km between samples. It has Cu, Pb, Zn, Ba for almost every sample and As, Sb, W, Ag, Hg only where values are high. **It has no gold.** No licence is stated on the service.
- No open stream sediment or soil point data was found for the main Alpine gold districts (Piemonte, Valle d'Aosta, Lombardia), for Sardinia, or for Calabria.
- Rock geochemistry compilations (GEOROC, EarthChem) were **all unreachable today** (maintenance, holiday shutdown, security shutdown).
- **Verdict: geochemistry cannot be a real model input for an all-Italy model.** It is regional context only. It can be a real input, or better a separate evidence layer, for a southern Tuscany sub-area.

### Verified datasets

| # | Name | Provider | What it is | Access and exact URL | Format | Size or count | Coverage and scale | Licence (where stated) | How verified |
|---|------|----------|-----------|----------------------|--------|---------------|--------------------|------------------------|--------------|
| 1 | GEMAS: Geochemical Mapping of Agricultural and Grazing Land Soil of Europe | EuroGeoSurveys project, hosted by Geological Survey Ireland (GSI) | Topsoil samples. Farm land (Ap, 0-20 cm) and grazing land (Gr, 0-10 cm). Aqua regia (52 elements, includes Au), XRF, MMI extraction | ArcGIS REST: `https://gsi.geodata.gov.ie/server/rest/services/Geochemistry/IE_GSI_GEMAS_Geochemistry_Agricultural_Grazing_Land_Soil_EU_WGS84/MapServer` | JSON, geoJSON, PBF | Europe: 2,113 Ap and 2,024 Gr points. **Italy (`COUNTRY='ITA'`): 118 Ap and 118 Gr** | All Europe. Metadata says one sample per 2,500 km2. Sampled 2008-2009 | Metadata licence field reads Creative Commons BY 4.0. Stated in the EGDI record `https://egdi.geology.cz/csw/?service=CSW&version=2.0.2&request=GetRecordById&id=399663a7-0941-45a3-8952-28bbae54a5b6&elementSetName=full&outputSchema=http://www.isotc211.org/2005/gmd` | `?f=json` returned 200 with 270 layers. `returnCountOnly` on layers 4 and 58. Fetched 118 + 118 Italian rows with 16 fields (33 KB each) and computed statistics |
| 2 | GEMAS mirror on EGDI | EuroGeoSurveys / GEUS | Same Ap data as one layer | WMS: `https://maps.europe-geology.eu/wms/?service=WMS&request=GetCapabilities&version=1.3.0` layer `gemas_ap_aquaregiaxrf`. WFS: `https://maps.europe-geology.eu/wfs/?service=WFS&version=2.0.0&request=GetCapabilities` type `ms:gemas_ap_aquaregiaxrf` | WMS, WFS (GML) | Count not reported (`numberMatched="unknown"`) | Europe | Same record as row 1 | WMS capabilities 200 (1.0 MB, 818 named layers). WFS capabilities 200. `count=1` returned one feature and a `next` link |
| 3 | FOREGS Geochemical Atlas of Europe | FOREGS / EuroGeoSurveys, published by GTK Finland | Stream sediment, floodplain sediment, topsoil, subsoil, humus, stream water. About 60 elements. **No gold** | Web pages: `http://weppi.gtk.fi/publ/foregsatlas/`. Statistics: `http://weppi.gtk.fi/publ/foregsatlas/article.php?id=15`. Data page sits behind a legal notice (see "not verified") | HTML and PDF. Data file format not seen | Europe: about 850 stream sediment, 840 topsoil, 750 floodplain. **Italy: 52 stream sediment, 50 floodplain sediment, 52 topsoil, 47 subsoil, 15 humus, 48 stream water** | 26 countries. One site per 160 km x 160 km cell quadrant (five points per cell). Italy sampled 1998 and 2001 | No open licence named. Copyright 2005 EuroGeoSurveys / GTK. The notice asks users to cite the atlas "when using or reproducing any of the data" (`http://weppi.gtk.fi/publ/foregsatlas/disclaimer.php`) | Opened home, disclaimer, statistics, sampling and database pages (all 200). Read the per-country sample table and the full statistics table. The element list has no Au entry |
| 4 | GEOBASI: regional geochemical database of Tuscany | Regione Toscana / Consorzio LaMMA (source field says UNISI, University of Siena) | Stream sediment sample sites with per-element analyses. Also soil sites and water sites | GeoServer WFS/WMS: `https://geoportale.lamma.toscana.it/geoserver/geobasi_test/ows`. Viewer: `https://geoportale.lamma.toscana.it/geobasi/` | WFS (GML, GeoJSON), WMS | `geobasi_sedimenti_stream`: **20,191**. `geobasi_sedimenti_soil`: 7,602. `geobasi_sedimenti` (both): 27,793. `geobasi_acque`: 3,721 | Stream sediments cover southern Tuscany only. Extent in EPSG:3003: x 1,626,135 to 1,724,309, y 4,698,461 to 4,804,465 (98 km x 106 km). All dated 1985 | **No licence stated.** WFS and WMS capabilities say Fees NONE, AccessConstraints NONE. No RNDT record found for "geobasi" | WFS GetCapabilities 200 (16 feature types). `resultType=hits` counts. DescribeFeatureType. Per-element counts and min/max through the `geobasi_boxplot_view` SQL view. A 400-row sample of As values |
| 5 | LUCAS Heavy Metals (topsoil) | European Commission JRC (ESDAC) | Heavy metals in LUCAS topsoil samples, 2009/2012 and a 2018 subset | Landing page `https://esdac.jrc.ec.europa.eu/content/lucas-heavy-metals` (**offline today**). Catalogue record: `https://data.europa.eu/api/hub/search/datasets/k2812h903-8734-3423-894c-465e1a5dd7y` | ZIP (per catalogue) | Record says 21,684 records for 2009/2012 and 995 for 2018, for the whole EU. Italy count not available | EU. Density not verified | Catalogue distribution licence is CC-BY-4.0 (same record URL) | Catalogue API returned 200 (28 KB). ESDAC itself returned 302 to a "temporarily unavailable until 3 January" page |
| 6 | Banca dati Ex-Rimin (Tuscany) | Regione Toscana / LaMMA / UNISI-CGT | Scanned archive of the old state mining company RIMIN: reports, drilling and prospecting documents, chemical and mineral analyses | Viewer only: `https://www502.regione.toscana.it/geoscopio/geologia.html`. Record: RNDT id `r_toscan:8e1baeca-b0ce-4865-a2f5-91fe62e8bb47` | PDF and images (BMP, JPG) | Not stated | Tuscany, bbox 9.59-12.46 E, 42.24-44.45 N | Record says the resource is free to use under licence CC BY (version not given). Stated in the RNDT record: `https://geodati.gov.it/RNDT/csw?service=CSW&version=2.0.2&request=GetRecordById&id=r_toscan:8e1baeca-b0ce-4865-a2f5-91fe62e8bb47&elementSetName=full&outputSchema=http://www.isotc211.org/2005/gmd` | CSW GetRecordById 200 (102 KB). Viewer page 200. Documents not opened |
| 7 | Concentrazione di cromo, nichel, cobalto e vanadio nei suoli | ARPA Piemonte | Polygons of areas with similar natural soil levels of Cr, Ni, Co, V. Not point data. Not gold pathfinders | ArcGIS REST: `https://webgis.arpa.piemonte.it/server/rest/services/suolo/aree_omo_cr_ni_co_v/MapServer`. Zip: `https://webgis.arpa.piemonte.it/w-metadoc/Download/concentraz_cr_ni_co_v_suoli.zip` | JSON; zip | Layer 0: 25 polygons. Zip: 707,628 bytes (HEAD) | Piemonte, built at 1:50,000 | Creative Commons Attribuzione 4.0 Internazionale, per RNDT record `arlpa_to:07.06.08_11-D_2022-11-09-15:20` | Service `?f=json` 200. `returnCountOnly` = 25. HEAD on zip 200 |
| 8 | Carta del Fondo naturale / naturale-antropico, pianura emiliano-romagnola (As, Cd, Cr, Cu, Ni, Pb, Sn, V, Zn) and Carta dei valori di fondo di metalli e metalloidi nei suoli del Veneto | Regione Emilia-Romagna; ARPA Veneto | Background-value maps for soils of the Po plain and Veneto. Map units, not sample points | Catalogue records only: `https://www.dati.gov.it/opendata/api/3/action/package_search?q=geochimica` and `...?q=metalli%20suoli` | Not checked | Not checked | Po plain 1:250,000; Veneto | Listed as CC BY 4.0 in the dati.gov.it records | Catalogue API 200. Services not opened. Not relevant to gold areas |

### Service details

#### GEMAS on GSI ArcGIS REST (row 1)

- `maxRecordCount`: 2200. Capabilities: Map, Query, Data. Paging: `supportsPagination` true, and `resultOffset=2100&resultRecordCount=5` returned rows.
- 270 layers. Every element layer carries the same full attribute table, so one layer per medium is enough.
  - Layer **4** `Au_Gold_Ap_AquaRegia` (farm soil). Layer **58** `Au_Gold_Gr_AquaRegia` (grazing soil).
  - Other groups: 109-162 MMI (Ap only, includes layer 112 `Au_Gold_Ap_MMI`), 164-201 XRF Ap, 203-239 XRF Gr, 242-269 carbon, CEC, pH, clay, Pb isotopes, magnetic susceptibility.
- Fields (layer 4): `ID`, `COUNTRY`, `XCOO`, `YCOO` (WGS84 degrees, 4 decimals), `XLAEA`, `YLAEA`, `ALT`, soil fields, then aqua regia `AG`, `AL`, `AS_`, `AU`, `B`, `BA`, `BE`, `BI`, `CA`, `CD`, `CE`, `CO`, `CR`, `CS`, `CU`, `FE`, `GA`, `GE`, `HF`, `HG`, `IN_`, `K`, `LA`, `LI`, `MG`, `MN`, `MO`, `NA`, `NB`, `NI`, `P`, `PB`, `PD`, `PT`, `RB`, `RE`, `S`, `SB`, `SC`, `SE`, `SN`, `SR`, `TA`, `TE`, `TH`, `TI`, `TL`, `U`, `V`, `W`, `Y`, `ZN`, `ZR`, then `*_XRF` fields.
- Italy filter: `where=COUNTRY='ITA'`.
- Italian values (mg/kg), 118 samples per medium. "At floor" means the share of samples sitting at the lowest value, which looks like a below-detection fill value. The detection limits themselves are not stated in the service.

| Element | Ap min | Ap at floor | Ap median | Ap max | Gr median | Gr max |
|---|---|---|---|---|---|---|
| Au | 0.0001 | 6 of 118 (5%) | 0.0022 | 0.0120 | 0.0021 | 0.0140 |
| As | 0.79 | none | 7.6 | 62 | 8.1 | 54 |
| Sb | 0.075 | none | 0.32 | 4.2 | 0.38 | 5.9 |
| W | 0.005 | 6 of 118 (5%) | 0.095 | 1.6 | 0.099 | 1.2 |
| Bi | 0.043 | none | 0.28 | 1.7 | 0.31 | 1.6 |
| Te | 0.01 | 32 of 118 (27%) | 0.039 | 0.23 | 0.054 | 0.24 |
| Ag | 0.009 | none | 0.050 | 1.4 | 0.053 | 0.90 |
| Cu | 2.1 | none | 32 | 212 | 32 | 197 |
| Pb | 8.7 | none | 22 | 161 | 24 | 142 |
| Zn | 9.0 | none | 62 | 1,396 | 69 | 186 |
| Mo | 0.17 | none | 0.59 | 3.2 | 0.66 | 6.5 |
| Hg | 0.0015 | 2 of 118 (2%) | 0.033 | 0.59 | 0.036 | 2.3 |

- So gold is above the floor in about 95% of Italian samples. Median is about 2 ppb. This is good quality but very sparse.
- Italian points span 7.18-18.03 E and 37.06-46.88 N.

#### GEOBASI on LaMMA GeoServer (row 4)

- Workspace `geobasi_test`. Native CRS EPSG:3003 (Monte Mario / Italy zone 1). Coordinates are in metres with decimals.
- Site layers: `geobasi_sedimenti_stream`, `geobasi_sedimenti_soil`, `geobasi_sedimenti`, `geobasi_acque` and five water sub-layers. Fields: `uuidcampione`, `fonte`, `codsito`, `data_aaaa`, `data_mm`, `data_gg`, `monitoraggio`, `tygeomat`, `dmgeomattipo_descr`, `toponimo`, `codcomune`, `geom`.
- All 20,191 stream sediment sites have `fonte='UNISI'`, `tygeomat='0201'` and year 1985.
- Element values are not on the site layers. They come from the SQL view `geobasi_test:geobasi_boxplot_view`, which returns nothing unless you pass `viewparams`. Working form:
  `viewparams=monitoraggio: IS NOT NULL;tygeomat:0201;sigla:<element>;type:4`
  Fields returned: `idanalisi`, `source`, `site_id`, `year`, `matrix_cod`, `matrix`, `element`, `value`, `method`, `x_coord`, `y_coord`, `uuidcampione`, `geom`.
- Counts use `resultType=hits`. GeoJSON output works (`outputFormat=application/json`). `sortBy` works. No record cap was shown in the capabilities. Paging with `startIndex` was not tested.
- Stream sediment analyses by element (mg/kg, lowest and highest stored value):

| Element | Analyses | Share of 20,191 | Lowest stored | Highest stored | Method |
|---|---|---|---|---|---|
| Au | 0 | 0% | - | - | - |
| Ag | 1,436 | 7% | 0.7 | 54.7 | ICP-AES |
| As | 2,276 | 11% | 43 | 12,580 | ICP-AES |
| Sb | 3,690 | 18% | 8 | 2,164 | ICP-AES |
| W | 2,526 | 13% | 6.6 | 241 | ICP-AES |
| Hg | 5,194 | 26% | 0.5 | 6,450 | AAS |
| Cu | 20,187 | 100% | 1.9 | 6,804 | ICP-AES |
| Pb | 16,724 | 83% | 10 | 22,660 | ICP-AES |
| Zn | 20,140 | 100% | 2.5 | 41,660 | ICP-AES |
| Ba | 20,191 | 100% | not checked | not checked | not checked |
| Bi, Te, Mo | 0 | 0% | - | - | - |

- As, Sb, W, Ag and Hg are stored only where the value is high. The rest of the samples have no value. Treat a missing value as "below about 43 mg/kg As" and so on, not as "not analysed". This is my reading of the counts and floors. The service does not say it.
- Soil sites (7,602, `tygeomat='0202'`, source `RT`): the same view returned 0 rows for As, Cu and Au with every `type` value 1 to 6. Soil element values were not retrieved.

#### EGDI (EuroGeoSurveys) services

- Catalogue CSW `https://egdi.geology.cz/csw/` search for "geochem": 126 records. Most are Spain (element maps), UK, Greece, Czechia. **The only one covering Italy is GEMAS.** There is no FOREGS layer and no Italian national geochemistry layer.
- WMS group `geochemistry` contains one layer: `gemas_ap_aquaregiaxrf`.

#### ISPRA (negative result)

- ArcGIS root `https://sinacloud.isprambiente.it/arcgisgeo/rest/services?f=json` returned 200. Folders `geo` (19 services), `servizi` (25), `onegeology`, `geo_pitesai`, `geo_app`, `Hosted` were listed. None is a geochemistry service.
- Layer 1 `Risorse e prospezioni` of `geo/SGI_ISPRA_Prospezioni_e_risorse25k` has quarries, mines, springs, wells and drill holes. It has no geochemical sample type.
- ISPRA catalogue `https://catalogosgi.isprambiente.it/geoportal2/rest/find/document?searchText=...` returned 0 records for geochimica, geochimico, geochimiche, geochemical, stream.

#### National and regional catalogues (negative results)

- RNDT national catalogue CSW (`https://geodati.gov.it/RNDT/csw`, POST with an `AnyText` filter). It harvests regional catalogues.
  - geochimica 27, geochimico 5, geochimiche 8, geochimici 1 records. All are Emilia-Romagna plain background maps, groundwater background values, ARPA Piemonte (row 7), or marine sites.
  - 0 records for geochemistry, antimonio, litogeochimica, aurifero, geobasi, Geochemie, Bachsedimente.
  - No stream sediment or soil point survey for Piemonte, Valle d'Aosta, Lombardia, Liguria, Sardegna, Calabria or Campania.
- Sardinia catalogue CSW (`https://webgis2.regione.sardegna.it/geonetwork/srv/ita/csw`): 0 records for geochimica, geochimico, geochimiche, metalli, sedimenti, campioni. The endpoint works (geologica 4, suoli 5).
- dati.gov.it: "stream sediment" 0, "sedimenti fluviali" 0, "geochimica" 8 (all Emilia-Romagna).

### Not verified or blocked

1. **FOREGS data files.** The download page `http://weppi.gtk.fi/publ/foregsatlas/ForegsData.php` is reached through a legal notice that says using the site means you agree to its terms. I did not click through. Manual step: a person reads the notice and opens the page. File names, format and coordinates were not seen.
2. **LUCAS topsoil and LUCAS Heavy Metals (ESDAC).** `https://esdac.jrc.ec.europa.eu/...` redirected (302) to a JRC page saying the service is unavailable until 3 January. Not checked: whether a request form is needed, the element list, detection limits, the Italian sample count, coordinate precision. Lead only: ESDAC downloads have usually needed a request form with name and email. Check again after 3 January.
3. **GEOROC.** `https://georoc.eu/` timed out (curl and browser). `https://api.georoc.eu/api/v1/` returned a holiday-closure page instead of the API. The data repository `https://data.goettingen-research-online.de` returned 503 "Site Maintenance" on the API and a bot check page in the browser. I did not try to pass the bot check.
4. **EarthChem.** `https://portal.earthchem.org/` returned a service notice saying the portal is offline because of security problems. `ecp.iedadata.org` did not resolve.
5. **Geochronology compilations.** None reached. The same outages apply.
6. **OpenAlex.** Returned 429. The anonymous daily quota was used up. Crossref was used instead for a few literature checks.
7. **GEMAS project site** `gemas.geolba.ac.at`: connection failed. Detection limits for GEMAS were not found in the service.
8. **GEOBASI licence and documentation.** `www.geobasi.it` does not resolve. No licence text found. The Tuscany GeoNetwork search API needs a session token (403). Ask Regione Toscana / LaMMA before reuse.
9. **GEOBASI soil element values.** See above. Not retrieved.
10. **University geochemical atlases** (Campania, Sardinia, Calabria and the national atlas by the Naples group). Crossref confirms papers exist, for example a 2007 paper on Campania stream sediments (doi 10.1016/j.gexplo.2006.07.006). No open data service or file was found. Treat as paper-only.
11. **Old mining-agency stream sediment surveys (RIMIN) outside Tuscany.** Not found in any catalogue. In Tuscany the archive is scanned documents (row 6). The 1985 UNISI survey in GEOBASI may come from that programme. That link is not stated in the data.
12. **Web search.** DuckDuckGo returned a block page. Not used.
13. **Emilia-Romagna and Veneto background maps** (row 8). Only catalogue entries were seen.

### What this means for an Italy gold model

#### Sample spacing against 500 m cells

Italy is about 301,000 km2. That is about 1.2 million cells of 500 m.

| Dataset | Samples in Italy | Area per sample | Average spacing | Cells per sample |
|---|---|---|---|---|
| GEMAS, one medium | 118 | about 2,550 km2 | about 50 km | about 10,000 |
| GEMAS, both media | 236 | about 1,280 km2 | about 36 km | about 5,100 |
| FOREGS stream sediment | 52 | about 5,800 km2 | about 76 km | about 23,000 |
| GEOBASI stream sediment (southern Tuscany only) | 20,191 | about 0.5 km2 (inside its 98 x 106 km box) | about 0.7 km | about 2 |

#### Which Australian layer each dataset can replace

- **GEMAS** is the Italian match for a continental low-density survey (like the National Geochemical Survey of Australia). It does not replace the dense surface geochemistry used as evidence in the Yilgarn work. Use: a smooth regional background of Au, As, Sb, W, Bi, Te at about 50 km. With 118 points it can only tell provinces apart (for example Alps against Apennines). It cannot rank cells inside a province.
- **FOREGS** adds nothing for gold. No Au, and half the density of GEMAS.
- **GEOBASI stream sediments** are the only match for the "surface geochemistry as separate evidence" layer, and only for southern Tuscany. Use catchment-based features (each sample speaks for the catchment upstream, not for the cell it sits in). Pathfinders As, Sb, Hg, W, Ag are present but only as high values. There is no gold assay. The data are from 1985.
- **Ex-Rimin scans** are a place to read old assays by hand. They are not a model layer.
- **ARPA Piemonte, Emilia-Romagna and Veneto maps** cover the wrong elements or the wrong areas (plains). Not useful.

#### What is missing

- Gold assays at useful density anywhere in Italy.
- Any open stream sediment or soil point data over the Alpine gold belt (Monte Rosa, Valle d'Aosta, western Alps), Sardinia and Calabria.
- Drilling assays and company surface geochemistry (the WAMEX-type evidence). Nothing like it was found.
- Rock geochemistry and geochronology. Not checked because the sources were down.

#### Clear statement

Geochemistry **cannot be a real model input for all of Italy**. The open national data are 118 to 236 points and cannot inform 500 m cells. Leave geochemistry out of the national feature set. If wanted, add one smooth GEMAS province-scale background feature and test that it does not just encode geography. In southern Tuscany, GEOBASI is dense enough to be a real input or an independent check, but it has no gold values, its pathfinders are high-value only, and its reuse terms are not stated.

#### Next steps a person must do

1. Open the FOREGS data page by hand if the 52 points are wanted (low value).
2. After 3 January, check ESDAC for LUCAS Heavy Metals: request form, element list, Italian count.
3. Ask LaMMA / Regione Toscana for the GEOBASI licence before using it.
4. Retry GEOROC and EarthChem in January.

---

## Italy gold model: geophysics, elevation and satellite data

Research and checks done on 2026-12-30. Probes only. No bulk download. No login used.
Probe output is in `D:/earthmine_data/scratch/italy_probe/geophysics_satellite/`.

### 1. Short summary

- **Italy has no open national magnetic, gravity or radiometric grid like the 80 m grids of Western Australia.** The national maps exist, but what I could reach today are pictures, not numbers.
- **Magnetics.** The only open numeric grid that covers all of Italy is EMAG2 v3 (NOAA). It is a 2 arc-minute grid (about 3.7 km by 2.8 km over Italy), given at 4 km height. I read the Italy window: 51% of cells come from the Italian national compilation (source code 23). That is about 40 times coarser than the WA 80 m grid.
- **Gravity.** Best open numeric grid: the Pan-Alpine (AlpArray) Bouguer grid, about 4 km cells, CC BY 4.0, but it stops at 41 N (no Calabria, Sicily, or most of Sardinia). GGMplus covers all of Italy at about 220 m, but its fine detail is computed from topography, not measured. ISPRA has a real digital Bouguer dataset at 1:250,000 (368,393 stations, metadata says CC BY 4.0), but its download link is dead and its map service failed today.
- **Radiometrics.** I found no open national airborne radiometric grid. Nothing replaces the WA radiometric layer.
- **Heat flow and Moho.** Open but very coarse: IHFC global heat flow points (1,998 points in the Italy box, CC BY 4.0), ISPRA heat-flow contours (14 lines), European Moho grid at 0.1 degree.
- **Elevation is the strong layer.** TINITALY 1.1 (INGV) is a 10 m bare-ground DEM for all of Italy, CC BY 4.0, with a working WCS and 193 zip tiles (10.57 GB total). Copernicus GLO-30 is open on AWS with no login.
- **Satellite.** Sentinel-2 L2A (Earth Search on AWS, open HTTPS COGs), Landsat C2 L2 and ASTER L1T (Planetary Computer, anonymous signed URLs) all work without login. ESA WorldCover 10 m works without login. CORINE needs a login or was blocked.
- **Blocked today:** ISPRA `sgi2` services (TLS certificate does not match the host name), `www.isprambiente.gov.it` (connection closed), EEA services (HTTP 403 / 503), JRC radiation atlas (service unavailable), WDMAM 2.2 (sign-in), Geothopica (registration), OpenAlex (rate limit used up).

### 2. Verified datasets

Sizes are from HTTP HEAD `Content-Length` unless stated. "Italy box" means lon 6.5 to 18.6, lat 35.4 to 47.2 (it includes sea and parts of neighbours).

#### 2.1 Magnetics

| Name | Provider | What it is | Access and exact URL | Format | Size / count | Coverage and scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| EMAG2 v3 | NOAA NCEI / CIRES | Global magnetic anomaly grid. Two fields: `UpCont` (4 km above ellipsoid, land and sea) and `SeaLevel` (sea and coast only) | Direct file. `https://www.ngdc.noaa.gov/geomag/data/EMAG2/EMAG2_V3_UpCont_DataTiff.tif` ; source code grid `.../EMAG2_V3_Code.tif` ; error grid `.../EMAG2_V3_Error_DataTiff.tif` ; CSV `https://www.ngdc.noaa.gov/geomag/data/EMAG2/EMAG2_V3_20170530/EMAG2_V3_20170530.zip` | GeoTIFF float32, not compressed, 128x128 internal tiles, 10800 x 5399. Longitude runs 0 to 360. Nodata 99999 | Each data TIFF 239,593,097 bytes. CSV zip 1,167,583,749 bytes | Global. 2 arc-minute = about 3.7 km north-south and about 2.8 km east-west at 42 N | No licence stated on the product page `https://www.ncei.noaa.gov/products/earth-magnetic-model-anomaly-grid-2`. Metadata landing page returned HTTP 503. DOI given on page: 10.7289/V5H70CVX | HEAD 200 on the TIFFs. Read the TIFF header and 12 internal tiles (786,432 bytes per file) by HTTP range for Code, UpCont and Error. Italy box = 355 x 364 cells. 92.3% of cells have data. Source codes: 23 "Italy" 65,334 cells (51%), 15 "Eurasia" 18,339, 17 "France" 13,151, 19 "Getech" 8,474, 109 "Mediterranean" 7,584, 5 "Algeria" 2,681, 888 ambiguous 3,028, 999 no data 10,629. UpCont range -252 to +292 nT, standard deviation 40 nT. Error value for the Italy cells is 174 nT |
| WDMAM NGDC candidate v1.1 (old) | CIRES geomag.org | Older global magnetic grid, 3 arc-minute, at 5 km height | Direct file `https://geomag.org/models/WDMAM/WDMAM_NGDC_V1.1.zip` | zipped xyz | 142,614,352 bytes | Global, about 5.5 km | No licence stated on `https://geomag.org/models/wdmam.html` | HEAD 200. Page text read. Older and coarser than EMAG2 v3, so no reason to use it |
| Carta Aeromagnetica d'Italia 1:1,000,000 (1994) | ISPRA Servizio Geologico d'Italia | The national aeromagnetic map, as a scanned picture | Web viewer `http://sgi.isprambiente.it/milione_grav/milioneaero_1994.html` | Zoomify image tiles (JPEG) | 8451 x 10699 pixels, 1928 tiles | All Italy, 1:1,000,000 | No licence stated on the page | HTTP 200. Read `.../milioneaero_1994/milione_aeromagnetica_1994/ImageProperties.xml`. **Picture only, no numbers** |

#### 2.2 Gravity

| Name | Provider | What it is | Access and exact URL | Format | Size / count | Coverage and scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| Pan-Alpine gravity database 2020 (AlpArray) | Zahorec et al., GFZ Data Services, DOI 10.5880/fidgeo.2020.045 | Bouguer anomaly, free-air anomaly, mass correction, bathymetric correction and height grids, built from 349,938 land stations in 10 countries | Direct file `https://datapub.gfz.de/download/10.5880.FIDGEO.2020.045gewv/2020-045_Zahorec-et-al_AAGRG.zip` | Surfer ASCII grids (`DSAA`) plus one text table (lon, lat, values) | Zip 3,807,820 bytes. Grid 405 x 279 = 112,995 nodes, no blanks | Lon 2 to 23 E, lat 41 to 51 N. Node spacing 0.052 deg x 0.036 deg = about 4.1 km x 4.0 km. **Stops at 41 N** | "CC-BY-4.0" on `https://dataservices.gfz.de/10.5880/fidgeo.2020.045/the-pan-alpine-gravity-database-2020` | Downloaded the zip (3.8 MB, under the limit), listed it, read the Bouguer grid header: range -182.8 to +206.6 mGal. Station points are not released, only grids |
| GGMplus | Curtin University (Hirt et al. 2013) | Modelled gravity at the Earth surface. Gravity disturbance `dg`, acceleration `ga`, deflections, quasigeoid | Direct file. Pattern `https://ddfe.curtin.edu.au/gravitymodels/GGMplus/data/dg/N{lat}E{lon}.dg` (5 deg tiles, name = south-west corner). Italy tiles: N35E005, N35E010, N35E015, N40E005, N40E010, N40E015, N45E005, N45E010, N45E015 | Raw binary, big-endian int16 (`dg`, unit 0.1 mGal) or int32 (`ga`), 2500 x 2500, south to north | `dg` tile 12,500,000 bytes; `ga` tile 25,000,000 bytes. 9 tiles for Italy | Land within 60 deg latitude plus about 10 km of sea. 0.002 deg = about 220 m north-south | Readme says "freely available"; no formal licence. `https://ddfe.curtin.edu.au/gravitymodels/GGMplus/GGMplus_readme.dat` | Directory listing 200. HEAD 200 on 3 tiles. Tile list read. **Readme says the short-scale part is computed from topography within 200 km. Below about 10 km it is a terrain model, not measured gravity** |
| WGM2012 | Bureau Gravimetrique International (BGI) | Global Bouguer, isostatic and free-air grids from EGM2008 and DTU10 | Page `https://bgi.obs-mip.fr/grids-and-models-2/` ; DOI 10.18168/bgi.23. Grid files are served through a catalogue widget; I could not get a direct file URL | Not confirmed | Not confirmed | Global, 2 arc-minute (about 3.7 km) | Restricted. Page says products are "provided for academic purposes". Terms: `https://bgi.obs-mip.fr/data-products/terms-of-use/` say free "for non-commercial use to public research or academic institutions" | Pages returned 200 and were read. Catalogue metadata says no registration needed. File URL not verified. **Terms do not fit a commercial exploration use** |
| Carta Gravimetrica d'Italia 1:1,000,000 (1989) and 1:1,250,000 (2004) | ISPRA (with ENI and OGS for the 2004 map) | National Bouguer maps as scanned pictures | Web viewers `http://sgi.isprambiente.it/milione_grav/milionegrav_1989.html` and `http://sgi.isprambiente.it/milione_grav/milionegrav_2004.html` | Zoomify image tiles | Not measured | All Italy and seas | No licence stated on the pages | HTTP 200 on both pages; both call the Zoomify viewer. **Pictures only** |

#### 2.3 Heat flow and crust

| Name | Provider | What it is | Access and exact URL | Format | Size / count | Coverage and scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| Global Heat Flow Database, release 2024 (file version 2026.03) | IHFC, GFZ Data Services, DOI 10.5880/fidgeo.2024.014 | Point heat-flow measurements | Direct file `https://datapub.gfz.de/download/10.5880.FIDGEO.2024.014-VEueRf/GHFBD-R2024_v.2026-03.zip` | Zip with tab text (39 MB unpacked) and xlsx. Fields `q`, `q_uncertainty`, `name`, `lat_NS`, `long_EW`, `elevation`, `environment`, ... | Zip 18,510,789 bytes. 91,182 rows worldwide | Global points. **Italy box: 1,998 points** = 970 offshore, 826 onshore, 202 lake or river | "Creative Commons Attribution 4.0 International" (file header, and landing page `https://dataservices.gfz.de/10.5880/fidgeo.2024.014/the-global-heat-flow-database-release-2024`) | Read the zip directory by HTTP range, then fetched only the text member (2.87 MB) and counted rows by coordinates. There is no country column, so the count is by box, not by border |
| Geotermia (ISPRA) | ISPRA, ArcGIS server `sinacloud` | Geothermal wells, thermal springs, heat-flow contour lines | ArcGIS REST `https://sinacloud.isprambiente.it/arcgisgeo/rest/services/Geotermia/Geotermia/MapServer` | Feature layers, EPSG:4326 | Layer 0: 942. Layer 1: 460. Layer 2: 14 | All Italy. Contours are small-scale | No licence stated (service `copyrightText` is empty) | `?f=json` 200, counts by `returnCountOnly=true`, sample records read. See section 3 |
| European Moho depth map | Grad, Tiira and ESC Working Group (2009), University of Helsinki | Depth to Moho and its uncertainty | Direct file `https://www.seismo.helsinki.fi/mohomap/img/Europe_moho_depth_2007.grd.gz` ; uncertainty `.../Europe_moho_uncertainty_2007.grd.gz` ; text `.../Europe_moho_depth+uncertainty_2007.asc.gz` | GMT netCDF grid; ASCII lon, lat, depth km, uncertainty km | 2,337,193 ; 2,309,138 ; 2,469,119 bytes | European plate, 0.1 deg (about 11 km x 8 km) | No licence stated. Page asks users to cite the 2009 paper. `https://www.seismo.helsinki.fi/mohomap/` | HEAD 200 on three files. First rows of the ASCII file read by range |
| CRUST1.0 | Laske, Ma, Masters, Pasyanos (UCSD) | Global crust model incl. Moho depth | Direct file `https://igppweb.ucsd.edu/~gabi/crust1/crust1.0.tar.gz` | tar.gz of text grids | 1,155,392 bytes | Global, 1 deg (about 111 km) | No licence stated on `https://igppweb.ucsd.edu/~gabi/crust1.html` | HEAD 200, page read. Too coarse to matter; listed only as a fallback |

#### 2.4 Elevation

| Name | Provider | What it is | Access and exact URL | Format | Size / count | Coverage and scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| TINITALY 1.1 | INGV Pisa, DOI 10.13127/tinitaly/1.1 | Bare-ground DEM (a DTM) of all Italy | (a) WCS `https://tinitaly.pi.ingv.it/TINItaly_1_1/wcs` (use https; http gives 301). (b) Tile zips, pattern `https://tinitaly.pi.ingv.it/data_1.1/{tile}_s10/{tile}_s10.zip`, e.g. `w51585_s10`; tile names are listed on `https://tinitaly.pi.ingv.it/Download_Area1_1.html` | GeoTIFF float32, EPSG:32632 (UTM 32N), nodata -9999 | WCS grid 100,750 x 129,250 cells. 193 tile zips, 10,569,534,732 bytes in total (0.7 MB to 97.6 MB each) | All Italy, **10 m** cells. Extent E 312,500 to 1,320,000, N 3,930,000 to 5,222,500 | "published with a CC BY 4.0 license" on `https://tinitaly.pi.ingv.it/` | WCS GetCapabilities 200 (8 coverages). DescribeCoverage read. A 2 km x 2 km GetCoverage near Monte Rosa returned a 200 x 200 float32 GeoTIFF (173,460 bytes), max 4,335 m. HEAD 200 on all 193 zips |
| Copernicus DEM GLO-30 | ESA / Sinergise on AWS | Global surface model (includes trees and buildings) | Direct file. Pattern `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM/Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM.tif` ; list of tiles `https://copernicus-dem-30m.s3.amazonaws.com/tileList.txt` | Cloud-optimised GeoTIFF float32, 3600 x 3600 per 1 deg tile | Tile N45 E007: 42,594,792 bytes. 136 tiles exist for lat 35 to 47, lon 6 to 18. `tileList.txt` 1,110,900 bytes, 26,450 tiles worldwide | Global land, 1 arc-second = about 30 m x 23 m over Italy | "available on a free basis for the general public" under the Copernicus DEM licence; stated on `https://registry.opendata.aws/copernicus-dem/` and in `https://copernicus-dem-30m.s3.amazonaws.com/readme.html` | HEAD 200 with no credentials. Readme and tile list read |
| Copernicus DEM GLO-90 | Same | Same at 3 arc-second | Pattern `https://copernicus-dem-90m.s3.amazonaws.com/Copernicus_DSM_COG_30_N{lat}_00_E{lon}_00_DEM/Copernicus_DSM_COG_30_N{lat}_00_E{lon}_00_DEM.tif` | COG | Tile N45 E007: 5,244,538 bytes | About 90 m | Same as GLO-30 | HEAD 200 |
| Copernicus DEM GLO-30 (copy) | Microsoft Planetary Computer, collection `cop-dem-glo-30` | Same data on Azure | STAC search, then sign the asset URL (see 3.3). Example asset `https://elevationeuwest.blob.core.windows.net/copernicus-dem/COP30_hh/Copernicus_DSM_COG_10_N47_00_E018_00_DEM.tif` | COG | 43,702,040 bytes for that tile | Same | STAC record says `proprietary`, no licence link | Unsigned HEAD 409. Signed HEAD 200 |

#### 2.5 Satellite images and land cover

| Name | Provider | What it is | Access and exact URL | Format | Size / count | Coverage and scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| Sentinel-2 L2A | Element 84 Earth Search on AWS, collection `sentinel-2-l2a` | Surface reflectance, 12 bands plus scene classification `SCL` | STAC API `https://earth-search.aws.element84.com/v1/search` (POST). Asset pattern `https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/{utm}/{band}/{sq}/{year}/{month}/{scene}/{B02..B12,B8A,SCL}.tif` | COG, one file per band, UTM | Example scene `S2A_32SKE_20230930_0_L2A`: B04 26,968,291 bytes; B11 7,283,784; B12 7,208,192; SCL 276,296. Search for the Italy box, June to September 2023, cloud under 10%: **4,426 scenes** | 10 m (B02, B03, B04, B08), 20 m (B05 to B07, B8A, B11, B12, SCL), 60 m (B01, B09). 2015 to today | "Access to Sentinel data is free, full and open" on `https://registry.opendata.aws/sentinel-2-l2a-cogs/`. STAC record links to the ESA Sentinel Data Legal Notice (that host did not resolve today) | Search returned 200 with `matched: 4426`. HEAD 200 on four assets, no credentials |
| Sentinel-2 L2A (copy) | Planetary Computer, collection `sentinel-2-l2a` | Same product | STAC `https://planetarycomputer.microsoft.com/api/stac/v1/search`, then sign | COG | Not measured | Same | STAC record says `proprietary`, no link | Search 200, item `S2C_MSIL2A_20261229T103441_R108_T32TNT_...` returned (data is current to yesterday) |
| Landsat Collection 2 Level-2 | USGS, served by Planetary Computer, collection `landsat-c2-l2` | Surface reflectance and surface temperature, Landsat 4 to 9 | STAC search on Planetary Computer, then sign. Example asset `https://landsateuwest.blob.core.windows.net/landsat-c2/level-2/standard/oli-tirs/2026/186/036/LC09_L2SP_186036_20261227_20261228_02_T2/LC09_L2SP_186036_20261227_20261228_02_T2_SR_B4.TIF` | COG, one file per band | That band: 95,981,141 bytes | 30 m reflective, 100 m thermal. 1982 to today | "There are no restrictions on Landsat data downloaded from the USGS" on `https://registry.opendata.aws/usgs-landsat/` | Search 200. Unsigned HEAD 409, signed HEAD 200. **Earth Search also lists Landsat (2,097 scenes for the Italy box, June to September 2023) but its assets are `s3://usgs-landsat/...`, a requester-pays bucket: plain HTTPS HEAD returned 403. Use Planetary Computer** |
| ASTER L1T | NASA / USGS, served by Planetary Computer, collection `aster-l1t` | Terrain-corrected radiance at sensor. 3 VNIR, 6 SWIR, 5 TIR bands. The SWIR bands are the ones used for clay, mica and carbonate | STAC search on Planetary Computer, then sign. Example `https://astersa.blob.core.windows.net/aster/images/L1T/2006/12/21/AST_L1T_00312212006102320_20150517130420_99777.SWIR.tif` | COG, three files per scene (VNIR, SWIR, TIR) | Example scene: VNIR 20,348,987; SWIR 12,110,279; TIR 2,497,285 bytes. **Italy box: 5,827 scenes; 1,870 with cloud under 10%** | VNIR 15 m, SWIR 30 m, TIR 90 m. Collection dates 2000-03-04 to 2006-12-31 | STAC record says `proprietary`, no licence link. NASA and LP DAAC policy pages returned 403 / 503 today, so not quoted | Search 200. Counted by paging the search with `limit=1000` (6 pages). Signed HEAD 200 on the three files |
| ESA WorldCover 2021 v200 | ESA / VITO on AWS | Land cover, 11 classes (tree cover, built-up, snow and ice, water, bare, ...) | Direct file. Pattern `https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N{lat}E{lon}_Map.tif` (3 deg tiles, name = south-west corner). Grid index `https://esa-worldcover.s3.eu-central-1.amazonaws.com/esa_worldcover_grid.geojson` | COG, EPSG:4326 | Tile N45E006: 106,497,465 bytes. Grid index 543,674 bytes | Global, **10 m** | "CC-BY 4.0" on `https://registry.opendata.aws/esa-worldcover-vito/` | HEAD 200 with no credentials. Also on Planetary Computer as `esa-worldcover` (signed HEAD 200, 75,430,355 bytes for N45E018) |
| Esri / Impact Observatory annual land cover | Planetary Computer, collection `io-lulc-annual-v02` | 9-class land cover per year, 2017 to 2023 | STAC search, then sign. Example `https://ai4edataeuwest.blob.core.windows.net/io-lulc/io-annual-lulc-v02/34T_20230101-20240101.tif` | COG per UTM zone tile | 167,688,537 bytes for that tile | 10 m | STAC record says `CC-BY-4.0` | Signed HEAD 200 |
| ViDEPI | Ministero dell'ambiente e della sicurezza energetica (UNMIG) | Scanned oil and gas exploration files: well logs, seismic lines, technical reports, KML | Web site `https://videpi.mase.gov.it/` (the old `videpi.com` redirects here). Script-driven pages | PDF, images, SEG-Y, KML | Not measured | Oil and gas basins only (Po plain, Adriatic, Apennine foredeep, Sicily) | "Creative Commons Attribuzione 4.0 Internazionale" on the home page | Home page 200, menu read in the browser. **No national gravity or magnetic grid here.** Menu items are wells, reports, attachments, SEG-Y, seismic, KML. Any gravity or magnetic maps would be scanned pages inside reports |

### 3. Services in detail

#### 3.1 ISPRA `sinacloud` ArcGIS server (works)

Root: `https://sinacloud.isprambiente.it/arcgisgeo/rest/services?f=json` (ArcGIS 10.91). Folders that answered without a token: `carte_storiche`, `CAVITA_ARTIFICIALI`, `CII_500K`, `ConsumoSuolo2021`, `geo`, `geo_app`, `geo_pitesai`, `Geositi`, `Geotermia`, `onegeology`, `raster_sina`, `servizi`. Folders that returned "Token Required" (code 499): `basemap`, `Consumo_Suolo`, `ConsumoSuolo`, `ConsumoSuoloDati`, `geo_raster`, `Hosted`, `MOSAICO`, `raster`, `TDF_BRANCH`, `Utilities`.

**No gravity or magnetic service is in the open folders.** Geophysics-related services found:

`Geotermia/Geotermia/MapServer` (capabilities Query, Map, Data; `maxRecordCount` 2000; `supportsPagination` true; EPSG:4326)

| Layer id | Name | Geometry | Count | Fields |
|---|---|---|---|---|
| 0 | Pozzi geotermici | point | 942 | `OBJECTID`, `Name`, `descriptio`, `timestamp`, `begin`, `end`, `altitudeMo`, `tessellate`, `extrude`, `visibility`, `drawOrder`, `icon` |
| 1 | Sorgenti geotermiche | point | 460 | same as layer 0 |
| 2 | Curve isoflusso di calore mW/mq | polyline | 14 | `OBJECTID`, `Value`, `Shape_Length` |

Notes: layer 0 and 1 look like a KML import. The useful text (year, purpose, operator) is packed inside `descriptio` as HTML. Layer 2 holds one multi-part line per contour value (10, 30, 40, ... mW/m2). Paging with `resultOffset` and `resultRecordCount` works (an offset past the end returned an empty list).

`geo/GEOPOTENTIAL_MAPS_TEMPERATURE_SERIALIZED/MapServer` (`maxRecordCount` 1000): layers 0 to 20, depth of the 60, 100 and 150 degree C isotherms (`temp60dg`, `temp100dg`, `temp150dg` are raster layers; the rest are feature layers). I read only the layer list. I did not check its extent; do not assume it covers all Italy.

`servizi/modello_ombreggiato_20m/MapServer`: 20 m hillshade of Italy from the IGM terrain model. Picture only. TINITALY is better.

#### 3.2 TINITALY WCS (works)

- Capabilities: `https://tinitaly.pi.ingv.it/TINItaly_1_1/wcs?service=WCS&request=GetCapabilities` (WCS 2.0.1, 552 KB).
- Coverages: `TINItaly_1_1__tinitaly_dem` (the numbers), `..._slope`, `..._hshd`, `..._svf_2d5`, `..._svf_ea`, `..._od`, `..._hsv`, `..._slope_2d5` (the last ones are image products).
- Box request that worked: `https://tinitaly.pi.ingv.it/TINItaly_1_1/wcs?service=WCS&version=2.0.1&request=GetCoverage&coverageId=TINItaly_1_1__tinitaly_dem&format=image/tiff&subset=E(410000,412000)&subset=N(5085000,5087000)`
- Axis labels are `E` and `N`, in metres, EPSG:32632. Fees and access constraints in the capabilities are `NONE`.
- I did not test the largest box the server will return. For the whole country, the 193 zip tiles are the safer route.

#### 3.3 STAC catalogues (work, no login)

Earth Search: `POST https://earth-search.aws.element84.com/v1/search` with JSON such as
`{"collections":["sentinel-2-l2a"],"bbox":[6.6,35.4,18.6,47.1],"datetime":"2023-06-01T00:00:00Z/2023-09-30T23:59:59Z","query":{"eo:cloud_cover":{"lt":10}},"limit":100}`. The reply has `context.matched`, and a `next` link for paging. Sentinel-2 asset links are public HTTPS. Collections seen: `sentinel-2-l2a`, `sentinel-2-c1-l2a`, `sentinel-2-l1c`, `sentinel-2-pre-c1-l2a`, `landsat-c2-l2`, `cop-dem-glo-30`, `cop-dem-glo-90`, `sentinel-1-grd`, `naip`.

Planetary Computer: `POST https://planetarycomputer.microsoft.com/api/stac/v1/search`, same JSON shape. 144 collections. The reply has no total count; follow the `next` link (max 1000 items per page worked). Asset links point to Azure blobs that return HTTP 409 until signed. Signing needs no account:
- one URL: `GET https://planetarycomputer.microsoft.com/api/sas/v1/sign?href=<asset url>` returns JSON with a signed `href`;
- or one token per collection: `GET https://planetarycomputer.microsoft.com/api/sas/v1/token/<collection id>`, then add the token as the query string. The token I got was valid for about one day.

#### 3.4 How to fetch tiles for a bounding box without login

- **Copernicus GLO-30:** loop over whole degrees of the box, build the name `Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM`, keep the ones that are in `tileList.txt` (missing = sea), GET the `.tif`. Italy needs 136 tiles, roughly 40 MB each on land.
- **TINITALY:** WCS GetCoverage with `subset=E(min,max)&subset=N(min,max)` in UTM 32N metres, or take the tile zips listed on the download page.
- **Sentinel-2:** Earth Search query above; read the band `href` values; GDAL can read them through `/vsicurl/` and cut a window, so full files are not needed.
- **Landsat and ASTER:** Planetary Computer search, sign, then the same `/vsicurl/` reading.
- **WorldCover:** tiles are 3 x 3 degrees named by south-west corner (multiples of 3), e.g. `N45E006`.

### 4. Not verified or blocked

| Item | What I asked for | What came back | Status |
|---|---|---|---|
| ISPRA **Cartografia Gravimetrica Digitale d'Italia 1:250.000** (the real numeric Bouguer data: 39 sheets, raster and vector, 368,393 observed gravity values, density 2.67, with ENI and OGS) | Metadata `https://catalogosgi.isprambiente.it/geoportal2/rest/document?id=ispra_rm:Gravimetrica250K_DT` ; download link from that record `https://groupware.sinanet.isprambiente.it/cartografia-gravimetrica-digitale/library/download-dati` ; portal link `http://www.sinanet.isprambiente.it/it/sia-ispra/download-mais/cartografia-gravimetrica-digitale` | Metadata 200 and states "Dato concesso con licenza CC-BY-4.0". Download link 404. Portal link: host name does not resolve | **Exists and is open on paper, but I could not reach the data. Manual follow-up needed** |
| ISPRA geophysics map service `servizi/Geofisica` (layers named on the portal: 0 Anomalie di Bouguer (raster), 1 Anomalie di Bouguer, 2 Linee CROP, 4/5/6 Isoanomale di Bouguer 2, 6, 10 mgal) and GeoServer workspace `gfi` (gravity stations `gfi:gravimetrica_metadati`, magnetic stations `gfi:magnetica`, and others) | `https://sgi2.isprambiente.it/arcgis/rest/services?f=json` and `http://sgi2.isprambiente.it/geoserver/gfi/wms?...` | HTTPS: certificate is not valid for `sgi2.isprambiente.it` (host name mismatch). I did not switch certificate checking off. HTTP: 404. The portal shows a notice that services are under extraordinary maintenance | Blocked. Layer names come from the portal page `https://portalesgi.isprambiente.it/?page_id=7980`, not from the service |
| ISPRA main site pages for the gravity and aeromagnetic maps, and `grav-1250-completo.pdf` | `https://www.isprambiente.gov.it/...` by curl and by browser | Connection closed by the server (curl error 56; browser `ERR_SOCKET_NOT_CONNECTED`) | Blocked |
| ISPRA land cover services | `https://sdi.isprambiente.it/geoserver/...`, `https://sdi03.isprambiente.it/...`, `https://snpageoserver.isprambiente.it/...` | 503, 503, connection timeout | Blocked today |
| ISPRA metadata catalogue search | `https://catalogosgi.isprambiente.it/geoportal2/rest/find/document?searchText=...` | `gravimetrica`: 6 records. `aeromagnetica`, `magnetica`, `radiometri`: 0 records | Works. There is no catalogue record for a numeric aeromagnetic or radiometric dataset |
| INGV open data registry | `https://data.ingv.it/api/3/action/package_search?q=...` (867 datasets) | `aeromagnetic`, `magnetic anomaly`, `heat flow`, `radiometric gamma`: 0. `magnetic`: 49, all local (Etna, drill cores). `gravity`: 9, none national | Works. **No national aeromagnetic or gravity grid in the INGV registry** |
| Italian aeromagnetic compilations as numbers (AGIP / ENI; Chiappini et al. 2000, doi 10.4401/ag-3676; Caratori Tontini et al. 2004, doi 10.4401/ag-3358) | Crossref lookup for the papers | Papers exist. I found no download link for the grids | Not available as open numbers, as far as I could find. EMAG2 v3 already contains an Italian compilation at 2 arc-minute |
| OGS national gravity or magnetic data | `https://www.ogs.it/en/search/node?keys=gravity+map+Italy` ; `https://data.ogs.it/` | Search page 200 with no dataset result; `data.ogs.it` does not resolve | Not found |
| WDMAM 2.2 | `https://wdmam.org/download.php` in the browser | Page shows "Sign in to download" | Manual: needs login |
| WGM2012 grid files | BGI catalogue record for DOI 10.18168/bgi.23 | Metadata only; file list is loaded by a script that timed out in the browser | File URL not verified. Licence is academic / non-commercial anyway |
| Geothopica (CNR-IGG): national geothermal database, heat-flow map, isotherms at 1000, 2000, 3000 m | `https://geothopica.igg.cnr.it/` | Site 200. Text says data access is after registration and acceptance of terms. Terms page states CC BY 4.0 | Manual: needs login |
| CORINE Land Cover 2018, 100 m raster | `https://land.copernicus.eu/en/products/corine-land-cover/clc2018` | Page 200. Shows "Register/Login" and a pre-packaged raster of 125 MB (`u2018_clc2018_v2020_20u1_raster100m`). Page also said several systems are currently unavailable. I did not try to download | Manual: needs login (not tested past the login button) |
| CORINE map service at EEA | `https://image.discomap.eea.europa.eu/arcgis/rest/services/Corine/CLC2018_WM/MapServer?f=json` by curl and by browser | 403 Forbidden both times | Blocked |
| EEA data catalogue | `https://sdi.eea.europa.eu/catalogue/...` | 403 on the search API, 503 "temporary" page on the site | Blocked today |
| European Atlas of Natural Radiation (JRC): uranium, thorium, potassium in soil, gamma dose | `https://remon.jrc.ec.europa.eu/About/Atlas-of-Natural-Radiation` and `https://data.jrc.ec.europa.eu/...` | Both redirect to "temporary unavailability of services" | Not verified |
| Regional radioactivity maps (Tuscany, doi 10.1080/17445647.2013.802999; Veneto, doi 10.1080/17445647.2014.923348) | Crossref lookup | Papers exist. They are published maps; I did not find numeric grids | Not verified as data |
| Italy Moho (Spada et al. 2013, doi 10.1093/gji/ggt148) | Crossref lookup | Paper exists. Grid not looked for | Not verified as data |
| OpenAlex | `https://api.openalex.org/works?search=...` | "Rate limit exceeded" for the shared address. The reply suggests getting a key with an email address; I did not do that. Used Crossref instead | Blocked |
| NOAA metadata page for EMAG2, USGS and NASA licence pages, ESA Sentinel legal notice | Several URLs | 503, 403, 403, host not resolved | Licence wording for EMAG2 and ASTER not quoted from a primary page |
| Planetary Computer ASTER L1T after 2006 | Collection extent | Ends 2006-12-31 | ASTER SWIR after 2006 is not in this catalogue |

### 5. What this means for an Italy gold model

#### 5.1 Which Australian layer each dataset can replace

| WA layer (80 m) | Best open Italian stand-in | Cell size | Compared with 80 m | What it means for 500 m cells |
|---|---|---|---|---|
| Magnetics (TMI and derivatives) | EMAG2 v3 `UpCont` | about 3.7 km x 2.8 km, at 4 km height | About 40 times coarser. Also smoothed by the 4 km height | One magnetic value covers about 40 model cells. It can separate big blocks (ophiolite belts, volcanic provinces, basement highs). It cannot show a fault, a dyke or a small intrusion. Use it as a regional feature only. Do not compute edge or texture features from it at 500 m |
| Gravity (Bouguer and derivatives) | Pan-Alpine Bouguer grid north of 41 N. Nothing equal south of 41 N | about 4 km | About 50 times coarser | Same as magnetics: province scale only. South of 41 N the model must run without measured gravity, or use GGMplus knowing it is mostly terrain |
| Gravity fine detail | GGMplus `dg` | about 220 m | Looks finer than a 500 m cell, but the detail is computed from topography | Adds almost nothing that the DEM does not already give. If used, treat it as a terrain feature, not as geology |
| Radiometrics (K, Th, U) | **None** | - | - | This layer is missing. Partial substitutes: Sentinel-2 and ASTER band ratios on bare ground, and stream-sediment or soil chemistry (another agent's topic) |
| DEM | TINITALY 1.1 (10 m), Copernicus GLO-30 (30 m) | 10 m | 8 times finer than the WA grids | The best Italian layer. Each 500 m cell holds 2,500 DEM cells. Slope, relief, valley depth, drainage and ridge lines can be computed properly. Useful for placer gold (rivers of the Po basin) and for mapped-fault support in mountains |
| Regolith and cover | ESA WorldCover (10 m) | 10 m | Finer, but a different thing | It does not map regolith. Use it to mask towns, water, snow and ice, and to measure how much of each cell is bare enough for satellites to see rock |
| Satellite alteration (not used much in WA) | Sentinel-2 L2A (B11, B12, B8A, B04, B02), ASTER L1T SWIR, Landsat | 10 to 30 m | Finer than 80 m | Only works where rock or soil is exposed. See 5.3 |
| Deep structure (no WA equivalent used) | IHFC heat-flow points, ISPRA heat-flow contours, European Moho 0.1 deg | 10 km and coarser | Far coarser | These vary slowly across Italy. In a model they act almost like a "which region" label. Good for a map figure, risky as features, because they let the model learn regions instead of geology |

#### 5.2 What is missing

1. **A measured magnetic grid finer than about 3 km.** The Italian aeromagnetic survey exists, but only as a 1:1,000,000 picture and inside EMAG2.
2. **A measured gravity grid for all Italy.** The ISPRA 1:250,000 digital Bouguer data would fill this (station spacing implies kilometre scale, still far from 80 m). It needs a manual request or a later retry.
3. **Any radiometric grid.**
4. **Anything at 80 m.** Even the best case (ISPRA gravity) is kilometre scale. The WA model drew much of its skill from magnetic structure at deposit scale. That is not possible in Italy with open data.

#### 5.3 Vegetation, snow and towns

Satellite alteration mapping needs bare rock or soil. Italy is not like the Yilgarn:
- The Alps and Apennines, where most hard-rock gold occurrences are, are largely forest and pasture below the tree line and snow or ice at the top.
- The Po plain and the coasts are farmland and towns.
- Snow-free, leaf-off, cloud-free dates rarely coincide in the mountains.

So Sentinel-2 and ASTER features will be valid for a small share of cells, mostly high alpine rock, dry southern slopes, Sardinia and volcanic areas. Plan for this:
- Build a per-cell "visible bare fraction" from WorldCover (bare, sparse vegetation) and the Sentinel-2 `SCL` band.
- Compute band ratios only on visible pixels and give the model the bare fraction as its own feature, so missing data is not read as "no alteration".
- Expect the satellite features to help in a few districts, not across the country. I did not compute the bare share; that is a first task for the pipeline.

#### 5.4 Recommendation

- Build the Italy feature stack around **geology map + faults + TINITALY terrain**, with geophysics as a few coarse regional features (EMAG2 `UpCont`, Pan-Alpine Bouguer where it exists).
- Do not copy the WA magnetic and gravity derivative features. At 3 to 4 km they would be smooth noise at 500 m.
- Try again later, or ask ISPRA by hand, for the 1:250,000 digital gravity data. It is the one real upgrade available, and the metadata says CC BY 4.0.
- Avoid WGM2012 (academic-use terms) and WDMAM 2.2 (login).
- Keep heat flow and Moho out of the first model, or test them with spatial block validation and watch for the "region label" effect.
- State in the model card that the Italy model has much weaker geophysics than the Yilgarn model, so its scores should not be compared directly.

---

## Italy gold model: open data from the northern regional geoportals

Research and verification only. Probed on 2026-12-30. Nothing was bulk downloaded.
Probe output is in `D:/earthmine_data/scratch/italy_probe/regions_north/out/`.

### 1. Summary

- Every northern region has some open vector geology that can be read by machine. Quality varies a lot.
- **No northern regional portal has an open list of gold mines or gold occurrences.** I counted the gold records in every mine layer I could reach. The count is zero everywhere a commodity field exists. Where mines are mapped in the gold districts (Valle d'Aosta, Lombardia) the layer has no commodity field.
- So the gold labels for the Monte Rosa districts must come from a national source or from the literature. That is another agent's topic. The regional portals give features, not labels.
- Best regional geology: Valle d'Aosta (open WFS, mapped at 1:10,000 to 1:100,000), Trentino (1:10,000, direct zip), Alto Adige (1:10,000 CARG, WFS, CC0).
- Piemonte, where Val Anzasca and Valsesia are, only has 1:250,000 vector geology (GeoPiemonte). It is clean and has faults, but it is coarse.
- Only Liguria has open regional geochemistry with gold: 1,115 stream sediment samples with an `oro` field.
- No region publishes airborne magnetics, radiometrics or gravity. I found none in any catalogue searched.
- 5 m DTMs are open in Piemonte, Lombardia, Liguria, Trentino and Veneto. Alto Adige has 2.5 m. Valle d'Aosta has lidar DTM through a tile download app.

### 2. Verified datasets

"Verified" means I requested the URL in this session and got the response described.

#### 2.1 Piemonte

| Name | Provider | What | Access and exact URL | Format | Size / count | Coverage, scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| GeoPiemonte Map (Carta geologica) | ARPA Piemonte, CNR IGG | Bedrock units, Quaternary, faults, contacts | ArcGIS REST `https://webgis.arpa.piemonte.it/ags/rest/services/geologia/Geo_Piemonte_250k/MapServer` ; direct zip `https://webgis.arpa.piemonte.it/w-metadoc/Download/GeoPiemonte.zip` | JSON, geoJSON, PBF; zip | Substrato 5,530 polygons; Quaternario 2,386; faults 1,921 lines; contacts 791; zip 14,066,727 bytes | All Piemonte, 1:250,000 | CC BY 4.0. Metadata links `https://webgis.arpa.piemonte.it/w-metadoc/_Licenze/licenzaCCBY4.0_GeoPiemonte.pdf` (HEAD 200, 187 kB). Stated in record `arlpa_to:07-11-00-D_2017-05-22-12:00` at `https://www.geoportale.piemonte.it/geonetwork/srv/api/records/` | `?f=json` 200; count query per layer; HEAD on zip 200 |
| Carta Litologico-Giacimentologica | ARPA Piemonte (Aquater 1988) | Lithology grouped by quarry use, derived from the 1:100,000 map | ArcGIS REST `https://webgis.arpa.piemonte.it/ags/rest/services/geologia/Carta_LitologicoGiacimentologica/MapServer` | JSON, geoJSON | 8,881 polygons | All Piemonte, from 1:100,000 | Not checked | `?f=json` 200; count |
| BDGeo100 Litologia | ARPA Piemonte | Lithotechnical units | REST `https://webgis.arpa.piemonte.it/server/rest/services/geologia/BDGeo100_Litologia/MapServer` ; zip `https://webgis.arpa.piemonte.it/w-metadoc/Download/BDGeo100_litologia.zip` | JSON; zip | 675 polygons; zip 4,883,244 bytes | All Piemonte, 1:100,000 | Not checked | `?f=json`, count, HEAD 200 |
| Mappatura dell'amianto in natura | ARPA Piemonte | Local lithology at 1:25,000 and 1:50,000, exploration permits, asbestos samples | REST `https://webgis.arpa.piemonte.it/server/rest/services/geologia/Mappatura_dell_amianto_in_natura/MapServer` ; zip `https://webgis.arpa.piemonte.it/w-metadoc/Download/amianto_naturale.zip` | JSON; zip | Litologia 1:25,000: 10,212 polygons; 1:50,000: 4,125; regional: 4,948; permits 153 polygons; zip 12,371,574 bytes | Western Alps ophiolite belt only | Not checked | `?f=json`, counts. Permit field `minerali` has 33 distinct values, all asbestos and talc types. `UPPER(minerali) LIKE '%ORO%'` returns 0. One value mentions "Auriferi". |
| Banca dati geotecnica | ARPA Piemonte | Boreholes, soil samples, geophysical tests (engineering, not mineral) | REST `https://webgis.arpa.piemonte.it/server/rest/services/geologia/banca_dati_geotecnica/MapServer` | JSON | Perforazioni 16,857 points; Campioni 6,601; geophysics points 1,031; lines 1,353 | Piemonte, mostly plain and roads | Not checked | `?f=json`, counts |
| Aree omogenee Cr-Ni-Co-V nei suoli | ARPA Piemonte | Background values for Cr, Ni, Co, V in plain soils. No gold, no As. | REST `https://webgis.arpa.piemonte.it/server/rest/services/suolo/aree_omo_cr_ni_co_v/MapServer` | JSON | 25 polygons | Po plain | Not checked | `?f=json`, count |
| DTM 5 m ICE 2009-2011 | Regione Piemonte | Lidar-derived DTM | WCS `https://geomap.reteunitaria.piemonte.it/ws/taims/rp-01/taimsdtmwcs/wcs_ice_2009_2011_dtm?service=WCS&version=1.0.0&request=GetCapabilities` (coverage name `DTM`) ; tile download through the geoportal viewer | GeoTIFF via WCS | Not sized | All Piemonte, 5 m | CC BY 4.0. Metadata record `r_piemon:224de2ac-023e-441c-9ae0-ea493b217a8e` gives `https://creativecommons.org/licenses/by/4.0/deed.it` | WCS GetCapabilities 200 (2,914 bytes); metadata XML read |
| DTM 25 m ICE 2009-2011 | Regione Piemonte | Resampled DTM | Direct zip `https://www.datigeo-piem-download.it/direct/Geoportale/RegionePiemonte/DTM25/DTM25_2009-2011_PIEMONTE_ICE/DTM25_2009-2011_PIEMONTE_ICE.zip` | zip | 128,325,861 bytes | All Piemonte, 25 m | Not read for this record | HEAD 200 |
| PRAE (quarry plan) | Regione Piemonte | Quarry planning areas. Quarries only. | Direct zip `https://www.datigeo-piem-download.it/direct/Geoportale/RegionePiemonte/PRAE/PRAE_stralcio_DCR122-20649_2025-09-30.zip` | zip | 14,301,010 bytes | Piemonte | Not checked | HEAD 200 |

Piemonte catalogue search (`https://www.geoportale.piemonte.it/geonetwork/srv/ita/q?any=...`): "miniere" 8 hits (all quarry plan or landscape), "giacimenti" 0, "geochimica" 0, "oro" 0, "gravimetria" 0, "geofisica" 1 (the geotechnical database).

#### 2.2 Valle d'Aosta

| Name | Provider | What | Access and exact URL | Format | Size / count | Coverage, scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| Carta Geologica Continua | Regione Valle d'Aosta (Attivita geologiche) | Geological units, faults and thrusts, resource points, structural measurements | WFS 1.1.0 (QGIS Server) `https://servizisct.regione.vda.it/ows/public/CartaGeologicaContinua?SERVICE=WFS&REQUEST=GetCapabilities` | GML, GeoJSON | See layer list in section 3 | Whole region at 1:100,000; large parts at 1:10,000 | No licence stated on the service (Fees "None", AccessConstraints "None"). The region's open data page says products use CC0, CC BY 4.0 or CC BY-NC 4.0 and that each product page says which: `https://geoportale.regione.vda.it/informazioni/open-data/` | GetCapabilities 200 (13,632 bytes, 15 feature types); `resultType=hits` per layer; sample GeoJSON |
| Geology raster packages | Regione Valle d'Aosta | Georeferenced map images | Direct zips under `https://mappe.partout.it/Data/Geologia/Carte/` : `CartaGeologica100k.zip` 38,758,852 bytes; `CartaGeologica25k.zip` 86,048,868; `CartaGeologica10k.zip` 125,236,939; `CartaGeologica50kF70.zip` 44,797,205 | zip (raster, per the portal text) | as listed | Region | Not stated on the page | HEAD 200 on each. Contents not opened. Pictures cannot feed the model. |
| DTM 2005/2008 aggregato (lidar) and DTM 2022 Dora Baltea | Regione Valle d'Aosta | Lidar DTM | Download app `https://mappe.regione.vda.it/pub/geonavitg/geodownload.asp?carta=DTM0508` (and `?carta=DTM2022_DORA`) | Not checked | Not sized | Whole region (2005/2008); valley floor (2022) | Licence file named `CC_BY_DTM_v2.pdf` at `https://metadati.partout.it/metadata_documents/CC_BY_DTM_v2.pdf` (not opened) | Page `https://geoportale.regione.vda.it/download/dtm/` 200; app page 200. Tile download not tried. |

#### 2.3 Lombardia

| Name | Provider | What | Access and exact URL | Format | Size / count | Coverage, scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| Carta Geologica 250.000 | Regione Lombardia | Geological units and faults | ArcGIS REST `https://www.cartografia.servizirl.it/expo/rest/services/gpt/cartageo_250/MapServer` ; zip `REGIONE_LOMBARDIA.zip` (7 MB) from the geoportal download page for metadata id `r_lombar:a1cbcd90-f0dd-4af2-88ac-a9fb0ecccf3d` | JSON, geoJSON; shapefile | Unita geologiche 4,385 polygons; Faglie 1,250 lines | All Lombardia, 1:250,000 (1990 map) | CC-BY 4.0, field "Vincoli di fruibilita" on the metadata page at `https://www.geoportale.regione.lombardia.it/metadati?...identifier=r_lombar%3Aa1cbcd90-f0dd-4af2-88ac-a9fb0ecccf3d` | `?f=json`, counts; metadata and download pages read in browser |
| CARG 1:10,000 symbol layers | Regione Lombardia | Lineaments, extraction sites, point and line forms from the CARG survey. No unit polygons in this service. | ArcGIS REST `https://www.cartografia.servizirl.it/arcgis5/rest/services/territorio/CARGSimbologia/MapServer` | JSON | 35 layers. Fratture lineamenti tettonici (10K) 3,256 lines; Aree Estrattive (10K) 793 points; Forme Puntuali (10K) 35,047 | 14 of 65 sheets have geology (field GEOLOGIA = SI) | CC-BY 4.0 on the CARG metadata page (id `r_lombar:27d18c14-54ed-46d7-962b-de1711d80246`) | `?f=json`, counts, sample of the sheet index layer |
| Basi geoambientali: litologia | Regione Lombardia | Lithology split into 27 layers by rock type, plus a copy of the 250k lithology | ArcGIS REST `https://www.cartografia.servizirl.it/arcgis2/rest/services/protciv/Geo_litogeo/MapServer` | JSON | e.g. gneiss 18,018 polygons; filladi e micascisti 20,600; calcari 16,112; rocce intrusive 4,496 | Alpine and pre-Alpine Lombardia. Scale not stated in the service. | Not checked for this service | `?f=json`, counts |
| Elementi strutturali | Regione Lombardia | Lineaments and faults | ArcGIS REST `https://www.cartografia.servizirl.it/arcgis2/rest/services/protciv/Geo_ele_strutturali/MapServer` | JSON | lineamenti strutturali 17,115 lines (faglia / sovrascorrimento / frattura principale; sicuro / presunto); giaciture 8,566 points; 250k faults 1,250 | Lombardia mountains | Not checked | `?f=json`, counts, distinct values |
| Miniera points | Regione Lombardia | Mine points, active or abandoned. No commodity. | ArcGIS REST `https://www.cartografia.servizirl.it/arcgis2/rest/services/protciv/Geo_antropica/MapServer/1` (and layer 2, mine or underground quarry entrances, 13 points) | JSON | 219 points: 210 "abbandonata", 9 "attiva" | Lombardia | Not checked | Count and attribute tally. **The query returned attributes but no geometry in my test.** Needs a recheck before use. |
| Catasto cave | Regione Lombardia | Quarry polygons | REST `https://www.cartografia.servizirl.it/expo/rest/services/gpt/sfruttamento/MapServer/2` | JSON | 441 polygons in this service (metadata says about 4,000 in the full database) | Lombardia | CC-BY 4.0 on metadata page id `r_lombar:c3967615-07dc-4dc2-9048-e0756084234c` | `?f=json`, count |
| DTM 5x5 (ed. 2015) | Regione Lombardia | DTM from topographic database plus lidar along rivers | Zips per province from the geoportal download page for id `r_lombar:dfc98d60-5f02-4a2b-8113-5ad24cc53a9c`; image service `https://www.cartografia.servizirl.it/arcgis2/rest/services/BaseMap/DTM5_RL_img/ImageServer` (listed, not queried) | zip | First page of the list: BERGAMO 429 MB, BRESCIA 716 MB, COMO 184 MB, CREMONA 260 MB, LECCO 122 MB | All Lombardia, 5 m | CC-BY 4.0 on the metadata page | Download page read in browser; sizes are as printed on the page |

Lombardia catalogue: I fetched the full catalogue list (xls, 408,576 bytes, 282 vector records) from the geoportal search page. It has no entry for mines with commodity, geochemistry or geophysics. `dati.lombardia.it` search: "miniere" 0, "siti minerari" 0, "geochimica" 0; "cave" 13 (quarry lists, CC0).

#### 2.4 Liguria

| Name | Provider | What | Access and exact URL | Format | Size / count | Coverage, scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| Punti di campionamento Atlante Geochimico (layer "Stream Sediments") | Regione Liguria | Stream sediment samples, about 60 elements including `oro`, `argento`, `arsenico`, `antimonio`, `rame` | WFS 2.0.0 `https://geoservizi.regione.liguria.it/geoserver/ows`, typeName `M1696:L4584` | GML, GeoJSON | 1,115 points; `oro` not null in 1,024 | All Liguria, nominal 1:25,000 | CC BY 4.0, in `https://srvcarto.regione.liguria.it/geoservices/REST/metadata/scheda_xml/1696` | hits; DescribeFeatureType; sample records; fetched the `oro` column only (174 kB) |
| Atlante Geochimico Appoggio Vettoriale | Regione Liguria | Second sample set (major oxides, As, Sb, Cu, Hg, Pb, Zn and others; no gold field) plus model grid | Same WFS, `M2037:L7705` (points), `M2037:L7650` (grid) | GML, GeoJSON | 1,862 points; 135,305 grid cells | All Liguria | CC BY 4.0, in `.../scheda_xml/2037` | hits; DescribeFeatureType; one sample record |
| Litologia | Regione Liguria, Universita di Genova | Harmonised lithology built from CARG and regional geological sheets | Same WFS, `M1907:L6263` | GML, GeoJSON | 21,895 polygons | All Liguria, 1:50,000 nominal (sources 1:25,000 to 1:50,000) | CC BY 4.0, in `.../scheda_xml/1907` | hits; DescribeFeatureType; 3 sample records |
| Piano attivita estrattive 2008 | Regione Liguria | Quarries. No metal mines. | Same WFS, `M1212:L3073` to `L3076` | GML | Not counted | Liguria, 1:25,000 | CC BY 4.0, in `.../scheda_xml/1212` | Listed in GetCapabilities; metadata read |
| DTM Liguria ed. 2023 | Regione Liguria | 5 m DTM from the topographic database | WCS `https://geoservizi.regione.liguria.it/geoserver/M2056/wcs?version=1.1.1&request=getcapabilities` (URL from metadata, not requested) ; download page `https://srvcarto.regione.liguria.it/geoservices/apps/viewer/pages/apps/download/index.html?id=2056` | raster | Not sized | All Liguria, 5 m | CC BY 4.0, in `.../scheda_xml/2056` | Metadata XML 200; download page 200 |

Liguria WFS GetCapabilities is 7.2 MB and lists 6,585 feature types named `M<map>:L<layer>`. I found no vector regional geological map (unit polygons with faults) in it. The regional geological sheets in the catalogue that I saw are scans. I found no layer of mines with a commodity field.

Warning on the gold values: `oro` is stored as text. Of 1,115 values, 730 parsed as numbers and 385 did not (91 are null, the rest are probably "less than" values). Parsed values run from 0.0002 to 336, median 0.009, 90th percentile 8.0. This looks like two unit systems mixed in one column (ppm and ppb). It must be cleaned before use.

#### 2.5 Trentino (Provincia autonoma di Trento)

| Name | Provider | What | Access and exact URL | Format | Size / count | Coverage, scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| Carta Geologica: Substrato | PAT, Servizio Geologico | Bedrock unit polygons | Direct zip `https://siatservices.provincia.tn.it/idt/vector/p_TN_5d2495a7-6747-42e4-b898-9d10231f4042.zip` | shapefile | zip 106,540,786 bytes; shp 178 MB; about 121,443 polygons (derived from .shx size) | All Trentino, 1:10,000 | CC BY 4.0 (useLimitation in metadata record `p_TN:5d2495a7-6747-42e4-b898-9d10231f4042` at `https://siat.provincia.tn.it/geonetwork/srv/api/records/`) | HEAD 200; range request for the zip directory; metadata XML. Fields not seen. |
| Carta Geologica: Faglie | PAT | Fault lines | `https://siatservices.provincia.tn.it/idt/vector/p_TN_987567d1-f150-447a-b8d8-46043cd20ae2.zip` | shapefile | zip 5,113,712 bytes; about 68,855 lines (derived from .shx size) | All Trentino, 1:10,000 | Not read for this record | HEAD 200; zip directory read |
| Carta Geologica: Limiti, Depositi Quaternari | PAT | Contacts; Quaternary cover | `.../p_TN_88268514-1972-45cc-9c74-c637f31e247a.zip` (112,210,993 bytes) ; `.../p_TN_3f2b086a-33f7-43bc-afe7-ef101383e42e.zip` (77,695,578 bytes) | shapefile | as listed | All Trentino, 1:10,000 | Not read | HEAD 200 |
| Carta Geologica: Risorse e Prospezioni | PAT | Mine and quarry points from the geological map | `.../p_TN_f33bd8b5-1d7c-498e-9b7a-dfd7906c2ddb.zip` | shapefile | 86,451 bytes; 226 points: 93 "Miniera inattiva", 4 "Miniera attiva", 73 "Cava inattiva", 48 "Cava attiva", 8 other | All Trentino | Not read | Downloaded (86 kB) and read the .dbf. No commodity field. |
| Area miniere dismesse | PAT, Servizio Minerario | Old mining concession areas with commodity | `.../p_TN_3e467f02-a4e0-4a0a-be97-02b898f7c515.zip` | shapefile | 10,834 bytes; 25 polygons | All Trentino | Not read | Downloaded and read the .dbf. Field `SOSTANZA_M`: Barite 8, Pirite 2, Dolomite 2, Fluorite 2, and Pb, Zn, Cu, Fe types. **Gold: 0.** |
| Concessioni minerarie vigenti | PAT | Current concessions | `.../p_TN_501f35c4-7db0-4924-a8aa-b85795ae3cb9.zip` | shapefile, gpkg | 99,273 bytes; 24 polygons | All Trentino | Not read | Read .dbf: 22 mineral water, 1 dolomite, 1 feldspar. Gold: 0. |
| Carta Geologica: Elementi Strutturali | PAT | Fold axial traces | `.../p_TN_c01b99a0-ebf1-46f3-b9e2-396a13d2e580.zip` | shapefile | 115,962 bytes; 295 lines | All Trentino | Not read | Downloaded and read the .dbf |
| LiDAR DTM PAT 2014/2018, 5 m mosaic | PAT | Lidar DTM | Folder `https://siatservices.provincia.tn.it/stemdata/2014_lidar_dtm5m_tif/` | GeoTIFF | Not sized | All Trentino, 5 m (10 m also listed) | Not read | Folder URL returns 200 after redirect. Listing not read. |

The Trentino catalogue lists 16 "Carta Geologica" layers in total (also Sintemi, Foliazioni, Giaciture, DGPV and others). Search for "geochimica" and "gravimetria" gave 0 hits. The provincial WFS at `https://siat.provincia.tn.it/geoserver/ows` has 68 feature types and none is geology, so geology is direct file only.

#### 2.6 Alto Adige / Suedtirol (Provincia autonoma di Bolzano)

| Name | Provider | What | Access and exact URL | Format | Size / count | Coverage, scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| Carta geologica CARG | Provincia di Bolzano, Ufficio Geologia | Detailed and aggregated units, boundaries, structural data | WFS 2.0.0 `https://geoservices1.civis.bz.it/geoserver/p_bz-GeologicalMap/ows` | GML, GeoJSON | GeologicalUnits-Detailed 66,133 polygons; GeologicalUnits-Aggregated 35,048; boundaries (detailed) 173,583 lines; StructuralElements 3,308; PunctualInformations 237 | 13 of 26 sheets are online (SurveyStatus layer). Survey scale 1:10,000. | CC0 ("Creative Commons CCZero" on `https://data.civis.bz.it`, dataset `servizi-ogc-p_bz-carta-geologica-carg`) | GetCapabilities 200 (13 types); hits; DescribeFeatureType; tallies |
| Geology overview | Provincia di Bolzano | Main units and main faults | WFS `https://geoservices1.civis.bz.it/geoserver/p_bz-Geology/ows` | GML, GeoJSON | GeologicalUnitsOverview 249 polygons; FaultsOverview 497 lines; Boreholes 5,517 points | Whole province, overview scale | CC0 (dataset `servizi-ogc-p_bz-geologia`) | hits; DescribeFeatureType |
| INSPIRE Mines | Provincia di Bolzano | "Mines" in the INSPIRE sense | WFS `https://geoservices8.civis.bz.it/geoserver/p_bz-Inspire/ows`, typeName `p_bz-Inspire:MR.Mine` | GML, GeoJSON | 118 points, all "operating": aggregate 61, porphyry 26, hornfels 19, eluvialPlacer 6, pegmatite 6 | Whole province | CC0 (dataset `inspire-miniere-mines`) | Fetched all 118 (33 kB). These are working quarries. **Gold: 0.** |
| Mine points in the CARG map | Provincia di Bolzano | Point symbols | `p_bz-GeologicalMap:PunctualInformations` | GML, GeoJSON | 29 "miniera inattiva" among 237 points | CARG sheets online | CC0 | Tally of `RLE_TESTO_I`. No commodity field. |
| DTM 2.5 m | Provincia di Bolzano | Lidar DTM and slope | WCS `https://geoservices9.civis.bz.it/geoserver/ows?service=WCS&version=2.0.1&request=GetCapabilities` (URL from the open data portal, not requested) | raster | Not sized | Whole province, 2.5 m | CC0 | Portal record only |

#### 2.7 Veneto

| Name | Provider | What | Access and exact URL | Format | Size / count | Coverage, scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| Litologia regionale | Regione del Veneto | Lithology with permeability class | WFS 2.0.0 `https://idt2-geoserver.regione.veneto.it/geoserver/ows`, typeName `rv:c0501031_litologiareg_` | GML, GeoJSON | 5,048 polygons | All Veneto. Scale not stated in the service. | IODL 2.0 is the portal default; each dataset's own licence is in its metadata sheet, which I did not read. Terms: `https://idt2.regione.veneto.it/condizioni_utilizzo_geoportale/` | GetCapabilities 200 (1,075 types); hits; 2 sample records |
| Miniere 2020 and Cantieri minerari | Regione del Veneto | Active mining concessions and sites | Same WFS, `rv:miniere_2020`, `rv:miniere_cantieri_2020` | GML, GeoJSON | 5 polygons; 7 sites | All Veneto | As above | hits; sample: caolino, marna da cemento, sali magnesiaci. **Gold: 0.** |
| Quarries | Regione del Veneto | Active, closed and exhausted quarries | Same WFS, `rv:cave_attive_ott_2025`, `rv:cave_cessate_ott_2025`, `rv:cave_estinte_ott_2025` | GML | Not counted | All Veneto | As above | Listed in GetCapabilities |
| Lidar 5 m index | Regione del Veneto | Tile index of the 5 m lidar DTM | Same WFS, `rv:c0101071_lidar5m` | GML | 4,729 tiles | Veneto | As above | hits; one sample record. DTM files themselves not located. |

I found no fault layer and no detailed geological map in the Veneto WFS list.

#### 2.8 Friuli Venezia Giulia

| Name | Provider | What | Access and exact URL | Format | Size / count | Coverage, scale | Licence | How verified |
|---|---|---|---|---|---|---|---|---|
| Carta geologica (CARTAGEO) | Regione FVG | Litho-chronological units, structural lines, dips | WFS 2.0.0 `https://serviziogc.regione.fvg.it/geoserver/ows`, typeNames `GEOLOGIA:CARTAGEO_UNITALITOCRON`, `GEOLOGIA:CARTAGEO_LINEESTRUTT`, `GEOLOGIA:CARTAGEO_GIACITURE` | GML, GeoJSON | 1,788 polygons; 2,278 lines; 907 points | All FVG. Scale not stated in the service. | IODL 2.0 is the regional standard, stated at `https://irdat.regione.fvg.it/consultatore-dati-ambientali-territoriali/home?language=it` | GetCapabilities 200 (1,145 types); hits; DescribeFeatureType |
| Faults and lithology (CAR_GEO views) | Regione FVG | Second fault and lithology set | Same WFS, `IRDAT:V_FAGLIA`, `IRDAT:V_LITOLOGIA_STRU` | GML | 1,930 lines; 1,729 polygons | All FVG | As above | hits; DescribeFeatureType |
| Miniere | Regione FVG | Historic mines with a text description of the commodity | Same WFS, `IRDAT:CARTAGEO_MINIERE` | GML, GeoJSON | 17 points | All FVG | As above | Fetched all 17: coal 9, copper 2, iron 2, lead-zinc 1, lead-fluorite 1, barite-fluorite 1, iron-manganese 1. **Gold: 0.** |
| Quarries | Regione FVG | Quarry points | Same WFS, `IRDAT:CARTAGEO_CAVE` | GML | 82 points | All FVG | As above | hits |

### 3. Service details

#### ArcGIS REST

| Service | Layer ids of interest | Key fields | Max records | Paging | CRS |
|---|---|---|---|---|---|
| ARPA Piemonte `.../ags/rest/services/geologia/Geo_Piemonte_250k/MapServer` | 3 Faglie e sovrascorrimenti in sottosuolo (81); 4 Contatti tettonici e faglie (1,921); 5 Contatti stratigrafici (791); 6 Quaternario (2,386); 7 Substrato (5,530) | Units: SIGLA, LITHO_UNIT, DOMAIN, DESCRIPT, AGE, LITHOLOGY, PALEOGEO, METAMORF, GEOL_UNIT1..4, LITHO_CODE. Lines: TIPO, GEOSTR_TY, FEATUR_TY1, FEATUR_TY2, NAME, GEO_EV, GEO_EV_AGE | 2000 | supportsPagination true | 3857 |
| ARPA Piemonte `.../Carta_LitologicoGiacimentologica/MapServer` | 0 (8,881) | LITO_ORNAM, INERTI, ARGILLE, CEMENTI, CALCI_GESS, MARMI, SABBIE, COD, DESC__EST, DESC__SINT | 2000 | true | 32632 |
| ARPA Piemonte `.../server/rest/services/geologia/Mappatura_dell_amianto_in_natura/MapServer` | 1 Permessi di ricerca (153); 3 Litologia 1:25.000 (10,212); 4 Litologia 1:50.000 (4,125); 5 Litologia regionale (4,948) | Permits: localita, minerali, anno_richi, anno_vigen, presenza. Lithology: litologia, poma, cod | 2000 | true | 3857 |
| Lombardia `.../expo/rest/services/gpt/cartageo_250/MapServer` | 0 Faglie (1,250); 1 Unita geologiche (4,385) | Units: COD, CODICE, PERIODO, DESCRIZION, LITOLOGIA. Faults: COD, DESCRIZION | 1000 | true | 3003 |
| Lombardia `.../arcgis5/rest/services/territorio/CARGSimbologia/MapServer` | 1 sheet index (65); 8 Aree Estrattive 10K (793); 12 Forme Puntuali 10K (35,047); 16 Fratture lineamenti tettonici 10K (3,256); odd ids are the 25K versions | LYR, SCALA, CODRESA, TIPO, FOGLIO, LEGENDA_10, LEGENDA_25; lineaments also IMMERSIONE, INCLINAZIONE, DIREZIONE | 2000 | true | 32632 |
| Lombardia `.../arcgis2/rest/services/protciv/Geo_ele_strutturali/MapServer` | 0 giaciture (8,566); 4 lineamenti strutturali (17,115); 5 faglie 250k (1,250) | DTIPO_EL, DTIPO_FAGLIA | 1000 | true | 32632 |
| Lombardia `.../arcgis2/rest/services/protciv/Geo_litogeo/MapServer` | 0 to 20 lithology classes; 26 carta geologica 250k litologia (4,385) | DTIPO_EL, DTIPO_AFFIOR and one class field per layer | 1000 | true | 32632 |
| Lombardia `.../arcgis2/rest/services/protciv/Geo_antropica/MapServer` | 1 miniera (219); 2 imbocco di miniera (13); 4 cave e discariche (732) | DTIPO_EL, DTIPO_ATTIV | 1000 | true | 32632 |

All of these list JSON, geoJSON and PBF as query formats. The `protciv` services expose only a few attribute fields and gave no geometry in my mine-point test.

#### WFS

| Service | Version tested | Layer names | Default count limit | Paging | Default CRS |
|---|---|---|---|---|---|
| Valle d'Aosta `https://servizisct.regione.vda.it/ows/public/CartaGeologicaContinua` (QGIS Server) | 1.1.0 | See list below | Not stated | `MAXFEATURES` plus `STARTINDEX` worked. Server is slow and unstable: one request timed out at 120 s and one failed to connect; retries worked in 4 s. | EPSG:23032 (ED50 UTM 32N); also 4326, 3857 |
| Liguria `https://geoservizi.regione.liguria.it/geoserver/ows` | 2.0.0 | `M1696:L4584`, `M2037:L7705`, `M2037:L7650`, `M1907:L6263` | 20,000 | `count` plus `startIndex` worked | EPSG:3003 |
| Bolzano `https://geoservices1.civis.bz.it/geoserver/p_bz-GeologicalMap/ows` and `.../p_bz-Geology/ows`, `https://geoservices8.civis.bz.it/geoserver/p_bz-Inspire/ows` | 2.0.0 | See section 2.6 | 110,000 | `count` plus `startIndex` worked | EPSG:25832 |
| Veneto `https://idt2-geoserver.regione.veneto.it/geoserver/ows` | 2.0.0 | `rv:c0501031_litologiareg_`, `rv:miniere_2020`, `rv:miniere_cantieri_2020` | 3,000,000 | Declared (ImplementsResultPaging); not tested | EPSG:3003 |
| FVG `https://serviziogc.regione.fvg.it/geoserver/ows` | 2.0.0 | `GEOLOGIA:CARTAGEO_*`, `IRDAT:CARTAGEO_MINIERE`, `IRDAT:V_FAGLIA` | 1,000,000 | Declared; not tested | EPSG:3004 (seen on the mines layer) |

Valle d'Aosta WFS layers (typeName prefix `Carta_Geologica_Continua__`):

| typeName suffix | Count | Fields |
|---|---|---|
| `Unita_geologiche_cartografabili_poligonali-2018-2025_` | 86,645 | cod2016, codice, codleg, codorig, fo, id_pt, lab2016, label, uni, vda_0 to vda_5 |
| `Unita_geologiche_cartografabili_poligonali-2018_` | 6,408 | scala, codorig, vda_0 to vda_5, uni, codice, label, id_pt, codleg |
| `Unita_geologiche_cartografabili_poligonali-2015-no_continuum_` | 4,201 | as above plus simbolo |
| `Unita_geologiche_cartografabili_lineari-2018-2025_` | 194,899 | id_pl, fo, vda_l1, vda_l2, tipo, codleg |
| `Unita_geologiche_cartografabili_lineari-2018_` | 16,081 | id_pl, vda_l1, vda_l2, tipo, aff_ori, st_3_ori, cod_ori, leg_ori, codleg |
| `Faglie_e_sovrascorrimenti_2010_` | 2,611 | not returned by DescribeFeatureType; legend classes: major fault / main thrust, exposed / not exposed |
| `Risorse_e_prospezioni_2015_` | 519 | codleg, simbolo |
| `Punti_di_osservazioni_geologiche_2015-2025_` | 8,784 | simbolo, inclina, immersio, direzio, azimut, codleg |
| `Aree_rilevamento_scala_1-10_000` | 3 | anno |

`Risorse_e_prospezioni` codes, from the service legend (GetLegendGraphic as JSON): 0900 spring 370; 0920 borehole 50; **0941 miniera inattiva 36**; 0931 inactive quarry 31; 0930 active quarry 16; 0901, 0902, 0910, 0912 water points 16. No commodity.

The `vda_0` to `vda_5` and `codleg` codes are legend keys. The legend files are `https://mappe.partout.it/Data/Geologia/Carte/wms/Legenda10K.pdf`, `Legenda25K.pdf`, `Legenda100K.pdf` (linked from `https://geologiavda.partout.it/serviziWMS`; not opened).

### 4. Not verified or blocked

- **Valle d'Aosta vector geology packages** (1:10,000, 1:25,000, 1:100,000 shapefiles, PS-InSAR). Manual: needs login. The portal `https://geologiavda.partout.it/download_dati` needs a registration form and credentials. The open WFS above covers the same map.
- **Valle d'Aosta "Repertorio cartografico" downloads.** Manual: needs login (registration plus SPID through SCT-Outil).
- **Valle d'Aosta "Parco minerario"** (old mines restored for visitors) and quarries. WMS pictures only: `https://servizisct.regione.vda.it/ows/public/Inerti`. Its WFS GetCapabilities returns 200 but lists no feature types.
- **Valle d'Aosta raster geology zips.** Size checked only. Contents not opened.
- **Valle d'Aosta DTM tiles.** Download app reached; no tile fetched, so format and size are unknown.
- **Piemonte regional mine or mineral occurrence inventory.** Not found in the regional catalogue or in the three ARPA ArcGIS servers. I cannot say it does not exist offline.
- **Piemonte CARG 1:50,000 vector.** `geologia/Fogli_CARG_50000` is listed as a MapServer; not described. May be an index or picture only.
- **Piemonte microzonation, quarry (BDAE / PRAE) layers.** WMS only in the catalogue (`https://geoservices.csi.it/ms/wms/pcav/rp-01/bdaewms/wms_prae`).
- **Lombardia CARG 1:10,000 unit polygons.** Metadata says shapefiles per sheet are available under "Documenti allegati" in the CARG viewer. The file folder `https://www.cartografia.regione.lombardia.it/metadata/carg/` returned 503. No vector unit service found.
- **Lombardia "Banca dati geologica sottosuolo"** (boreholes with stratigraphy, csv and json). Metadata read; download not located; licence line not captured.
- **Lombardia mine points geometry.** Attributes returned, geometry missing in my test.
- **Liguria regional geological map as vector.** Not found. Catalogue search endpoint only returns the first 10 of 718 maps and ignores the search word, so I could not list the whole catalogue.
- **Liguria gold units.** Column mixes scales; not resolved.
- **Trentino Substrato and Faglie attribute fields.** Zips are 107 MB and 5.1 MB; not downloaded. Counts are derived from the .shx file size in the zip directory.
- **Trentino licences** for layers other than Substrato. Not read one by one.
- **Veneto per-dataset licences, a Veneto fault layer, Veneto geological map at 1:10,000 to 1:50,000, ARPAV soil metal data.** Not found or not checked. The CSW at `https://idt2.regione.veneto.it/geoportal/csw` rejected my CQL query ("CQL_TEXT is not supported").
- **Veneto and FVG DTM files.** Only the Veneto lidar tile index was reached.
- **FVG scale of the geological map.** Not stated in the service; IRDAT metadata not read.
- **Bolzano and Liguria WCS endpoints.** URLs come from metadata; not requested.
- **Airborne geophysics (magnetics, radiometrics, gravity).** Searched "geofisica", "gravimetria", "magnet" in the Piemonte and Trentino catalogues and in the layer lists of Lombardia, Liguria, Veneto and FVG. Nothing found. This is a result of absence in what I searched, not proof that none exists.
- The gstack browser returned HTTP 500 on `https://geoportale.regione.vda.it/` while plain HTTP GET returned 200. I used plain GET for that site.

### 5. What this means for an Italy gold model

#### Which Australian layer each dataset can replace

| Yilgarn layer | Northern Italy replacement | Notes |
|---|---|---|
| Geological map: rock units | Valle d'Aosta WFS units (1:10,000 to 1:100,000); Piemonte GeoPiemonte 250k; Lombardia 250k plus lithology classes; Liguria Litologia 50k; Trentino Substrato 10k; Bolzano CARG 10k; Veneto and FVG lithology | Each region has its own legend. A common rock-class table is needed before a single model can use them together. For an all-Italy model the national map is the base; these are detail layers for district models. |
| Faults | Piemonte layer 4 (1,921 lines); Valle d'Aosta faults (2,611); Lombardia lineamenti (17,115) and 250k faults (1,250); Trentino Faglie (about 68,855); Bolzano FaultsOverview (497) and CARG boundaries; FVG (2,278 and 1,930) | Liguria and Veneto: no fault layer found. |
| Contacts | Piemonte layer 5; Valle d'Aosta "lineari" layers; Trentino Limiti; Bolzano boundaries | Can also be derived from unit polygons. |
| Magnetics, gravity | Nothing regional | Must come from national or global grids. |
| Regolith | Quaternary layers: Piemonte layer 6, Trentino Depositi Quaternari, Lombardia "deposito" and "alluvionale" | Useful to mask cover and to map alluvial gold ground on the Po plain. |
| Gold mine and occurrence register (labels) | **Nothing regional.** | Mine points without commodity: Valle d'Aosta 36, Lombardia 219, Trentino 97, Bolzano 29. With commodity and zero gold: Trentino 25, Bolzano 118, Veneto 5, FVG 17. |
| Drilling | Piemonte and Bolzano borehole sets, Lombardia subsurface database | Engineering and water boreholes. No assays. Not a substitute for exploration drilling. |
| Surface geochemistry | Liguria stream sediments with gold (1,115) and the second set with As, Sb, Cu, Hg (1,862) | Liguria only. Piemonte has Cr, Ni, Co, V background areas for the plain, which do not help for gold. |
| Topography | 5 m DTM in Piemonte, Lombardia, Liguria, Trentino, Veneto; 2.5 m in Bolzano; lidar in Valle d'Aosta | Far better than what the Yilgarn model used. Sizes are large (Lombardia alone is several GB). |

#### What is missing

1. Gold labels. This is the main gap. The regional mine points in Valle d'Aosta and Lombardia can only be used if each point is matched to a named gold mine from another source.
2. Any geophysics.
3. Geochemistry outside Liguria.
4. Detailed vector geology for Piemonte, the region that holds most of the Monte Rosa gold belt. Only 1:250,000 is open.
5. A common legend across regions.

#### Ranked list: which regions can support a district-scale model

Ranking is by open vector geology plus mine or gold information, for gold specifically.

1. **Valle d'Aosta.** Best case. Open WFS geology down to 1:10,000 with 86,645 unit polygons, 2,611 faults and thrusts, 8,784 structural points, 36 inactive mine points, lidar DTM. It covers Val d'Ayas on the south side of Monte Rosa. Weak points: mine points have no commodity, the licence of the WFS is not stated, the server is slow.
2. **Piemonte.** The key gold ground, but only 1:250,000 geology (5,530 bedrock polygons, 1,921 faults), CC BY 4.0, plus a 5 m DTM. No mine layer at all. Good enough for a regional model at 500 m cells. Too coarse for vein-scale work. Labels must come from outside.
3. **Lombardia.** Full 1:250,000 cover, 17,115 lineaments, lithology classes, CARG detail on 14 of 65 sheets, 219 mine points (no commodity, geometry to recheck), 5 m DTM, CC-BY 4.0. Workable once the mine points are matched to commodities.
4. **Liguria.** The only region with gold geochemistry. Lithology at 1:50,000. No faults, no mine labels found. Good as a geochemistry test case, weak for a label-driven model.
5. **Trentino.** Excellent geology (1:10,000, about 121,000 polygons, about 69,000 fault lines) and a mine list with commodities, but none is gold. Not a gold district on this evidence. Useful as negative ground.
6. **Alto Adige.** Excellent CARG geology on half the province, CC0. No gold in any layer. Same role as Trentino.
7. **Veneto.** Lithology only, no faults found, 5 industrial mineral mines.
8. **Friuli Venezia Giulia.** Coarse geology with faults, 17 mines, none gold.

Bottom line: a district-scale model is possible for Valle d'Aosta now, and for Piemonte and Lombardia at coarser detail, **only if gold labels are supplied from a national or literature source**. The Po plain river gold has no regional dataset at all.

---

## Italy gold data: regional geoportals of central and southern Italy and the islands

Label: `regions_south`. Probed on 2026-12-30. Research and checks only. No bulk download was done.
Probe output is in `D:/earthmine_data/scratch/italy_probe/regions_south/`.

### Summary

- **Sardegna** is the best region. The whole island has a 1:25,000 vector geological map (60,171 polygons, 10,951 classed fault and thrust lines, 33,763 structural points) on an open WFS and as zip files, under CC BY 4.0. A 10 m DTM covers the island (62 zip tiles). The map text names epithermal alteration in two volcanic units. **But the regional portal has no mine or occurrence layer with a commodity field.** Gold count from regional layers: 0. Gold labels must come from a national source.
- **Toscana** has the finest geology (1:10,000 database, one 290 MB file, CC BY) and the only regional mine inventory with commodity fields. Gold is rare in it: **2 gold sites out of 200 described mine sites** (449 points). Antimony (28 sites) and mercury (29 sites) are well covered. The regional WFS is broken on the server side; data must come from the direct files.
- **Lazio** has a 1:25,000 vector geological map (16,665 polygons), 6,805 tectonic lines, 1,231 springs with temperature, 59 gas vents and 8 geothermal permits on an open WFS. No mine or occurrence inventory is published as vector data.
- **Calabria** has a 1:25,000 vector geology file (59,419 polygons, 1959 survey). It has polygons only: no faults, no projection file, no mines.
- **Emilia-Romagna, Marche, Umbria** have good open 1:10,000 geology. None has gold records.
- **Sicilia and Campania** publish no regional vector geology. Sicilia has a 2 m DTM service and a quarry register. Campania has CARG sheets as PDF only.
- Regional geochemistry for gold: none found in any of these portals. Regional hydrothermal alteration layers: none as a separate layer.

### Verified datasets

Counts are from the server on the probe date. "hits" means a WFS `resultType=hits` request. "HEAD" means an HTTP HEAD request for file size.

#### Sardegna (Regione Autonoma della Sardegna, Sardegna Geoportale)

Service: GeoServer WFS 2.0.0 `https://webgis.regione.sardegna.it/geoserver/ows` (same list on `webgis2.regione.sardegna.it`). GetCapabilities returned HTTP 200, 495,552 bytes, 366 feature types. Fees NONE, AccessConstraints NONE. Default count 1,000,000. Paging works (`count` + `startIndex` + `sortBy` tested). Output formats tested: GeoJSON, CSV. `cql_filter` works. CRS EPSG:3003 unless noted.

| Name | What it is | Access and URL | Format | Size / count | Scale | How verified |
|---|---|---|---|---|---|---|
| Carta geologica - Elementi areali (`dbu:geologiaareali`) | Rock unit polygons | WFS layer; or `https://webgis.regione.sardegna.it/scaricocartografiaETL/cartaGeologica/geologiaAreali.zip` | WFS / shapefile zip | 60,171 polygons; zip 78,569,381 bytes | 1:25,000, whole island | hits + 3 sample records + HEAD 200 |
| Carta geologica - Elementi lineari (`dbu:geologialineari`) | Faults and thrusts | WFS; or `.../cartaGeologica/geologiaLineari.zip` | WFS / shapefile zip | 10,951 lines; zip 2,271,264 bytes | 1:25,000 | hits + full attribute pull (531 KB CSV) + HEAD 200 |
| Carta geologica - Elementi puntuali (`dbu:geologiapuntuali`) | Bedding, foliation, fold axes | WFS; or `.../cartaGeologica/geologiaPuntuali.zip` | WFS / shapefile zip | 33,763 points; zip 950,056 bytes | 1:25,000 | hits + attribute pull + HEAD 200 |
| Carta Litologica 1:25000 (`dbu:carta_litologica2019`) | Lithology classes | WFS | WFS | 47,780 polygons | 1:25,000 | hits + samples |
| PPR06 - Aree minerarie dismesse (`dbu:areeminerariedismesse`) | Abandoned mine areas | WFS; zip `https://webgis.regione.sardegna.it/scaricocartografiaETL/ppr/areeMinerarieDismesse.zip` (link from metadata, not requested) | WFS | 155 polygons | regional plan 2006 | hits + all 155 names read |
| DBGT10K Area Estrattiva (`dbu:dbgt_10k_22_v05_10_area_estrattiva`) | Quarry and mine footprints, EPSG:7791 | WFS | WFS | 615 polygons: 451 cava, 159 miniera, 5 altro | 1:10,000 | hits + attribute pull |
| PPR06 - Aree estrattive (`dbu:componentiinsediativo_b`) | Extraction areas | WFS | WFS | 13,386 polygons | regional plan | hits + samples |
| PPR06 - Aree della organizzazione mineraria | Mining district outlines | WFS | WFS | 16 polygons | regional plan | hits |
| DTM passo 10 m (index `dbu:QU50k_DTM10m`) | Elevation tiles | index on WFS; tiles `https://webgis.regione.sardegna.it/scaricocartografiaETL/modelliDigitali/DTM10m/<sheet>.zip` | zip per 1:50,000 sheet | 62 tiles; two HEADs: 2,990,770 and 17,789,309 bytes | 10 m, whole island | index count + 2 HEAD 200 |

Fields.
- `geologiaareali`: `idfeature, tipounitac, tipounit_1` (full unit description), `unitagerar, unitager_1` (parent unit), `siglaunita`, `eta`, `poligono_a, poligono_l`.
- `geologialineari`: `idfeature, simbcod, simbdesc, verso`. Values of `simbdesc`: Faglia Certa 3,080; Faglia Diretta Certa 2,642; Faglia Presunta 1,254; Faglia Diretta Presunta 1,107; Sovrascorrimento Secondario Certo 706; Sovrascorrimento Principale Certo 648; Faglia Inversa Certa 461; Faglia Trascorrente Sinistra Certa 396; Sovrascorrimento Secondario Presunto 228; Faglia Trascorrente Sinistra Presunta 162; Faglia Trascorrente Destra Certa 111; Faglia Trascorrente Destra Presunta 96; Sovrascorrimento Principale Presunto 33; Faglia Inversa Presunta 27.
- `geologiapuntuali`: `simbabbr, simbcod, simbdesc, immersione, direzione, inclinaz, rotgrafica`. All structural measurements. No mineral occurrence symbols.
- `areeminerariedismesse`: `nome, note` and empty legal fields. **No commodity field.** Names are mostly Sulcis-Iglesiente lead-zinc mines (Montevecchio, Monteponi, Masua, Ingurtosu, Funtana Raminosa, Baccu Locci, Su Suergiu). Furtei and Osilo are not in the name list.
- `dbgt_10k_22_v05_10_area_estrattiva`: `classid, tipo, nome, zone`. Commodity appears only inside some free-text names ("MINIERA DI BARITE", "MINIERA DI PIOMBO").

Alteration and veins in the geology text (counts of polygons whose `tipounit_1` contains the word, by `cql_filter` hits):
`idrotermal` 1,766 (1,675 are unit `fq`, hydrothermal quartz veins with barite, fluorite, sulphides); `mineralizz` 1,720; `epiterm` 40 (unit `OIA` Monte Olia 32, unit `EGI` Monte Enturgiu 8, both "alterazione epitermale da propilitica ad argillica"); `silicizz` 992 (mostly Palaeozoic carbonates, not epithermal); `argillific` 199; `aurifer` 0.
Density check near Furtei (20 km box): 1,193 polygons and 97 fault lines.

Licence: CC BY 4.0. Quote: "pubblicati con licenza Creative Commons CC BY 4.0". Page: `https://www.sardegnageoportale.it/documentazione/notelegali/`. Layer metadata also gives `https://creativecommons.org/licenses/by/4.0`.

#### Toscana (Regione Toscana, Geoscopio)

| Name | What it is | Access and URL | Format | Size / count | Scale | How verified |
|---|---|---|---|---|---|---|
| Database geologico regionale (Continuum geologico) | Rock units, contacts and faults, mine and quarry points, other resources | direct file `https://www502.regione.toscana.it/geoscopio/download/geologia/dbg/DBG_REGIONE_TOSCANA_NOVEMBRE_2018.7z` | 7z | 290,765,283 bytes | 1:10,000, whole region | HEAD 200; catalogue record `r_toscan:8c908a0d-bf9e-4657-8c1d-da64e64919aa`; content sampled through WMS GetFeatureInfo |
| Same, as WMS | Pictures plus attribute query | `https://www502.regione.toscana.it/geoscopio_qg/cgi-bin/qgis_mapserv?map=dbgeologico_rt.qgs` | WMS 1.3.0 (QGIS Server), GetFeatureInfo JSON | 21 queryable layers | 1:10,000 | GetCapabilities 200 (61,997 bytes) + GetFeatureInfo samples |
| Banca Dati Risorse Minerarie (BD_RIMI) | Mine sites with element lists, tunnels, pit edges, scanned reports | direct file `https://www502.regione.toscana.it/geoscopio/download/geologia/bd_rimi/BD_RIMI.zip` | zip (shapefiles + PDF + RAR) | 965,227,704 bytes; 31 members. `siti_minerari` 449 points; `Descrizione_Siti_Minerari` 200 rows | 1:10,000 | HEAD 200; zip directory read by HTTP range (13 KB); two DBF tables and the PRJ pulled by range (0.8 MB total) |
| Banca dati Sottosuolo e Risorsa Idrica (BDSRI) | Boreholes and water wells | `https://www502.regione.toscana.it/geoscopio/download/geologia/bd_sri/bdsri.zip` | zip | 26,305,794 bytes | regional | HEAD 200 only |
| Ex-Rimin archive index | 1:25,000 sheet index to scanned exploration reports | WMS `https://www502.regione.toscana.it/wmsraster/com.rt.wms.RTmap/wms?map=wmsgeologia`, layer `rt_geologia.dbg_risorse_minerarie` | WMS + GetFeatureInfo | 537 sheet polygons returned by one query; only field `sheet` | 1:25,000 | GetFeatureInfo text/plain |
| DTM 10 m and LiDAR DTM 1 m | Elevation | WMS `https://www502.regione.toscana.it/wmsraster/com.rt.wms.RTmap/wms?map=wmsmorfologia`, layers `rt_morfologia.iddtm.10m.rt`, `rt_morfologia.iddtm.1m.irs` | WMS picture only | not measured | 10 m and 1 m | service page read; file download not verified |

BD_RIMI detail (the only regional gold counts in this report).
- `siti_minerari.dbf`: fields `OBJECTID, codice, sezione, localita, tipo, stato`. 449 points, 200 unique `codice`. CRS Monte Mario Italy 1 (EPSG:3003).
- `Descrizione_Siti_Minerari.dbf`: fields `codice, giacitura, tessitura, processo_g, tipo, eta_minero, elementi_m, chimismo, ganga, Path, coltivazio`. 200 rows, one per `codice`.
- Element counts in `elementi_m` (sites): Fe 91, Cu 69, Pb 42, Mn 29, Hg 29, Zn 28, Sb 28, Ag 21, As 17, Ba 11, **Au 2**.
- The two gold sites: `MIN_019` Buca dell'Angina-Zulfello (Cu, Pb, Ag, Au, Ba, F) and `MIN_179` Serrabottini-Fenice Capanne-Accesa-P.Guardione (Zn, Pb, Ag, Cu, Sb, Au).
- Antimony sites include Cetine di Cotorniano, Tafone, Montauto-Manciano, Pereta, Frassine, Selvena.
- Other zip members: `gallerie` (tunnels), `scarpata_cava`, `Rapporti_Inediti.dbf`, `Stato_Arte.dbf`, `Inventario_siti_minerari_Regione_Toscana.pdf` (170 MB), `Attachment.rar` (699 MB), `Tavole.rar` (105 MB), `licenza_ccby_40.pdf`.

Geology database layers seen through GetFeatureInfo (field names are the WMS aliases).
- `rt_dbg.el_geol.unita_geologica_areale`: unit name, description, age, `Sigla unita' geologica`, also the 1:100,000 and 1:250,000 codes, parent unit, lithological unit.
- `rt_dbg.el_geol.limite_geologico`: `Affidabilita', Affiorante, Contorno unita geologica, Identificativo, Tipo limite`. Faults live here. Values seen: contatto stratigrafico, faglia diretta, contatto tettonico sottrattivo a basso angolo, sovrascorrimento.
- `rt_dbg.el_territ.cava_miniera_puntuale`: `Identificazione, Localita', Tipo, Mineralizzazione associata al tipo, tipo materiale estratto`. One region-wide GetFeatureInfo returned 2,352 points (645 KB): cava inattiva 1,493; cava attiva 420; saggio di cava 207; miniera inattiva 199; miniera attiva 3. 84 points carry a mineralisation tag: Sb 31, Hg 10, Cu 13, Zn 12, Pb 9, Fe 8. **Au 0.** The count may be capped by the server; treat it as a lower bound.
- `rt_dbg.el_territ.altra_risorsa`: 187 points returned: manifestazione di interesse minerario 86; pozzo per ricerca mineraria 73; emanazione gassosa ad alta temperatura 8; emissioni gassose (mofete) 6; emanazione gassosa fredda 5; pozzo per idrocarburi gassosi 9.

Licence: CC BY. Quote from the catalogue records: "liberamente accessibile e usabile con licenza CC BY". Source: `https://www502.regione.toscana.it/geonetwork/srv/ita/xml.metadata.get?uuid=r_toscan:69506fc1-d275-441f-af4d-d17aa310c4a4`. The BD_RIMI zip holds `licenza_ccby_40.pdf`, so version 4.0.
The LiDAR 1 m DTM is different: "licenza d'uso CC BY NC SA" (non-commercial). Page: `https://www502.regione.toscana.it/geoscopio/servizi/wms/MORFOLOGIA.htm`.

#### Lazio (Regione Lazio, Geoportale)

Service: GeoServer WFS `https://geoportale.regione.lazio.it/geoserver/ows`. GetCapabilities 200, 733,756 bytes, 251 feature types. Default count 1,000,000. Paging works (`startIndex` tested). GeoJSON, CSV and zipped shapefile outputs are listed.

| Layer | What it is | Count | CRS | Fields |
|---|---|---|---|---|
| `geonode:carta_geologica_wgs84` | Carta Geologica 1:25.000 (2012, Roma Tre) | 16,665 polygons | EPSG:4326 | `litologia, codice_1, codice_2, classe_oro, amb_depos, codice_bib, età, unità, descriz_1, descriz_2` |
| `geonode:tettonica` | Faults and thrusts of the same map | 6,805 lines | EPSG:25833 | `tipologia2` (Faglia certa 2,508; Faglia probabile 1,033; Faglia diretta 722; Tettonica distensiva 597; sovrascorrimento 422; and others) |
| `geonode:carta_idrogeologica_lineamenti_tettonici` | Tectonic lines of the hydrogeological map | 5,267 lines | EPSG:25833 | `mapkey, codice, caratteriz` |
| `geonode:carta_idrogeologica_sorgenti_puntuali` | Springs | 1,231 points | EPSG:25833 | `q_media, quota, t_gc` (temperature), `tds, denomin, caratteriz` (e.g. MINERALE) |
| `geonode:carta_idrogeologica_manifestazioni_gassose` | Gas vents | 59 points | EPSG:25833 | ids only |
| `geonode:cig_concessioni_permessi` | Geothermal concessions and permits | 8 polygons | EPSG:25833 | `denom, titolare, tipo, status, superficie` |
| `geonode:cig_basi_geologiche` | Simplified geological bases for geothermal map | 7 polygons | EPSG:25833 | `tipo_unit, tipo_cod` |

Also listed and not sampled: Carta Geologico Tecnica layers (`cgt_*`), Carta delle Indagini points and lines (`ci_ind_pu`, `ci_ind_ln`), soil map 1:250,000.
Licence: the GeoNode API gives licence identifier "creativecommons" with no version. The ISO record for the geology map says "Nessun vincolo". Source: `https://geoportale.regione.lazio.it/api/v2/datasets/56`. Treat as CC BY, version not stated.
No mine or mineral occurrence layer is on the WFS. Gold count: none available.

#### Calabria (Regione Calabria, Geoportale)

| Name | What it is | Access and URL | Format | Size / count | How verified |
|---|---|---|---|---|---|
| Carta geologica 25k Casmez 1959 - DB Topografico | Vectorised 1959 Cassa per il Mezzogiorno geological map | direct file `https://cartografico.regione.calabria.it/download/SHP/carta_geologica_vettoriale_25k_casmez_1959.zip` | shapefile zip | 64,990,098 bytes; 59,419 polygons | HEAD 200; zip directory by range; DBF pulled by range (0.77 MB) |

Fields: `MSLINK, COD_Q` (sheet), `SPESSORE_M, SPESSORE_1, COD_LITOLO` (374 codes), `DESCRIZION` (181 texts, e.g. "Gneiss e scisti biotitici e granatiferi", "Scisti filladici", "Granito"). Polygons only. The zip has **no .prj file**, so the coordinate system is not stated. No fault layer. Text search of the table: "faglia" 0, "mineralizz" 0, "idroterm" 0, "filon" 300.
Other entries on the portal (read, not downloaded): raster 1959 sheets (GeoTiff), national 1:500,000 geology clipped to Calabria, ISPRA 1:100,000 lithology clipped, geosites, DTM 5x5 m from the 2007-2008 flight (tiles through a map index; page `https://geoportale.regione.calabria.it/dataset/modello-digitale-del-terreno-dtm-5x5`).
Licence: unclear for the vector file. Its catalogue record says "dato delle pubbliche amministrazioni" and other constraints "non identificati". The raster record says "licenza IODL2.0". The portal lists the shapefile as "Open Data". Source: `https://cartografico.regione.calabria.it/geoportal/opensearch?q=geologica&f=json`.
No mine or occurrence layer. Gold count: none available.

#### Sicilia (Regione Siciliana, SITR)

Service root: ArcGIS REST 10.91 `https://map.sitr.regione.sicilia.it/gis/rest/services` (HTTP 200). Folders include `cave`, `modelli_digitali`, `pai`, `tematismi`. No geology folder.

| Name | What it is | URL | Count | Notes |
|---|---|---|---|---|
| `cave/catasto_cave` MapServer | Quarry register (2015) | `https://map.sitr.regione.sicilia.it/gis/rest/services/cave/catasto_cave/MapServer` | layer 0: 377; layer 1: 377; layer 2: 51; layer 3: 51 polygons | maxRecordCount 1000; paging supported; fields `IDCAVA, DISTRETTO, PR, COMUNE, LOCALITA, MATERIALE, AUT_N, SCADE_IL`; CRS EPSG:3004. Quarries only, no metal mines |
| `cave/piano_cave` MapServer | Quarry plan areas (2023) | `.../cave/piano_cave/MapServer` | 5 layers, not counted | CRS EPSG:7792 |
| `modelli_digitali/mdt_2013` ImageServer | DTM | `https://map.sitr.regione.sicilia.it/gis/rest/services/modelli_digitali/mdt_2013/ImageServer` | 2 m pixels, F32, EPSG:25833, max export 15000 x 4100 px | also `mdt_2008`, `mdt_40m_it2000` |

Licence: CC BY 4.0. Quote: "rilasciati con licenza Attribuzione 4.0 Internazionale (CC BY 4.0)". Page: `https://www.sitr.regione.sicilia.it/licenza-duso/`.
No regional vector geological map, no mine inventory, no geochemistry found on SITR, ORBS or SIF service lists or on the download pages.

#### Campania (Regione Campania, SIT)

- Geology is published as CARG 1:50,000 sheets in PDF only (page `https://sit.regione.campania.it/geologia/cartografia-geologica`, HTTP 200).
- ArcGIS REST 11.4 roots answer: `https://geomaps.regione.campania.it/server/rest/services` and `.../federated/rest/services`. Folders Territorio, Ambiente, ISPRA, INGV, Rischi, AdB, PPR, ARPAC hold no geology, fault or mine services. `Hosted/CAVE_COMUNI` is a municipality layer (550 polygons) with a quarry flag `leg_cave`, not a mine inventory.
- Licence: CC BY 4.0. Quote: "licenza Creative Commons Attribuzione 4.0 Internazionale (CC BY 4.0)". Page: `https://sit.regione.campania.it/note-legali`.
- `sit2.regione.campania.it` does not resolve.

#### Emilia-Romagna (brief)

Service: WFS 2.0.0 `https://servizigis.regione.emilia-romagna.it/wfs/geologia10k` (HTTP 200, 13 feature types, EPSG:7791, default count 10,000, paging declared). Fees none.

| Layer | Count | Fields / values |
|---|---|---|
| `portale_geologia10k:Unita_geol_10k` | 22,588 polygons | `SIGLA, NOME, LEGENDA, GRUPPO, SIGLA_LITOTECNICA, LITOTECNICA, DOMINIO` |
| `portale_geologia10k:Limiti_unita_geol_10k` | 228,774 lines | `NOME` (contact and fault type) |
| `portale_geologia10k:Elementi_strutturali_10k` | 1,780 lines | fold axial traces only |
| `portale_geologia10k:Risorse_prospezioni_10k` | 1,402 points | cava inattiva 421; sorgente 295; cava attiva 278; sondaggio esplorativo 129; pozzo per ricerca mineraria 98; sorgente minerale 75; miniera inattiva 22; miniera attiva 4. No commodity field |
| `portale_geologia10k:Processi_geol_particolari_10k` | 499 polygons | e.g. "zona cataclastica o milonitica" |

A second WFS `.../wfs/geologia50k` is listed in the catalogue (not probed). DTM: ImageServer `https://servizigis.regione.emilia-romagna.it/arcgis/rest/services/public/Dtm5x5/ImageServer` (5 m, F32, EPSG:7791). Soil geochemistry exists only for the plain (Cr, Co, Cu, Ni, Pb, V, Zn at 1:250,000), no gold.
Licence: "CC BY 4.0 (Creative Commons - Attribuzione)", from the minERva catalogue API `https://datacatalog.regione.emilia-romagna.it/catalogCTA/api/3/action/package_search`.

#### Marche (brief)

- `https://giscartografia.regione.marche.it/Cartografia/CartaGeologica/DB_GEOLOGICA_MARCHE.zip`: HEAD 200, 85,059,390 bytes, 66 members, 461 MB unpacked. Shapefiles: `pol_geol`, `linee_geol`, `pieghe`, `punti di osservazione`, `processi geologici particolari`, `risorse`, geomorphology. CRS Monte Mario Italy 2 (EPSG:3004). Scale 1:10,000, whole region.
- `risorse.dbf` (pulled by range): 363 points, field `NOME_DEF`: Cava inattiva 212; Sorgente 111; Cava attiva 33; Sorgente minerale 7. No mines.
- Licence: "Licenza Creative Commons Attribuzione 4.0 Internazionale". Page: `https://www.regione.marche.it/Regione-Utile/Paesaggio-Territorio-Urbanistica/Cartografia/Repertorio/Cartageologicaregionale10000`.

#### Umbria (brief)

- `https://dati.regione.umbria.it/dataset/4f31cadf-fe58-492d-8c50-bc8669ee7703/resource/25f1bc36-584d-4cef-a619-e83840751e22/download/shape_umbria.zip`: HEAD 200, 56,259,015 bytes. Vector geology from 1:10,000 originals (catalogue text). Contents not listed: the server does not honour range requests.
- Also listed: Carta Geologico-Tecnica Regionale zip (not requested).
- Licence: "Creative Commons Attribuzione" (CKAN field, version not stated). Source: `https://dati.regione.umbria.it/api/3/action/package_search?q=geologica`.

### Not verified or blocked

- **Sardegna Geoportale web pages in the headless browser**: `https://www.sardegnageoportale.it/` returned a firewall page ("Web Page Blocked", HTTP 500). The same pages returned HTTP 200 to plain curl with its default identity, and that is how the licence and download pages were read. No header was changed.
- **Toscana WFS**: `https://www502.regione.toscana.it/wfsvector/com.rt.wfs.RTmap/wfs` redirects (302) to the site home. The MapServer WFS at `...wms?map=wmsgeologia` lists two types (`rt_geologia.bdig.point`, `.line`) but every GetFeature fails with a server PROJ error ("Cannot find proj.db"). The QGIS Server WFS for the geology database lists no feature types. So Toscana vector data is direct-file only.
- **Toscana 7z geology database**: size verified, file list not read (7z cannot be listed by range). Layer names come from the catalogue abstract.
- **Toscana DTM 10 m file download**: only the WMS layer was seen. The download path through the Cartoteca viewer was not tested.
- **Toscana geothermal and geochemistry**: catalogue searches for "geotermi" and "geochimic" returned 0 records.
- **Lazio "Aree con concessioni minerarie"** (`geonode:Concessioni_minerarie_miniere`): listed by the GeoNode API, but WFS answers "Feature type unknown". Not readable.
- **Lazio DTM**: only a document entry "DTM passo 5mt v. 2002/2003, formato DXF" was seen; not opened.
- **Calabria ArcGIS REST** `https://cartografico.regione.calabria.it/server/rest/services`: returns an error JSON about SSL configuration of the web adaptor. Not usable. The Calabria dataset page also returned HTTP 500 to the headless browser; curl got 200.
- **Calabria vector geology CRS**: no .prj in the zip.
- **Emilia-Romagna zip files** on `mappegis.regione.emilia-romagna.it/moka/ckan/geologia/...` (URLs from the catalogue): HEAD and range GET both returned 404 to curl. Use the WFS instead.
- **Umbria zip contents**: not listed (no range support; 56 MB is above the probe limit).
- **Sicilia regional geology**: nothing found. Not proof that none exists elsewhere (university or ISPRA sources are outside this topic).
- **Sardegna regional geochemistry (stream sediment surveys) and a mine register with commodities**: catalogue searches for "geochim" returned 0; mine searches returned only the layers above.
- **Regional hydrothermal alteration layers**: none found in any region.
- Several first-guess URLs returned 404 and were dropped (Toscana "geoscopio-wfs" page, an Emilia-Romagna web page, Sicilia opensearch).

### What this means for an Italy gold model

Replacement of Australian layers.

| Yilgarn layer | Sardegna | Toscana | Lazio | Calabria |
|---|---|---|---|---|
| Geological map, rock units | `geologiaareali` 1:25,000 | DB geologico 1:10,000 (7z) | `carta_geologica_wgs84` 1:25,000 | Casmez 1959 1:25,000 |
| Faults | `geologialineari`, 14 classes | `limite_geologico`, field `Tipo limite` | `tettonica`, `lineamenti_tettonici` | missing |
| Contacts | derive from polygons | `limite_geologico` | derive from polygons | derive from polygons |
| Structural measurements | `geologiapuntuali` | in 7z (not sampled) | none | none |
| Gold mines and occurrences (labels) | **missing** | BD_RIMI: 2 Au sites; 28 Sb, 29 Hg as proxies | **missing** | **missing** |
| Other mineral occurrences | 155 mine areas, 159 mine polygons, names only | 202 mine points, 86 "manifestazione di interesse minerario" | none | none |
| Drilling | none found | BDSRI zip; 73 "pozzo per ricerca mineraria" | Carta delle Indagini (not sampled) | none |
| Surface geochemistry | missing | missing | missing | missing |
| Regolith | lithology and permeability maps | landforms database (separate) | soil map 1:250,000 | none |
| Alteration | text in unit descriptions (OIA, EGI, fq veins) | none | springs with temperature, gas vents, geothermal permits | none |
| DEM | 10 m, 62 tiles | 10 m (WMS seen) | not verified | 5 m (index page seen) |
| Magnetics, gravity | not regional; national source needed | same | same | same |

What is missing everywhere.
- A regional gold label set. Only Toscana has commodity fields, and it holds 2 gold sites. A district model needs the national mine and occurrence database plus literature points for Furtei, Osilo and the other Sardinian epithermal prospects.
- Geochemistry with gold or pathfinders (As, Sb, Hg, Te) as point data.
- Mapped alteration. In Sardegna it can be approximated from unit text and from satellite data. Elsewhere it has to come from remote sensing.
- Geophysics. No regional portal here serves magnetics or gravity.

Practical notes.
- Coordinate systems differ by region: EPSG:3003 (Sardegna, Toscana), 4326 and 25833 (Lazio), 3004 (Marche, Sicilia quarries), 7791 (Emilia-Romagna, Sardegna DBGT), unknown (Calabria).
- Unit codes are regional. Each region needs its own lookup from unit code to rock class.
- All counts above came from live servers on one day. Recount at download time.

### Ranked list: which regions can support a district-scale model

1. **Sardegna.** Complete, consistent 1:25,000 geology with classed faults and structural points, island-wide 10 m DTM, CC BY 4.0, easy WFS and zip access. The target style (epithermal gold in Oligo-Miocene volcanics) is visible in the map units. Blocker: gold labels are not in the regional data and must be added from outside. With those, this is the one region ready for a district model (Furtei area and Osilo area).
2. **Toscana.** Best geology scale (1:10,000) and the only regional mine inventory with elements. Gold labels are too few (2) for a gold model, but an antimony-mercury-gold epithermal proxy model in southern Tuscany is possible (28 Sb and 29 Hg sites, 86 mineral showings). Access is by large files only (290 MB and 965 MB).
3. **Lazio.** Good 1:25,000 geology, faults and geothermal evidence (springs with temperature, gas vents). No occurrence labels at all. Usable only as a feature stack if labels come from elsewhere.
4. **Calabria.** Polygons only, 1959 vintage, no faults, no projection file, unclear licence, no labels. Weak.
5. **Emilia-Romagna, Marche, Umbria.** Good open geology but no gold records and no clear gold target style in the regional data. Low priority.
6. **Sicilia, Campania.** No regional vector geology. Not enough for a district model from regional sources.
