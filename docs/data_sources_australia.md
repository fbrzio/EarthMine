# Data sources: Australia

The study area and every public dataset that was looked at for Western Australia and Australia as a whole, with links and licences.

Parts of this document:

1. Pilot area
2. Western Australian government data we still lack: what exists and how to get it
3. National and global open data: what was found (checked 2026-12-29)
4. More public data: what was found (2026-12-29)

---

## Pilot area

Decided 2026-12-29, before any model was trained.

| | Kalgoorlie-Kambalda | Menzies-Leonora | Leonora-Laverton | Whole region |
|---|---|---|---|---|
| Area, km² | 15,258 | 18,090 | 23,360 | 97,413 |
| Gold mines and deposits | 3,500 | 1,315 | 1,916 | 7,287 |
| Separate systems (1 km linking) | 359 | 158 | 327 | 1,000 |
| Greenstone share | 68% | 28% | 49% | 42% |
| Bedrock map units | 20 | 25 | 29 | 62 |
| 30 km blocks containing gold | 22 | 14 | 24 | 85 |
| 1:100k geology coverage | 67% | 51% | 22% | 39% |

**Choice: model the whole region** (120.3-122.9°E, 31.6-28.1°S), trimmed 5 km at the edges.
Each single window has too few independent blocks to hold out a district and still cross-validate.
The full region is about 365,000 cells at 500 m, which fits in memory.

**Locked test district: Laverton** (121.9-122.9°E, 29.6-28.1°S). It is used once, after model choice.

**Consequences**
- 1:500k geology and structure are the primary maps. The 1:100k maps cover only part of the region, so using
  them would let the model learn where detailed mapping happened.
- Blocks are 40 km with a 10 km buffer. The first choice (30 km and 5 km) was tightened after measuring that
  deposits are still 3.6 times denser than average at 5-10 km from another deposit.

---

## Western Australian government data we still lack: what exists and how to get it

Checked on 29 December 2026. Every web address in this file was opened by me on that day,
unless the "Checked" column says otherwise. Nothing was downloaded into `D:/earthmine_data/raw`.
Nothing over 20 MB was downloaded at all: sizes come from a header request (HEAD), and the
insides of big zip files were read with small range requests.

### In short

1. **The company drilling and assay database is open. No login, no email, no form.**
   `configs/datasets.yaml` lists `mdhdb` and `wamex_geochem` as blocked, and
   `docs/results.md` says an email request is drafted. That request is not needed.
   The whole database (more than 3 million drillholes and more than 11 million surface
   samples, as the department's page says) sits on the department's Data and Software Centre
   (DASC) as plain download links, and a second copy sits on the WAMEX Geochem site.
2. **Best file to start with:** the "flat tables" Postgres text dump on the WAMEX Geochem
   site, 5.0 GB zipped. It is one row per drill interval (and one row per surface sample)
   with one column per element, including `Au_PPM`, hole position, depth, company, report
   number and report date. It is plain text, so Python can read it as a stream. No database
   is needed.
3. The same tables on DASC are smaller to download but are in Microsoft SQL Server's
   binary format. They need SQL Server to load.
4. A cleaned copy of the drillhole chemistry (the "IGC pilot", done by a contractor with
   Geoscience Australia) is one plain CSV, 519 MB zipped, more than 9 million rows.
5. The full MINEDEX download has what the public map layer lacks: resource estimates with
   dates, yearly production, tenement dates and dated site notes. 20.6 MB.
6. The Mineral Systems Atlas has **no gold layers**. There is no free state gold
   prospectivity grid. The closest thing is the "Yilgarn Gold Exploration Targeting Atlas"
   (GSWA Reports 125 and 132), sold on USB for $55 each. Only the owner can order it.
7. There is no state map of metamorphic grade that covers the Yilgarn. The state layer has
   97 points for all of WA. A 2009 federal study of the Eastern Yilgarn has maps as pictures
   and a site spreadsheet, not ready-made GIS layers.

### How to read the tables

- **Size** is the exact byte count from the server, with a rounded figure beside it.
- **Checked**: "yes" means I opened the address myself and it answered. "list" means the
  size comes from the DASC file list only. "no" means I did not open it.
- **Licence**: "CC BY 4.0" means Creative Commons Attribution 4.0 International. The DASC
  home page says all data there is under that licence unless noted, and each DASC zip I
  looked inside carries a file called `Licence_CCBY4.pdf` saying the same. Credit line:
  State of Western Australia (Department of Mines, Petroleum and Exploration) 2026.
  The DASC metadata sheets themselves only say "Access constraints: copyright".

#### How to fetch any DASC file

Each DASC file has a number. The address `https://dasc.dmirs.wa.gov.au/Download/File/<number>`
sends you on to the real file in cloud storage. The storage answers range requests, so a
broken download can be resumed.

```
curl -L -C - -o <file name> "https://dasc.dmirs.wa.gov.au/Download/File/<number>"
```

Run the same command again to resume. By hand: open https://dasc.dmirs.wa.gov.au/ , open the
folder named in the table, click the format button.

DASC stopped making GDA94 files after 31 March 2026. Everything below is GDA2020 unless noted.

The D: drive had 855 GB free when I checked.

### Download first

| Order | What | Number or address | Size | Why |
|---|---|---|---|---|
| 1 | WAMEX Geochem flat tables (Postgres text) | `https://exp-gswa-mdhdb-bkt01.s3.ap-southeast-2.amazonaws.com/gswa_flat_tables_Nov2026_20261211.sql.zip` | 5.01 GB (44.3 GB unzipped) | All company drill assays and surface samples, one column per element, readable without a database |
| 2 | IGC pilot drillhole geochemistry, CSV | DASC 5318 | 519 MB (4.9 GB unzipped) | Cleaned compilation; simple CSV; good cross-check for item 1 |
| 3 | MINEDEX full CSV | DASC 3981 | 20.6 MB | Resource sizes, production by year, tenement dates, dated notes |
| 4 | MINEDEX resource estimates, gold, CSV | DASC 3961 | 374 KB | Gold ounces per project: deposit size labels |
| 5 | Tenements current CSV, and dead GDB | DASC 2053, 2060 | 2.7 MB, 49.5 MB | Grant and death dates for time-aware features |
| 6 | 1:100 000 regolith regimes, GDB | DASC 3908 | 225 MB | Cover type: explains where surface chemistry can be trusted |
| 7 | Mineral Systems Atlas primary layers, SHP | DASC 1991 | 489 MB | Holds "Geology MERGED": best mix of 1:100k and 1:500k bedrock |
| 8 | Magnetic worms, vector | `https://geodownloads.dmp.wa.gov.au/downloads/geophysics/72204/WA_Magnetics_worms/WA_magnetic_worms.zip` | 114 MB | Deep structure lines from the state magnetic grid |
| 9 | GSWA geochronology, isotope maps | DASC 1930, 3626, 3683 | 1.2 MB, 0.9 MB, 1.9 MB | Age and crust-type context |
| 10 | Owner only: order the two Yilgarn Gold Targeting Atlas USBs | eBookshop | $55 each | Only ready-made gold targeting layers from the state |

If SQL Server is available, DASC 5142 (`DHAssayFlatSummary.zip`, 191 MB) is a much smaller
first step than item 1: one row per hole with the highest value of each element.

---

### Topic 1. Company drilling, assays and surface geochemistry

#### 1a. The full company database on DASC

Folder on DASC: Statewide spatial datasets > Minerals > "Company Drillhole and Surface
Geochemistry Database". Updated 18 to 20 November 2026. Updated twice a year. Licence CC BY 4.0.
Access: open, direct. All sixteen files checked: yes.

| DASC no. | File | Size (bytes) | About | What is inside |
|---|---|---|---|---|
| 5140 | `_FirstStep.zip` | 1,995 | 2 KB | Script that makes the empty database. Read this first |
| 5141 | `CollarInformation.zip` | 397,834,793 | 398 MB | Hole collars: position, hole type, depth, company, report number |
| 5142 | `DHAssayFlatSummary.zip` | 191,111,112 | 191 MB | One row per hole, highest value of each element. 1.06 GB unzipped |
| 5143 | `DHAssayFlat.zip` | 5,150,418,634 | 5.15 GB | One row per drill interval, one column per element. 26.4 GB unzipped, plus 6.4 GB of method notes |
| 5152 | `ssAssayflat.zip` | 783,940,748 | 784 MB | One row per surface sample, one column per element. 4.0 GB unzipped |
| 5153 | `SurfaceSampleInformation.zip` | 3,651,952,102 | 3.65 GB | Surface sample positions and details. 29.7 GB unzipped |
| 5147 | `Geochemistry.zip` | 11,676,851,749 | 11.7 GB | Every assay as its own row (the raw form). 91 GB unzipped |
| 5148 | `Geology.zip` | 3,595,676,740 | 3.60 GB | Logged rock type, alteration, veining and so on. 31.6 GB unzipped |
| 5154 | `Survey.zip` | 552,674,059 | 553 MB | Down-hole direction surveys. 8 GB unzipped |
| 5149 | `Geophysics.zip` | 2,386,204,090 | 2.39 GB | Down-hole geophysics |
| 5150 | `MagSus.zip` | 916,030,676 | 916 MB | Magnetic susceptibility readings |
| 5145 | `Event.zip` | 526,434,038 | 526 MB | Drilling events |
| 5146 | `FileInformation.zip` | 271,009,582 | 271 MB | Which company file each record came from |
| 5151 | `Miscellaneous.zip` | 3,678,504 | 3.7 MB | Look-up tables, element name matching table, report number notes |
| 5155 | `TheRest.zip` | 1,201,022,453 | 1.20 GB | All remaining tables |
| 5144 | `Drillholes_Export.BAK` | 55,713,438,720 | 55.7 GB | The whole database as one SQL Server backup. Use this or the zips, not both |

The fifteen zips add up to about 31.3 GB (my own sum of the sizes above).

**Format warning.** Every zip holds `.BCP` files plus scripts (`Build.bat`, `CreateTables.SQL`).
The `.BCP` files are in SQL Server's own binary format (the build script loads them with
`BCP.exe ... -N`). They are not CSV. To use them you need Microsoft SQL Server (the free
Developer or Express edition; Express has a 10 GB limit per database, which is too small for
the big tables) and its `bcp` tool. This project has no SQL Server step today. That is why
the Postgres text dump in topic 2 is the better route.

