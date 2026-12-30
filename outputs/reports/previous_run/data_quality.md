# Data quality report

Raw files are unchanged. Outliers are kept. Flags mark problems.

## minedex

- source: minedex
- rows: 12336
- exact_duplicates_removed: 0
- duplicate_record_ids: 0
- null_share (top 8): proj_code 1.2%, proj_title 1.2%, site_commo 0.2%, target_com 0.2%, commodity 0.2%
- coordinate_flags: ok=12336
- shared_coordinates: 2646
- record_class: mine=7420, infrastructure_or_surface_working=2672, occurrence_or_prospect=1509, confirmed_deposit=735
- gold_by_class: mine=6758, infrastructure_or_surface_working=2084, occurrence_or_prospect=1092, confirmed_deposit=530

## surface_geochemistry

- source: gswa_geochemistry
- rows: 14270
- exact_duplicates_removed: 0
- duplicate_record_ids: 0
- null_share (top 8): siteno 40.0%, reliability 0.3%
- coordinate_flags: ok=14270
- shared_coordinates: 9695

| Element | Detected | Below detection | Not measured |
|---|---|---|---|
| au | 8947 | 2839 | 2484 |
| as | 10514 | 1676 | 2080 |
| sb | 9029 | 2871 | 2370 |
| ag | 4350 | 7791 | 2129 |
| cu | 12376 | 502 | 1392 |
| w | 9209 | 2302 | 2759 |
| bi | 8684 | 3154 | 2432 |
| te | 1711 | 8282 | 4277 |
| hg | 20 | 72 | 14178 |
| s | 3032 | 1262 | 9976 |
| pb | 10477 | 2415 | 1378 |
| zn | 12794 | 61 | 1415 |

- sampletype: Drill=6697, Outcr=5626, Regol=1947

## geological_units

- source: bedrock_500k
- rows: 1705
- exact_duplicates_removed: 0
- duplicate_record_ids: 0
- null_share (top 8): 
- geometries_repaired: 0
- lith_class: mafic_volcanic=356, ultramafic=346, mafic_intrusive=305, granite=206, felsic_volcanic=190, sedimentary=136, gneiss=57, bif_chert=44, dyke_proterozoic=32, syenite=20, late_basin=8, cover_other=5

## geological_faults

- source: linear_structures_500k
- rows: 860
- exact_duplicates_removed: 0
- duplicate_record_ids: 0
- null_share (top 8): code 100.0%, dip_est 100.0%, dip_dir 100.0%, plunge_est 100.0%, plunge_dir 100.0%, max_age_ev 100.0%, min_age_ev 100.0%, name 92.1%
- geometries_repaired: 0
- structure_class: fault=683, fold=118, major_fault=59

## drillhole_collars

- source: open_file_drillholes
- rows: 1182214
- exact_duplicates_removed: 0
- duplicate_record_ids: 0
- null_share (top 8): maxdepth 1.9%, target_commodity 0.0%
- coordinate_flags: ok=1182214
- shared_coordinates: 363618
- depth_flags: ok=1156922, missing=22102, non_positive=3130, implausible_over_4000m=60
- repeated_collarid: 0
- period_from_years: 0.0=1971, 0.05=1993, 0.5=2005, 0.95=2018, 1.0=2026

## geophysical_metadata

- source: magix_survey_areas
- rows: 709
- exact_duplicates_removed: 0
- duplicate_record_ids: 0
- null_share (top 8): tags 99.9%, ga_proj_no 98.0%, gswa_comments 89.8%, systems 78.3%, source_ref 72.2%, data_source 41.3%, thumbnail_filename 32.0%, release_date 23.1%
- geometries_repaired: 0