Main columns seen in the table scripts:
- `dbo.Collar`: Id, HoleId, Anumber, CompanyHoleId, Dataset, CompanyId, Longitude, Latitude,
  HoleType, MaxDepth.
- `gsd.dhAssayFlatSummary`: collarid, Confidential, CollarLatitude, CollarLongitude, Elevation,
  TectonicRegion, Anumber, ReportPeriod (a date), Company, CompanyHoleId, HoleType, MaxDepth,
  Dataset, then more than 180 element columns.
- `gsd.dhAssayFlat`: the same plus DIP, Azimuth, X, Y, Z, FromDepth, ToDepth for each interval.

What the department says about it (metadata sheet and the wa.gov.au page, last updated
3 February 2026): data comes from company reports; digital reporting has been required since
January 2007; the earliest data is from 1997; reports stay closed for 5 years; positions are
as the company reported them; no quality check was done on the results. Contacts:
wamex.enquiries@dmpe.wa.gov.au and gsd.dda@dmpe.wa.gov.au.

#### 1b. Ready-made products built from the company database

All on DASC, open, direct, CC BY 4.0. Checked: yes for every row.

| Product | DASC no. and format | Size (bytes) | Notes |
|---|---|---|---|
| IGC pilot drillhole geochemistry, processed (industry geochemistry compilation pilot, done by RSC with Geoscience Australia; DASC files dated 8 June 2026) | 5318 CSV | 518,656,470 (519 MB) | One CSV, 4,887,729,411 bytes, more than 9 million rows. Columns: DATASOURCE, SAMPLEID, WAMEX_A_NO, HOLEID, LATITUDE, LONGITUDE, DEPTH_FR_M, DEPTH_TO_M, HOLETYPE, DIGESTMETH, ANALY_METH, oxides in percent, then Ag_ppm, As_ppm, Au_ppm ... Zr_ppm. -9999 means missing. Has a data dictionary |
| Same | 5319 GDB | 734,141,279 (734 MB) | Geodatabase form |
| Company surface sample geochemistry | 4669 GDB | 388,210,212 (388 MB) | Updated 26 December 2026. Also 4670 SHP 582,178,412 and 4735 TAB 449,793,775 |
| Maximum grade in-hole drilling data | 3912 "JP2" zip | 1,600,956,224 (1.60 GB) | **Frozen at 2 November 2020.** Despite the name, the zip holds plain CSVs: `DATABASES/DRILLHOLES_CSV/Au_dhmx.csv` (154 MB) with COLLARID, WAMEX_A_NO, COMPANY, COMPHOLEID, DLONG_2020, DLAT_2020, HOLETYPE, Au_PPB. Elements: As, Au, Co, Cu, Ni, Pb, Zn. Also hole-count grids at 100 m, 300 m and 5 km. Other formats: 3913 TAB 959,741,204; 3914 GDB 890,045,643; 3915 SHP 1,049,481,249 |
| Mean soil sample geochemical data | 4860 "JP2" zip | 2,233,045,886 (2.23 GB) | Same 2020 snapshot. `SOIL_CSV/Au_soil.csv` (400 MB): SAMPLEID, WAMEX_A_NO, COMPANY, DLONG_2020, DLAT_2020, SAMPTYPE, Au_PPB. Same seven elements. Other formats: 4857 GDB 1,532,949,261; 4858 SHP 1,899,045,562 |
| Mineral exploration drillholes, open file (collars only) | 1969 GDB | 121,160,203 (121 MB) | We already hold this through the map service. Also 1970 SHP 187,164,824 |
| Exploration Geochemistry of WA, 2014 package | 5351 zip | 318,113,526 (318 MB) | Older state compilation. Contents not opened |
| Far East Yilgarn "Gold" layers (Accelerated Geoscience) | 3754 SHP | 21,741,489 (21.7 MB) | One layer per element (Au, As, Ag, S) for max grade in hole, shallow drilling, soil, rock chip, stream; plus MINEDEX gold sites. Covers only the far east. Also 3753 TAB 14,288,454 |
| South West Yilgarn "Gold" layers | 3841 SHP | 39,253,080 (39.3 MB) | Same idea for the south west |
| CM02 near-surface geochemistry (critical minerals) | 3869 SHP | 1.66 GB (list) | Checked: list only |

The metadata sheet for the two 2020 snapshot products says roughly 15% of the data was lost
when units and names were lined up, a further 7 to 20% was removed as wrong, and positions
are within about 100 m for 85% of records.

#### 1c. Government (not company) geochemistry

All on DASC, open, direct, CC BY 4.0. Checked: yes.

| Product | DASC no. | Size (bytes) |
|---|---|---|
| GSWA geochemistry (state rock and regolith samples) | 5157 CSV | 20,150,919 |
| Same | 1925 GDB | 13,809,505 |
| WMC surface geochemistry | 3456 CSV | 5,256,729 |
| Hallberg geochemistry | 3446 | 938,866 |
| GSWA laterite geochemistry, west Yilgarn, 2022 | 4006 | 661,130 |
| GSWA gold mineralogy records | 4826 | 481,290 |
| WA Array ultrafine soils | 5380 | 430,585 |
| Heavy minerals | 5378 | 537,655 |
| Record 1991/8 mafic and ultramafic rocks | 3445 | 240,564 |
| Interim HyLogger package (SQLite) | 5464 | 85,759,981 |

#### 1d. SLIP map services

Folder: `https://services.slip.wa.gov.au/public/rest/services/SLIP_Public_Services` (58 services).
Two matter for us. Both answer without a key. Row counts were asked from the server on
29 December 2026.

**Important:** there is no SLIP layer for company assays or company surface samples. SLIP
only has the hole collars and the "historical exploration activity" shapes.

`.../Industry_and_Mining/MapServer` (up to 10,000 rows per request; copyright text "SLIP / LANDGATE")

| Layer | Name | Rows | Use |
|---|---|---|---|
| 0 | Minedex (DMIRS-001) | 48,652 | Already held |
| 1 | Core Library Drill Holes (DMIRS-004) | 4,150 | Low |
| 3 | Mining Tenements (DMIRS-003) | 30,612 | Live tenements: type, status, holders, grant, start and end dates |
| 4 | Mineral Field Boundaries (DMIRS-005) | 38 | Low |
| 15 | Tenements - DEAD (DMIRS-026) | 423,315 | Dead tenements: status, death reason, start, end and grant dates, holder |
| 19, 20, 21 | Tenements release / amalgamation / restoration pending | not counted | Low |
| 22 | Mineral exploration reports, WAMEX (DMIRS-033) | 119,335 | Report outlines. Abstract field is cut at 250 characters |
| 26 | Section 57 2(aa) Mineralization zones | 2 | Low |
| 28 | Mineral Exploration Drillholes, open file (DMIRS-046) | 3,475,869 | Collars only. Already held |
| 31, 32, 33 | MAGIX geophysics survey areas, locations, lines | not counted | Survey index |
| 35, 36, 37 | Historical Exploration Activity points, lines, polygons (DMIRS-086/087/088) | 364,659 / 36,805 / 29,089 | Old exploration work with activity type, report number, element list, sample and metre totals |
| 23, 24 | 2D and 3D seismic surveys | not counted | Petroleum surveys, mostly outside the Yilgarn |
| 34 | Tectonic units 1:10 000 000 | not counted | Low |
| 39 to 46 | Map sheet indexes | not counted | Index only |

Other layers in this service are petroleum, pipelines, clearance areas and plantations.

`.../Geology_and_Soils_Map/MapServer` (up to 1,000 rows per request)

| Layer | Name | Rows |
|---|---|---|
| 13 | GSWA Geochronology (DMIRS-029) | 1,949 |
| 20 | GSWA Geochemistry (DMIRS-047) | 68,525 |
| 21, 22, 23 | 1:100 000 interpreted bedrock polygons, lines, linear structures | not counted |
| 4, 1 | 1:500 000 interpreted bedrock, linear structures | not counted |
| 3, 2, 25 | 1:2 500 000 bedrock, structure lines, dyke suites | not counted |
| 14 | Tectonic units 1:500 000 | not counted |
| 5, 6 | Regolith of WA, 500 m and 1300 m grids | not counted |
| 24, 26 | Cenozoic geology 1:2 500 000 and 1:500 000 | 328 and 784 |
| 27, 28, 29 | Large igneous provinces, major crustal boundaries 2021, WA Moho 2021 | not counted |
| 7 to 12, 15 to 19 | Soil groups, raw materials, lime, sand, clay | not needed |

**Licence conflict.** The copyright text on the Geology_and_Soils_Map service says the data
is under a SLIP personal use licence, for personal and non-commercial use. The state
catalogue (below) lists the same DMIRS layers as CC BY 4.0, and DASC ships the same data as
CC BY 4.0. To stay clear, take geology layers from DASC, not from this service.

#### 1e. data.wa.gov.au

The catalogue has an open API: `https://catalogue.data.wa.gov.au/api/3/action/package_search?q=dmirs`
(721 results). The DMIRS entries are marked Creative Commons Attribution 4.0 and open. It
lists the same layers as SLIP (DMIRS-001, 003, 026, 029, 033, 046, 047, 086 to 088 and so on)
and points back to SLIP or DASC for the files.

Not in the catalogue (zero hits): the company database, company surface geochemistry,
MINEDEX resource estimates, maximum grade, metamorphic history, Mineral Systems Atlas. Those
are on DASC only.

#### 1f. geodownloads.dmp.wa.gov.au

This server holds geophysics (MAGIX) files only. The top folders refuse listing (403).
Sub-folders answer, for example `/downloads/geophysics/72204/` (state magnetic merge, with
20 m, 40 m, 80 m grids and the worms folder used in topic 5). No drilling or assay files here.

---

### Topic 2. WAMEX Geochem site

Address: `https://wamexgeochem.net.au/` (the `www.` form fails with a certificate error).
Built by a contractor (Expedio) for the Geological Survey. It serves the November 2026
release of the same company database as topic 1.

| Item | Address | Size (bytes) | Format | Access | Checked |
|---|---|---|---|---|---|
| Flat tables, text dump | `https://exp-gswa-mdhdb-bkt01.s3.ap-southeast-2.amazonaws.com/gswa_flat_tables_Nov2026_20261211.sql.zip` | 5,013,162,285 (5.01 GB) | Zip with one Postgres plain SQL file, 44,318,156,436 bytes | Open, direct | yes |
| Flat tables, binary backup | same folder, `gswa_flat_tables_Nov2026_20261211.backup` | 5,196,042,502 (5.20 GB) | Postgres custom backup, needs `pg_restore` 17 or newer | Open, direct | yes |
| Full database, text dump | same folder, `GSWA_MDBH_Nov2026_20261221.sql.zip` | 46,019,518,103 (46.0 GB) | Zip with one SQL file, about 429 GB unzipped | Open, direct | yes |
| Full database, binary backup | same folder, `GSWA_MDBH_Nov2026_20261221.backup` | 46,544,886,070 (46.5 GB) | Postgres custom backup | Open, direct | yes |
| Element name matching table | same folder, `Analyte_Matching_Table_Nov2026.zip` | 1,369,430 (1.4 MB) | CSV, 4.9 MB | Open, direct | yes |
| Drillhole search page | `https://wamexgeochem.net.au/dh_query_page` | per query | Zip of CSVs | Manual export | yes (page opened, no query run) |
| Surface sample search page | `https://wamexgeochem.net.au/ss_query_page` | per query | Zip of CSVs | Manual export | yes (page opened, no query run) |

**What the flat tables hold.** Three tables: `dhAssayFlat` (drill intervals), `dhAssayFlatSummary`
(one row per hole) and `ssAssayFlat` (surface samples). In `dhAssayFlat` I read these columns:
Id, Collarid, CollarLatitude, CollarLongitude, Elevation, Anumber, ReportPeriod (date),
Company, CompanyHoleId, HoleType, MaxDepth, Dataset, DIP, Azimuth, X, Y, Z, FromDepth, ToDepth,
then major oxides in percent (`SiO2_PCT` ...) and elements in parts per million (`Au_PPM`,
`As_PPM` ...).

**Units and positions.** The site's help page says values are converted to parts per million
and positions are GDA2020 latitude and longitude. It also warns that no quality check was
done and that unit mistakes in company files are common.

**Licence.** The help page (last updated January 2026) says data downloaded from the site is
under CC BY 4.0.

**How to fetch the flat tables.**

```
curl -L -C - -o gswa_flat_tables_Nov2026_20261211.sql.zip "https://exp-gswa-mdhdb-bkt01.s3.ap-southeast-2.amazonaws.com/gswa_flat_tables_Nov2026_20261211.sql.zip"
```

**How to read it without a database.** The SQL file loads each table with a `COPY ... FROM stdin`
block: a header line with the column names, then one line per row, values separated by tabs,
`\N` for empty, and a line with `\.` at the end. Python can open the zip member as a stream,
find the `COPY public."dhAssayFlat"` line, and read rows until `\.`. The `dhAssayFlat` block
comes first in the file. No new Python package is needed. Reading 44 GB as a stream will take
a while; keep only the columns and the area we need.

**Search pages (for small areas only).** Filters: company, hole or sample type, 1:250 000 map
sheet, report number, hole or sample ID, tenement ID, an uploaded outline (one polygon,
GeoJSON), a rectangle drawn on the map, and element groups. The result is a zip of CSVs:
collars or samples, one row per assay with both the company's original value and the
converted value, and a table with one column per element. The site limits heavy use and
says large or automated queries can get an address blocked. It tells people who want the
whole database to use the bulk files. So: do not script the search pages.

---

### Topic 3. Full MINEDEX and the WAMEX report index

#### 3a. MINEDEX

All on DASC under Statewide spatial datasets > Minerals. Updated daily. CC BY 4.0. Open,
direct. Checked: yes for every row.

| Product | DASC no. | Size (bytes) | What it adds to the public map layer |
|---|---|---|---|
| MINEDEX full database, CSV | 3981 | 20,622,923 (20.6 MB) | See list below |
| MINEDEX full database, SHP | 3978 | 4,170,887 | Sites only |
| Resource estimates, gold, CSV | 3961 | 374,434 | One row per gold project: tonnes, grade, contained gold in kg and ounces, reserves, tectonic unit, link |
| Resource estimates, gold, SHP | 3958 | 405,561 | Same as points |
| Resource estimates, all projects, CSV | 3957 | 490,876 | All commodities |
| MINEDEX atlas map, CSV | 3952 | 1,249,240 | Summary used for the state atlas map |
| Selected mineralization sites, CSV | 3636 | 3,300,954 | One file per commodity, including `AU.csv` (5.4 MB) |
| Selected mineralization sites, SHP | 3635 | 6,784,351 | Same as points |
| Gold mineralization trends from abandoned mine features, GDB | 3916 | 101,791,628 (102 MB) | Lines showing the direction of old gold workings. Also 3917 SHP 116,233,734 |
| Abandoned mine features, CSV | 4011 | 10,605,252 | Shafts, pits and so on |

Inside the full CSV zip (3981), read by range request without downloading it:

| File | Main columns |
|---|---|
| `Sites.csv` | SiteCode, Title, Type, SubType, Stage, ProjectCode, latitude, longitude, Commodities, MineralizationStyle, TectonicUnit |
| `ResourceEstimates.csv` (34 MB) | ResourceCode, SiteCode, EstimateCommodity, StartDate, EndDate, ResourceCategory, ResourceStatus, EstimateType, ReportingCode, EstimateQuantity, Grade, ContainedCommodity |
| `SiteProduction.csv` | PeriodInterval, StartDate, EndDate, ProductName, Quantity, Commodity, Grade, ContainedMetal (yearly rows back to the 1980s seen) |
| `SiteMineralization.csv` | ore and gangue minerals, Alteration, Ore Controls, Metamorphic Grade, Mineralization Age |
| `SiteLithology.csv` | host rocks |
| `SiteTenements.csv` | TenementCode, Status, AppliedDate, GrantDate, ExpiryDate, DeadDate |
| `SiteNotes.csv` (46 MB) | dated notes for each site |
| `Projects.csv`, `ProjectsOwners.csv` | project and owner tables |
| data dictionary, `Licence_CCBY4.pdf` | |

**Discovery dates.** There is no column called "discovery date". `configs/more_data_notes.md`
says discovery dates could not be recovered. The nearest things in the full download are the
first resource estimate date for a site, the first production period, the earliest tenement
grant date, and the earliest dated site note. These are stand-ins, not true discovery dates.

MINEDEX web app: `https://minedex.dmirs.wa.gov.au/Web/home`. The department's page says it
needs no login and exports to Excel and PDF. I did not open the app. It is not needed: the
daily CSV has the same tables. Contact: minedex@dmpe.wa.gov.au.

#### 3b. WAMEX report index

| Product | Where | Size (bytes) | Checked | Notes |
|---|---|---|---|---|
| Mineral exploration reports (WAMEX), GDB | DASC 4847 | 79,392,238 (79 MB) | yes | Updated daily. CC BY 4.0 |
| Same, TAB | DASC 4849 | 59,108,003 (59 MB) | yes | |
| Same, SHP | DASC 4848 | 770,736,587 (771 MB) | yes | Shapefile text fields cannot hold more than 254 characters |
| Map layer | SLIP Industry_and_Mining layer 22 | 119,335 rows | yes | Abstract field cut at 250 characters. Already known |
| Historical exploration activity (EXACT), SHP | DASC 3536 | 20,089,581 (20 MB) | yes | Same data as SLIP layers 35 to 37 |
| Report number tables inside the company database | DASC 5151 (`Miscellaneous.zip`) | 3,678,504 | yes | `gsd_Anumbers` and `dbo_AnumberNotes`: links report numbers to the assay data. SQL Server format |
| WAMEX web search | `https://wamex.dmp.wa.gov.au/Wamex` | per report | no | Full abstracts and the report PDFs, one report at a time. Not opened |

**Open question.** the part "More public data: what was found (2026-12-29)" of this document notes that abstracts are cut at 250 characters.
I could not check whether the geodatabase (4847) holds longer abstracts, because it is over
the 20 MB limit set for this task. It is worth one look after download. If it is also cut,
full abstracts exist only in the web search, report by report.

---

### Topic 4. Tenements, live and dead

All CC BY 4.0, open, direct. Checked: yes for every row.

| Product | Where | Size (bytes) | Notes |
|---|---|---|---|
| Current tenements (live and pending), CSV | DASC 2053 | 2,655,605 (2.7 MB) | `CurrentTenements_GDA2020.csv` (9.9 MB) plus data dictionary. Updated daily. No shapes |
| Current tenements, GDB | DASC 2054 | 6,777,120 (6.8 MB) | With shapes |
| Current tenements, SHP | DASC 2056 | 9,300,644 (9.3 MB) | With shapes |
| Current tenements, XLS | DASC 2058 | 4,571,585 | |
| Current tenements, full XML extract | DASC 5316 | 200,036,068 (200 MB) | 30,564 XML files, 1.39 GB unzipped. Full history for each tenement (holders, dealings) |
| Dead tenements, GDB | DASC 2060 | 49,512,254 (49.5 MB) | With shapes |
| Dead tenements, SHP | DASC 2062 | 57,354,085 (57.4 MB) | With shapes |
| Dead tenements, XML | DASC 5317 | 1,106,663 | Small. Contents not opened |
| Live tenements, map layer | SLIP Industry_and_Mining layer 3 | 30,612 rows | Fields: tenid, type, survstatus, tenstatus, holders, legal_area, grantdate, startdate, enddate |
| Dead tenements, map layer | SLIP Industry_and_Mining layer 15 | 423,315 rows | Fields: tenid, type, tenstatus, deathreason, startdate, enddate, grantdate, holdername |
| Historical mining tenement maps, 2015 package | DASC 5493 | 20,198,293,432 (20.2 GB) | Scanned old maps. Not useful for a model |

**Exact files to use:** live = DASC 2054 (`CurrentTenements_GDA2020_gdb.zip`); dead = DASC 2060
(`DeadTenements_GDA2020_gdb.zip`). The geodatabases are quicker than paging 423,315 shapes
out of the map service.

`configs/datasets.yaml` already marks `tenements` as available. The dead tenements were
turned down earlier in the part "More public data: what was found (2026-12-29)" of this document because they record where people looked,
not where gold is. That reason still stands; see "Cautions" below.

---

### Topic 5. Geology and deep-structure layers

#### 5a. Mineral Systems Atlas

| Item | Where | Size (bytes) | Checked | Notes |
|---|---|---|---|---|
| Atlas viewer | `https://msamaps.dmp.wa.gov.au/msamaps/` | - | yes (layer list read) | 44 services, 245 layers. **No gold system.** Systems covered: komatiite nickel, iron formation, rare-element pegmatite, vanadium in layered intrusions, manganese, potash, mafic-ultramafic Ni-Cu-PGE. The only prospectivity layers are for nickel and lithium pegmatite |
| Atlas map server | `https://msamaps.dmp.wa.gov.au/arcgis/rest/services` | - | refused (403) | Sits behind bot protection. I did not try to get round it |
| Primary data layers, SHP | DASC 1991 | 488,819,826 (489 MB) | yes | Holds `Geology_MERGED` (state-wide merge of 1:100k and 1:500k interpreted bedrock, with a field saying which scale each part came from), recalculated geochemistry, MINEDEX-derived layers, linear structures at 100k and 500k, regolith, tectonic units, palaeovalleys |
| Primary data layers, GDB | DASC 1990 | 413,147,361 (413 MB) | yes | Same |
| Primary data layers, TAB | DASC 1992 | 252,491,227 (252 MB) | yes | Same |
| Primary data layers, CSV | DASC 5090 | 1,041,862 | yes | Only one small table |
| Tectonic units | DASC 3654 | 2,741,935 | yes | |

Useful non-gold atlas layers seen in the viewer list: a structural complexity raster, a dyke
density raster and a greenstone belts layer. I did not find these as separate DASC files.
Contact for the atlas: geological.survey@dmpe.wa.gov.au.

#### 5b. Metamorphic grade

| Item | Where | Size (bytes) | Checked | Notes |
|---|---|---|---|---|
| GSWA metamorphic history | DASC 3692 SHP, 3690 GDB | 749,163 and 921,911 | yes, downloaded and opened | **97 points for all of WA.** 71 fall in a rough Yilgarn box and 10 in a rough Eastern Goldfields box. Fields: facies, pressure, temperature, gradient, age, tectonic unit. Far too few for a map |
| GA Record 2009/23, Metamorphic Evolution and Integrated Terrane Analysis of the Eastern Yilgarn Craton | `https://d28rz98at9flks.cloudfront.net/68806/Rec2009_023_data.zip` | 536,979,967 (537 MB) | yes (zip listed, not downloaded) | Geoscience Australia, CC BY 4.0. 856 files. The "GIS outputs" folder holds maps as JPG and PDF pictures only (peak temperature, pressure, facies and so on), not shapefiles. The site database is a spreadsheet: `Appendices/GArecord_App3_MasterDataBase/GArecord_App3_MDB_EYC.xlsx` (8.4 MB) |
| GSWA Record 2003/12, METPET database, Kalgoorlie region | eBookshop | - | product page only | USB, $55. Isograd lines for the Kalgoorlie region. Owner must order |
| "Metamorphic geology (Geoscience Australia)" layer | Inside East Yilgarn GIS 2022 (USB) | - | flyer only | Listed in the product flyer. Not on DASC as a separate file |

To get a grade map of the Eastern Goldfields we would have to build one: read the site
spreadsheet from the 2009 record (it should have positions and peak temperature and pressure
for each site; I did not open it) and interpolate, or trace the picture maps. The MINEDEX
`SiteMineralization.csv` also has a "Metamorphic Grade" column for some sites.

#### 5c. Geochronology and isotopes

All DASC, open, CC BY 4.0. Checked: yes.

| Product | DASC no. | Size (bytes) |
|---|---|---|
| GSWA geochronology, SHP (weekly) | 1930 | 1,228,116 |
| GSWA geochronology, GDB | 1928 | 5,321,382 |
| Geoscience Australia geochronology | 3531 | 676,139 |
| Sm-Nd isotope map, grid | 3625 | 19,271,454 |
| Sm-Nd isotope points, SHP | 3626 | 882,020 |
| Lu-Hf isotope map, grid | 3681 | 19,434,655 |
| Lu-Hf isotope points, SHP | 3683 | 1,928,557 |
| Zircon oxygen isotopes | 3645 | 452,110 |

The same geochronology is SLIP Geology_and_Soils_Map layer 13 (1,949 points), but that
service carries the non-commercial wording, so prefer DASC.

#### 5d. Regolith

| Product | DASC no. | Size (bytes) | Checked | Notes |
|---|---|---|---|---|
| 1:100 000 regolith geology regimes of WA, 2022, GDB | 3908 | 224,967,945 (225 MB) | yes | Best cover map. Also 3907 SHP 446,588,078 and 3909 TAB 196,130,668 |
| 1:500 000 state regolith geology, 2020, GDB | 1935 | 232,696,297 (233 MB) | yes | Also 1936 SHP 217,389,950 |
| Far East Yilgarn depth of weathering (CSIRO), image | 3746 | 136,355,397 (136 MB) | yes | Grid form: 3747, 453,400,109. Far east only |
| SOWETO regolith | 5461 | 16,455,421 | yes | South west only |

#### 5e. Interpreted bedrock geology

| Product | DASC no. | Size (bytes) | Checked | Notes |
|---|---|---|---|---|
| 1:100 000 interpreted bedrock geology, GDB | 1932 | 86,857,507 (87 MB) | yes | Best detail, but only where 1:100k mapping exists. Also 1933 SHP 159,670,645 |
| 1:500 000 interpreted bedrock geology, GDB | 3472 | 45,560,514 (46 MB) | yes | Whole state. Updated 19 November 2026. Also 3474 SHP 84,412,948 |
| 1:500 000 tectonic units | 3485 | 17,284,721 | yes | |
| Far East Yilgarn interpreted bedrock, 2021 | 3764 SHP | 5,856,439 | yes | Far east only |
| Machine-assisted granite mapping, Archean Yilgarn, 2026 (Report 268), GIS layers | 5384 | 2,792,145 | yes | Granite types mapped by machine learning. Masking layers: 5387, 4,418,158. Raw phases are huge: 5385 8.8 GB, 5386 27 GB |
| WAROX field observations: lithology, structures | 4684, 4012 | 38,609,590 and 9,428,021 | yes | Field geologists' site notes and structure readings, CSV |
| Hallberg 1:25 000 maps, Laverton, TAB | 5080 | 18,911,907 | yes | Very detailed but small areas. Map pictures: 5453 (288 MB), 5450 (2.46 GB) |

**Answer to "better than 1:500k with full Yilgarn cover": not found.** No uniform layer at a
better scale covers the whole Yilgarn. The best single layer is `Geology_MERGED` in the
Mineral Systems Atlas package (5a), which uses 1:100k where it exists and 1:500k elsewhere.
Its seams are visible at the edges of mapping projects, so add the "source scale" field as a
feature or the model may learn the map edges.

#### 5f. Seismic, MT and other deep layers

| Product | Where | Size (bytes) | Checked | Notes |
|---|---|---|---|---|
| Magnetic worms (multi-scale edges), vector | `https://geodownloads.dmp.wa.gov.au/downloads/geophysics/72204/WA_Magnetics_worms/WA_magnetic_worms.zip` | 113,930,446 (114 MB) | yes (zip listed) | Shapefiles at 10 and 18 height levels (22.7 MB and 132.5 MB), with a metadata PDF. From the 80 m state magnetic merge. File dated 25 November 2025. No licence file seen in the zip |
| Multi-scale edges, gravity and magnetics, pictures | DASC 3891, 3892 | 5,849,629 and 6,293,142 | yes | Pictures only |
| Far East Yilgarn multiscale edges, TAB | DASC 3759 | 40,634,279 | yes | Vector, far east only |
| WA MT 30 km conductivity depth slice, 2026 | DASC 5407 | 55,505,849 (56 MB) | yes | A coloured picture, not a grid of numbers |
| WA Array lithosphere base depth, SHP | DASC 5408 | 414,717 | yes | Picture form: 5405 |
| WA Array Moho depth, picture | DASC 5406 | 608,192 | yes | |
| WA Moho 2021, grid | DASC 3897 | 5,658,924 | yes | Geosoft grid format |
| Eastern Yilgarn Craton 3D model, 2019 (GDA94) | DASC 5442, 5443 | 639,741,275 and 651,550,245 | yes | Geoscience Analyst and GOCAD formats. Holds 3D fault and unit surfaces; needs special software to read |
| Yilgarn-Officer-Musgrave 3D, 2013 | DASC 5444, 5445 | about 0.95 and 0.99 GB (list) | list | |
| 3D geomodel of WA, 2021 | DASC 5446 | 311 MB (list) | list | |
| Seismic and MT lines and stations | Inside East Yilgarn GIS 2022 (USB) | - | flyer only | Not found as separate free layers for the Yilgarn. SLIP layers 23 and 24 are petroleum seismic |

#### 5g. Gold prospectivity packages

| Product | Where | Cost | Checked | What it is |
|---|---|---|---|---|
| Yilgarn Gold Exploration Targeting Atlas, Part 1 (GSWA Report 125, 2014) | eBookshop `https://dmpbookshop.eruditetechnologies.com.au/` | $55, USB | product page and flyer | 18 regional targeting layers as shapefiles: seismic tomography edges, Sm-Nd domains, granite groups, gravity lines, greenstone thickness, faults, fault density, fault crossings and bends, domes, metamorphic domains and strain, late basins |
| Yilgarn Gold Exploration Targeting Atlas, Part 2 (GSWA Report 132, 2015) | eBookshop | $55, USB | product page and flyer | 22 district-scale layers for Kalgoorlie-Ora Banda, Laverton, Agnew, Wiluna and Southern Cross |
| East Yilgarn GIS 2022 (Geological Information Series) | eBookshop | $55, USB | product page and flyer | 1:100k bedrock, regolith-landform, the GA metamorphic geology layer, GA magnetic interpretation, seismic and MT lines, max grade in hole, mean soil, gold indicator geochemistry |
| West Yilgarn 2022, South Yilgarn 2016, East Yilgarn 2020 | eBookshop | USB | category page | Same series for other areas |
| State gold prospectivity grid | - | - | not found | Nothing on DASC, SLIP, the catalogue or the atlas |

---

### Things only the owner can do

1. **Order the gold targeting atlases** (optional, $110 for both parts).
   Go to `https://dmpbookshop.eruditetechnologies.com.au/`. Search for "Yilgarn Gold
   Exploration Targeting Atlas". Open Part 1 (Report 125) and Part 2 (Report 132). Add each
   to the cart and check out. The product is a USB stick sent by post, so the shop will ask
   for your name, address and payment. I stopped at the product pages and did not start an
   order or make an account. Before ordering, it is worth emailing
   geological.survey@dmpe.wa.gov.au to ask whether the two packages can be supplied as a
   free download under CC BY 4.0, as many older USB products now are on DASC.
2. **East Yilgarn GIS 2022** (optional, $55): same shop, same steps. It is the only place I
   found the GA metamorphic geology layer and the seismic and MT line layers as ready GIS files.
3. **Check the licence of the old USB products** before using them in anything commercial.
   An older shop terms page says copying needs written permission. That is different from
   the CC BY 4.0 on DASC.
4. **Nothing needs a login for topics 1 to 4.** The drafted email request for the drillhole
   database does not need to be sent.

### Not found or closed

- Gold layers in the Mineral Systems Atlas: none.
- A free state gold prospectivity grid: none.
- A state metamorphic grade map of the Yilgarn: none (97 points only).
- Interpreted bedrock better than 1:500k for the whole Yilgarn: none.
- Directory listing of `geodownloads.dmp.wa.gov.au`: refused at the top levels.
- The atlas and GeoVIEW map servers (`msamaps.dmp.wa.gov.au/arcgis/rest/services`,
  `geoview.dmp.wa.gov.au/arcgis/rest/services`): refused (403) behind bot protection.

### Cautions before any of this goes into a model

1. **Drilling follows gold.** Companies drill where gold is already known or suspected.
   Hole counts, assay values and "max grade in hole" near a known deposit are close to being
   the answer itself. Used carelessly they will make test scores look better than they are.
2. **Use the dates.** The flat tables carry `ReportPeriod` and the report number. For an
   honest test, only use drilling and samples reported before the cut-off date of the
   deposits being predicted.
3. **The 2020 products are frozen.** Maximum grade in-hole and mean soil stop at
   2 November 2020 and have no report date in the CSV columns I saw, only the report number.
4. **No quality check.** The department and the WAMEX Geochem site both say results were not
   checked and that unit mistakes are common. Expect wrong units, wrong positions and
   duplicates. The IGC pilot CSV is the cleaned version, for drillholes only.
5. **Closed reports are missing.** Reports stay confidential for 5 years, so recent work is
   absent. This is uneven across the map.
6. **Dead tenements and exploration activity** measure effort, not geology. The earlier
   decision to keep them out of the features still makes sense. They are useful for one thing:
   telling apart "looked and found nothing" from "never looked".

### Changes needed in files I do not own

I did not edit any of these.

- `configs/datasets.yaml`: `mdhdb` and `wamex_geochem` should change from `blocked` to
  available, with the addresses in topics 1a and 2. MINEDEX could gain the full CSV (DASC 3981).
- `docs/results.md`: the open item about requesting the state drillhole database can be closed.
- Ingest code: a reader for the Postgres `COPY` text blocks is needed (standard library only).
  Loading the DASC `.BCP` files instead would need Microsoft SQL Server installed, which is
  not a Python dependency.
- `pyproject.toml` already lists `geopandas`, `rasterio`, `duckdb` and `pyarrow`, which should
  cover the shapefiles, geodatabases and CSVs. I did not test this on the new files.
- `pyproject.toml` does not list `openpyxl`. It would be needed only to read the site
  spreadsheet in the 2009 federal metamorphic record (topic 5b).
- The WA Moho 2021 grid is in Geosoft format, which may need converting before `rasterio`
  can read it. I did not test this.

### Working notes

Small samples and saved pages are in `D:/earthmine_data/scratch/wa_research/` (treat as
untrusted). The helper scripts I wrote are in `D:/earthmine_data/scratch/wa_research_tools/`.
The full DASC file list (2,531 files) is saved as `dasc_flat.tsv` there.

---

## National and global open data: what was found (checked 2026-12-29)

This note lists national and global data the project does not use yet, and picks a fresh district for a final one-time test.

How to read it:
- "Checked" means the link was opened on 2026-12-29 and it answered. Sizes marked "exact" come from the server, not from a web page.
- Nothing over 20 MB was downloaded. Small samples used for checking are in `D:/earthmine_data/scratch/national/`.
- Nothing here has been added to `configs/datasets.yaml`. That file belongs to someone else.
- Counts of gold sites are counts only. No MINEDEX records were downloaded.

### 1. Download first

| Order | Data | Why | Size to fetch |
|---|---|---|---|
| 1 | CSIRO laterite geochemistry compilation (2025) | Measured gold in 3,979 soil-crust samples. The project notes say this file was not released. It is public now | 1.4 MB |
| 2 | CSIRO groundwater chemistry, north Yilgarn (M414) and Capricorn | Measured gold in groundwater. 103 Capricorn samples fall inside the proposed fresh district | 2.7 MB + 1.8 MB |
| 3 | GA mineral deposits with deposit type, and deposit ages and endowment | Lets labels be limited to orogenic gold, and gives a second size measure | Small, by web query |
| 4 | GA bedrock outcrop probability (20 m, 2026) | A direct measure of where rock is exposed | By window, per area |
| 5 | GA national conductivity grids (80 m) | A cover and salt-lake signal the project does not have | By window, per area |
| 6 | DEA Sentinel-2 barest earth (10 m) | Ground colour with plants removed. Best image input for the planned image model | About 2.6 GB per map sheet, or by window |
| 7 | GA isotope grids (lead, new neodymium, rock ages) | Deep-crust layers, exploratory only | By window, small |
| 8 | DEA topographic position and GA SRTM smoothed elevation | Landscape position, and heights from year 2000, before many pits were dug | 4 MB per 1-degree tile; by window |

Items 4 to 8 can be cut out for each study box, so the whole of Australia never has to be downloaded.

### 2. Fresh test district

#### Recommendation
Use **Plutonic-Marymia, box [118.6, -25.9, 120.6, -24.8]** (west, south, east, north).

Reasons:
- It has the most gold of any unused area: 217 gold mine and deposit sites, 122 of them hard-rock workings or deposits.
- The gold is spread out: 22 of the 220 ten-kilometre cells in the box hold gold. At Ravensthorpe only 10 cells do, and three of them hold 147 of the 171 sites.
- The east half is the same kind of ground the model was built on. The state tectonic map shows Yilgarn Craton rocks there (Marymia Inlier and Eastern Goldfields Superterrane).
- All state and national layers the project uses cover it.
- Extra independent checks exist there: 103 CSIRO groundwater samples with measured gold, 28 gold deposits in the federal deposit list, and 39 deposit-size records and 24 announced drill results (all commodities).

Things to settle before it is locked:
- **Report two parts.** East of 119.0 E there are 97 sites, around Plutonic and Marymia, where the state map shows Yilgarn rocks. West of 119.0 E there are 120 sites, 78 of them in one ten-kilometre cell near 118.75 E, 25.65 S (the Peak Hill area), where the state map also shows the younger Bryah, Padbury and Edmund Basins. Decide before the run which part is the headline. The east part is the fair test. The west part shows how the model does on rocks it has hardly seen. Which rock unit each site sits in was not checked, because no records were downloaded.
- **It is small.** Agnew-Wiluna had 1,141 sites in 100 ten-kilometre cells and gave 250 systems. This box has 217 sites in 22 cells, so expect a few dozen systems (a rough guess of about 55 by scaling). The result will have a wide range. It can show a clear failure or a clear win, not a small difference.
- **It touches Agnew-Wiluna** along latitude -25.9 between 119.6 and 120.6 E. The 5 km edge trim on both sides leaves a 10 km gap, the same as the buffer used in training.
- The box crosses 120 E, where the map grid zone changes.
- The federal 2010 expert gold map does not reach it. A university expert map of the Capricorn region exists at CSIRO (section 7) but was not checked for gold in this area.

To get more numbers, lock every other unused area at the same time as a second, pooled test: Ravensthorpe, South West, West Murchison, Mount Gibson and Yamarna. Report it separately from the headline.

#### Counts
Source: MINEDEX layer 0, counted with `returnCountOnly=true`, `target_com='GOLD'`. The method was checked first: it gives 12,336 rows of all kinds in the main box, the same as the project record.

| Box | Gold mines + deposits | Without dumps, tailings and surface scrapings | Deposits | Hard-rock workings or deposits |
|---|---|---|---|---|
| **Used:** main [120.3,-31.6,122.9,-28.1] | 7,714 | 7,288 | 530 | 1,910 |
| Used: murchison [116.5,-29.6,119.6,-26.0] | 3,519 | 3,386 | 152 | 1,527 |
| Used: agnew_wiluna [119.6,-28.1,122.9,-25.9] | 1,141 | 1,115 | 93 | 433 |
| Used: southern_cross [118.0,-32.6,120.3,-29.6] | 1,122 | 1,096 | 66 | 320 |
| Used: norseman [120.3,-33.0,122.9,-31.6] | 605 | 598 | 24 | 154 |
| **Plutonic-Marymia [118.6,-25.9,120.6,-24.8]** | **217** | **215** | **19** | **122** |
| - east part only [119.0,-25.6,120.6,-24.8] | 96 | 96 | 9 | 93 |
| Peak Hill and Bryah Basin [117.8,-26.0,119.0,-25.2] (overlaps the box above) | 261 | 249 | 19 | 80 |
| Ravensthorpe [119.4,-34.2,121.0,-33.0] | 171 | 171 | 7 | 31 |
| West Murchison and Narryer [115.0,-29.6,116.5,-26.0] | 85 | 84 | 14 | 67 |
| South West and Boddington [115.8,-33.6,118.0,-31.0] | 72 | 72 | 6 | 50 |
| Mount Gibson and Wongan [115.8,-31.0,118.0,-29.6] | 50 | 50 | 12 | 46 |
| Yamarna and Gruyere [122.9,-29.0,124.6,-26.5] | 21 | 21 | 13 | 17 |
| Gap south of Southern Cross [119.4,-33.0,120.3,-32.6] | 18 | not counted | 1 | 3 |
| Lake Grace [118.0,-34.2,119.4,-32.6] | 14 | 12 | 3 | 6 |
| East edge, Pinjin to Tropicana [122.9,-31.6,124.6,-29.0] | 11 | 11 | 1 | 11 |
| Gap between the used boxes [119.6,-29.6,120.3,-28.1] | 6 | not counted | 1 | 2 |
| Far north-east [122.9,-26.5,124.6,-25.0] | 0 | 0 | 0 | 0 |

- "Hard-rock workings or deposits" is the project's strict rule: type Deposit, or a Mine with subtype open pit, decline, shaft or stope.
- A frame around the whole Yilgarn [114.5,-35.2,125.5,-24.0] holds 15,009 gold mines and deposits. The five used boxes hold 14,101 of them (94%). Every unused district is therefore small.
- The gap [119.6,-29.6,120.3,-28.1] sits between the used boxes and is in none of them. It has 6 sites.

Why not the others:
- Ravensthorpe: almost as many sites, but only 31 pass the strict rule and nearly all sit in three cells.
- South West and Boddington: few sites. The federal deposit list classes Boddington as porphyry copper-gold, not orogenic gold.
- Yamarna and Gruyere: only 21 sites. It is the best example of gold found under cover, so keep it as a case study.

### 3. Geoscience Australia (GA)

GA's catalogue record for each item states Creative Commons Attribution 4.0, with three exceptions: the record for the 3D crustal boundaries shows only a copyright line, the licence of the whole-rock chemistry file was not read, and the national geochemical survey file itself says CC BY 3.0 Australia while its catalogue record says 4.0.

#### Mineral deposits and occurrences
Web service: `https://services.ga.gov.au/gis/earthresource/wfs` (the project already uses two other layers of it). The old Australian Mines Atlas address now forwards to GA's portal at `https://portal.ga.gov.au/persona/minesatlas`.

| Layer | What it holds | Counts (checked) | Use |
|---|---|---|---|
| `ama:MineralDeposits` | Named deposits with commodity, status, deposit type | 4,314 in Australia. In the Yilgarn: 1,239 with gold, 206 of those with a deposit type, 163 classed orogenic | Limit labels to orogenic gold. Never a feature |
| `ama:MineralDepositTemporalControls` | Deposit age, host rock, alteration, metamorphic grade, tonnes of gold | 989 in Australia. In the Yilgarn: 75 orogenic, 62 with tonnes of gold, 53 with an age | Second size check. The field is called "endowment": confirm it includes past production before use |
| `ama:MineralOccurrences` | All occurrences, with a location accuracy in metres | 193,651 in Australia; 79,806 with gold in the Yilgarn; 49,217 of those located to 500 m or better | Mostly the state's own sites again (IDs look like MINEDEX codes). Useful for the accuracy field only |
| `ama:MineralOccurrencesDiscoveryAndExploration` | Discovery year and method | 1,924 in Australia, 135 in WA, **none in the Yilgarn** | Not useful here |

Fetch: `...wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=<layer>&outputFormat=application/json&cql_filter=...`

#### Ready-made national grids by web coverage service
These can be cut to any box. Pattern for grids in latitude and longitude:
`https://services.ga.gov.au/gis/<service>/wcs?service=WCS&version=2.0.1&request=GetCoverage&coverageId=<id>&format=image/tiff&subset=Lat(S,N)&subset=Long(W,E)`
For grids in Australian Albers use `subset=E(xmin,xmax)&subset=N(ymin,ymax)`.
Each grid below was tested with a 0.2-degree window at Kalgoorlie and returned real values. Large windows were not tested; fetch box by box.

| Data | Service and coverage id | Cell | Whole-file size | Note |
|---|---|---|---|---|
| National conductivity, 0-4 m and 30 m deep (2023) | `machine-learning-models`: `ml_nat_conductivity__national_30m_conductivity_prediction_median`, `..._0_4m_...`, `..._covariate_shift` | 80 m | 16.7 GB and 16.9 GB zips (exact) | A model trained on airborne electromagnetic lines, not a direct survey. The "covariate shift" grid shows where it is guessing |
| Bedrock outcrop probability (2026) | `machine-learning-models`: `ml_bedrock_outcrop__australia_bedrock_probability` | 20 m | Not listed. The page offers a 21 MB zip labelled "Model"; the grid itself was only seen through this service | Cover proxy |
| Major oxides in surface rock and soil (2023) | `machine-learning-models`: `ml_oxides__<oxide>_prediction_median` (10 oxides) | 80 m | About 11-13 GB each (iron: 12.8 GB exact) | Predicted, not measured |
| Radiometrics with gaps filled (2026) | `machine-learning-models`: `ml__radmap_2026_filtered_DL_pctk`, `_ppmth`, `_ppmu` | 100 m | 12.2 GB zip (exact) | Small gain over the 2019 grids already held |
| Lead isotope maps | `geochronology-isotopes`: `isotope__pbpb_mu_grid`, `_kappa_`, `_omega_`, `_model_age_` | 0.01 degree | Not listed | Drawn from few samples. Same caution as the neodymium map |
| Neodymium maps, 2024 update | `geochronology-isotopes`: `isotope__smnd_t2dm_grid_july_2024`, `_epsilon_`, `_residence_time_` | 0.01 degree | Not listed | Newer than the 2013 map in the project |
| Rock age maps (2026) | `geochronology-isotopes`: `isotope__geochron_magmatic_age_grid_august_2026`, `..._metamorphic_age_grid_aug_2026` | 0.01 degree | Not listed | Exploratory |
| Lead isotopes in soil (2023) | `geochronology-isotopes`: `isotope__pb207pb204_regolith_grid_dec23` and four more | 0.14 degree | Not listed | Very coarse |
| Depth to basement, OZ SEEBASE 2021 | `eggs`: `eggs__OZSEEBASE_2021_Depth_to_Basement_Grid_Geognostics` | 0.0045 degree | Not listed | Little use: at Kalgoorlie the sediment-thickness grid is empty because basement is at the surface |
| Deep lithosphere model (2023) | `lithospheric-mantle`: `litmod2__LAB_depth_med`, `litmod2__crust_props_depth_layer3_med` | 1 degree | 0.4 MB zip (exact) | Far too coarse for 500 m cells |

Not for WA: hafnium isotope grids cover only 128.4-139.8 E. The cover-thickness grids named "Base Cenozoic" and similar cover only 131.4-145.2 E. The 2022 conductivity grids cover only north of 24 S.

#### Files
| Data | Link opened | Format | Size (exact) | Note |
|---|---|---|---|---|
| Gravity and magnetic derivatives made for machine learning (2024) | `https://d28rz98at9flks.cloudfront.net/149130/149130_05_0.tif` and four more on the catalogue page | Cloud-optimised GeoTIFF, 80 m, Albers | 8-14 GB each | Can be read by window without downloading (tested). The page links 5 of the 86 grids; a manifest lists the rest |
| Surface Geology of Australia 1:1M (2012) | `https://d28rz98at9flks.cloudfront.net/74619/74619_1M_shapefiles.zip`; also `https://services.ga.gov.au/gis/rest/services/GA_Surface_Geology/MapServer` | Shapefile; map service | 910 MB (shapefile), 351 MB (geodatabase) | 6,268 polygons and 1,278 faults in the main box. Layer 13 of the service is a 1:5M metamorphic grade map (51 polygons in the main box) |
| Major Crustal Boundaries of Australia 2024, 2D and 3D | `https://d28rz98at9flks.cloudfront.net/149663/149663_00_0.ZIP`, `https://d28rz98at9flks.cloudfront.net/150008/150008_00_1.zip` | GIS files | 0.8 MB and 15.5 MB | The project has the WA 2021 version. The 3D file adds the dip of each boundary |
| National Geochemical Survey of Australia | `https://d28rz98at9flks.cloudfront.net/82869/Rec2011_020_110706.csv` | CSV | 4.8 MB | 1,315 sites in Australia, 202 in the Yilgarn, 8 to 21 per study box. Too sparse for cells. Gold by three methods |
| Isostatic gravity grids made with seismic Moho grids | `https://d28rz98at9flks.cloudfront.net/145984/145984_00_0.zip` | Grids | 4.0 GB | Not opened, so it is not known if the Moho grids themselves are inside. Low value |
| Lead isotope data package (2019) | `https://d28rz98at9flks.cloudfront.net/127263/Rec2019_001_data.zip` | Tables | 0.8 MB | Points behind the lead maps |
| Whole-rock chemistry, WA (OZCHEM) | `https://d28rz98at9flks.cloudfront.net/65464/65464_wa.zip` | Not opened | 2.0 MB | Rock samples, not soil. Low value |

#### Airborne electromagnetics (AusAEM)
All lines are about 20 km apart, so these are sections along lines, not maps. They cannot fill 500 m cells. The national conductivity grid above is the gridded product built from them.

| Survey | Link opened | Size (exact) |
|---|---|---|
| Eastern Goldfields and East Yilgarn (2021) | `https://d28rz98at9flks.cloudfront.net/144621/144621_00_0.zip` | 4.54 GB |
| Murchison (2022), GA conductivity sections | `https://d28rz98at9flks.cloudfront.net/146345/06_AusAEM_WA_Murchison_GA_layer_earth_inversion.zip` | 2.30 GB |
| Southwest and Albany (2021), GA conductivity sections | `https://d28rz98at9flks.cloudfront.net/146042/06_AusAEM_WA_SouthWest_Albany_GA_layer_earth_inversion.zip` | 1.63 GB |
| Earaheedy and Desert Strip (2021), GA conductivity sections | `https://d28rz98at9flks.cloudfront.net/145265/GA_layer_earth_inversion.zip` | 1.78 GB |
| Flight-line shapefiles for the last three | `.../146345/03_AusAEM_WA_Murchison__KML%26Shapefiles.zip`, `.../146042/03_AusAEM_WA_SouthWest_Albany__KML%26Shapefiles.zip`, `.../145265/Shapefiles.zip` | 3.5, 2.6, 2.6 MB |
| Probabilistic inversion of AusAEM, phases 1 and 2 | `.../149375/149375_01_0.zip`, `.../150339/150339_01_0.zip` | 198 MB, 170 MB. Cover over the Yilgarn was not checked |

#### Magnetotellurics and Moho
- No ready resistivity model over the Yilgarn was found. GA's magnetotelluric site list has 830 sites and none in WA. GA's "AusLAMP Western Australia" release is only site locations (0.28 MB) and processed station files (0.17 MB): `https://d28rz98at9flks.cloudfront.net/149416/149416_00_0.zip`.
- The Western Australian Moho 2021 (state product, CC BY 4.0) is listed at `https://catalogue.data.wa.gov.au/dataset/moho-2021-dmirs-083`. It is a contour map built on a half-degree grid. The download page was not opened. Low value.

### 4. Digital Earth Australia open bucket
Bucket: `https://dea-public-data.s3.ap-southeast-2.amazonaws.com/` (region ap-southeast-2). The bucket's readme says the data is CC BY 4.0 and warns that downloads from outside AWS Sydney may one day need an AWS account that pays for transfer.

Tiles for 116-125 E, 34-25 S:

| Data | Path | Tiling | Size checked |
|---|---|---|---|
| Sentinel-2 barest earth, 10 m, 10 bands, 2017-2020 | `bare-earth/summary/s2_barest_earth/<SHEET>/s2be-<SHEET>.tif` | One file per 1:250,000 map sheet: SG50, SG51, SH50, SH51, SI50, SI51 (for example SH5109 is Kalgoorlie). About 62 sheets | SH5109: 2.65 GB. Reads by window |
| Landsat barest earth, 30 years, 25 m, 6 bands | `bare-earth/summary/v2.1.2/combined/x_<X>/y_<Y>/be-landsat-30years_<X>_<Y>_<band>.tif` | 100 km Albers tiles, x -16 to -7, y -39 to -28 (109 tiles). Kalgoorlie is x_-10/y_-34 | One tile: 171 MB |
| Landsat 8 and 9 yearly geomedian, 30 m, 2013-2025 | `derivative/ga_ls8cls9c_gm_cyear_3/4-0-0/x<XX>/y<YY>/<YEAR>--P1Y/` | Tiles x29-x39, y32-y43 (116 tiles). Kalgoorlie is x35/y36 | One tile-year: 239 MB |
| Fractional cover yearly percentiles (bare soil, green, dry plants) | `derivative/ga_ls_fc_pc_cyear_3/4-0-0/x<XX>/y<YY>/<YEAR>--P1Y/` | Same tiles | One tile-year: 57 MB |
| Multi-scale topographic position | `multi-scale-topographic-position/v1.0.1/lon_<LON>/lat_<LAT>/MSTP_<LON>_<LAT>_{local,intermediate,regional}.tif` | 1-degree tiles | One tile: 4.4 MB |
| SRTM-derived 1-second elevation: raw, smoothed, water-enforced | `projects/elevation/ga_srtm_dem1sv1_0/dem1sv1_0.tif`, `dems1sv1_0.tif`, `demh1sv1_0.tif` | One national file each | 34.5, 38.3, 38.4 GB. Reads by window (tested) |

The two tile grids are in `derivative/ga_summary_grid_landsat_c3.geojson` and `geomedian-australia/v2.1.0/albers_grid.geojson`.

Why the SRTM heights matter: they were measured in February 2000. The Copernicus heights the project uses were measured later and include newer pits and waste dumps.

### 5. Other satellite and elevation sources
These add little beyond section 4.

| Data | Link opened | Access | Note |
|---|---|---|---|
| Sentinel-2 L2A scenes | Search: `https://earth-search.aws.element84.com/v1/search`, collection `sentinel-2-l2a`. Files such as `https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/51/J/UF/2023/12/S2B_51JUF_20231211_0_L2A/B12.tif` | Open, no account | 54 scenes under 5% cloud over Kalgoorlie in 2023. One band is 60-231 MB. Only needed for a custom composite. Licence terms not read |
| Landsat 8 and 9 scenes | Same search, collection `landsat-c2-l2` | Needs an AWS account that pays for transfer. A direct request was refused | Use the DEA products instead |
| SRTM 1-degree tiles | `https://elevation-tiles-prod.s3.amazonaws.com/skadi/S31/S31E121.hgt.gz` | Open | 6.3 MB per tile. The GA version in section 4 is cleaner. Licence terms not read |

### 6. Global deposit lists

| Data | Link | Result |
|---|---|---|
| USGS Mineral Resources Data System | `https://mrdata.usgs.gov/mrds/` | **Not checked.** The site refused automated access. A USGS record at `https://www.sciencebase.gov/catalog/item/5d712a5ae4b0c4f70cfd4e54` says it has 304,643 records, worldwide but centred on the United States. Open it in a browser |
| Major mineral deposits of the world (USGS list, copy on Zenodo) | `https://zenodo.org/api/records/3747876/files/ore_deposits.csv/content` | 0.3 MB, 3,168 deposits, CC BY 4.0. Only 5 Australian gold rows and no size field. Not useful |
| Geological Survey of Canada world gold deposit file | `https://doi.org/10.4095/220379` | **Not checked.** The link led to the Canadian repository, which was offline. The title is from memory, so confirm it before relying on it |

No open global list of orogenic gold deposits with type and size was found. For Australia, GA's deposit layers in section 3 do this job.

### 7. CSIRO Data Access Portal
All are CC BY 4.0 and public. File lists: `https://data.csiro.au/dap/ws/v2/collections/<number>/data`.

| Data | Landing page | File and size | What is in it (file opened) |
|---|---|---|---|
| Laterite geochemistry compilation (2025) | `https://data.csiro.au/collection/csiro:64823` (number 68171) | `main_data_formatted_2025-04-16.xlsx`, 1.4 MB | 7,993 samples with latitude and longitude. 3,979 have a gold value. By box: murchison 1,542 (939 with gold), southern_cross 1,524 (1,007), south west 1,468 (353), agnew_wiluna 429 (426), main 1 |
| Groundwater chemistry, north Yilgarn (M414) | `https://data.csiro.au/collection/csiro:17912` (number 32639) | `M414Hydrogeo.xlsx`, 2.7 MB | 3,121 samples. Gold measured in 678. By box: murchison 1,269, agnew_wiluna 935, main 474, Plutonic-Marymia 65 |
| Groundwater chemistry, Capricorn | `https://data.csiro.au/collection/csiro:41262` (number 44800) | `Hydrogeochemistry_of_the_Capricorn.xlsx`, 1.8 MB | 1,035 samples, all with gold. 103 in the Plutonic-Marymia box |
| Groundwater chemistry in the Yilgarn (older report 99) | `https://data.csiro.au/collection/csiro:35411` (number 65358) | `LEME_21R.txt`, 0.2 MB | Named by mine site, with no coordinates. Hard to use |
| Laterite, older CSIRO-AGE file | `https://data.csiro.au/collection/csiro:18074` | `.xls`, 5.3 MB, not opened | About 8,000 samples, 1980-1986. Probably overlaps the 2025 compilation |
| Capricorn airborne electromagnetic survey 2013 | `https://data.csiro.au/collection/csiro:45927` | Grids zip 7.5 MB; line data up to 2.7 GB | Reaches 120.0 E, so it covers most of the fresh district. Not opened |
| Capricorn expert prospectivity maps | `https://data.csiro.au/collection/csiro:36617` | 3,457 files, 14.3 GB. "Southern_Basins" folder 2.9 GB | Gold maps seen by name in the Ashburton folder. Not checked for the fresh district |
| Ultrafine soil method (M462) | `https://data.csiro.au/collection/csiro:36621` | `M462FinalDataRelease.xlsx`, 0.8 MB, not opened | Test sites, not a regional survey |

A search of the portal for calcrete gold returned nothing usable.

These spreadsheets are measured gold away from mines, so they suit the "measured gold" check. Sampling was denser where explorers were interested, so they should not be model inputs without a bias test.

### 8. Needed from others
- Reading the CSIRO `.xlsx` files in project code needs `openpyxl`, which is not installed. The old `.xls` file would need `xlrd`.
- Suggested new entries for `configs/datasets.yaml`: the items in section 1.

---

## More public data: what was found (2026-12-29)

### Added or being tested
| Data | Source | Licence | Note |
|---|---|---|---|
| Regolith, dyke suites, crustal boundaries | WA state map service | CC BY 4.0 | Mine-pit class blanked |
| Ten more magnetic and gravity enhancements | Geoscience Australia, NCI archive | CC BY 4.0 | |
| Norseman, Southern Cross, Murchison, Agnew-Wiluna | Same sources as the original region | CC BY 4.0 | Last one is the locked test |
| Mafic granites and syenites, whole Yilgarn | Geoscience Australia 3D Kalgoorlie model, NCI archive | CC BY 3.0 AU | High- and low-calcium types left out: many outlines are incomplete |

### Opened on 2026-12-29 after network access was approved
| Data | Licence | Use |
|---|---|---|
| 40 m magnetics of WA, 2026 version | CC BY 4.0 | Being downloaded, about 29 GB in four files. Company lines are closer together near known gold, so line spacing is tested as a control |
| Neodymium crust-age map | CC BY 4.0 | Exploratory feature |
| Federal gold targeting maps, eastern Yilgarn (2010) | CC BY 4.0 | Benchmark. Greenstone depth used as an exploratory feature |
| National deposit sizes | CC BY 4.0 | Label weights and checks. Reported resources, so mined-out gold is mostly missing |
| Announced drill results, 2001 to 2024 | CC BY 4.0 | Check on later drilling |

### Still needed
| Data | Why it matters | How |
|---|---|---|
| Full state drillhole and assay database | Real gold grades and pathfinder chemistry. The strongest possible test | Look in a browser on dasc.dmirs.wa.gov.au first: department pages describe a full download under the statewide datasets. Otherwise email the WAMEX enquiries address. Neither was confirmed on the pages themselves, only through search results |
| CSIRO laterite compilation (collection 64823) | More soil chemistry | Files are not released. Needs a request to CSIRO |

### Checked and rejected
| Data | Reason |
|---|---|
| 20 m and 40 m magnetics, NCI copy | Licence there is non-commercial. The state catalogue lists the current version as CC BY 4.0 |
| 1:100,000 geology | Covers 40% of the land but 57% of known gold cells: mapping followed discovery |
| Discovery year from exploration reports | Abstracts are cut at 250 characters. Only 165 of 530 deposits could be dated |
| Discovery year from first drilling | Records are sparse before the 1990s, so older finds look too recent |
| Metamorphic grade, 3D Kalgoorlie model | Points cover only the Kalgoorlie area. The craton-wide file has lines without grades |
| National deposit file, 3D Kalgoorlie model | Positions only, no sizes |
| WA-Array seismic, magnetotelluric archive | Raw recordings, or no surveys over this area. No ready-made map |
| Dead tenements, historical exploration activity | Record where people looked, not where gold is |
| CSIRO laterite database, report 188 | Gold is below detection in 98% of samples tested at 5 ppb, and few samples fall in the Eastern Goldfields |
| Lamprophyre points in the federal gold maps | These rocks are often logged in mines, so they can mark mining |
