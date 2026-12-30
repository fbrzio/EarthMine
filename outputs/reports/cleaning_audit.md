# Cleaning audit

Each rule is re-derived from the raw download by a second route and compared with the cleaned table.

**161 checks passed, 0 failed** across 7 area(s).

| Area | Table | Check | Result | Detail |
|---|---|---|---|---|
| main | deposits | no raw record lost or duplicated | pass | raw 12336, deposits 8155, occurrences 4181 |
| main | deposits | every point lies inside the download box | pass | 0 outside |
| main | deposits | lon/lat columns equal the geometry | pass |  |
| main | deposits | map position agrees with the published latitude/longitude within 30 m | pass | largest gap 2.1 m, 0 sites over 30 m |
| main | deposits | training labels hold only gold mines and deposits, no dumps or tailings | pass | 7288 label sites in 1000 systems, 0 wrong |
| main | deposits | mine/deposit count matches a recount from the raw file | pass | cleaned 8155, recount 8155 |
| main | geochemistry | no raw sample lost or duplicated | pass | raw 14270, cleaned 14270 |
| main | geochemistry | every point lies inside the download box | pass | 0 outside |
| main | geochemistry | lon/lat columns equal the geometry | pass |  |
| main | geochemistry | map position agrees with the published dlat/dlong within 30 m | pass | largest gap 2.1 m |
| main | geochemistry | assay decoding re-derived from raw for 12 elements (values, limits, qualifiers) | pass | all equal |
| main | geochemistry | missing gold is never stored as zero | pass | 0 zeros |
| main | geology | no map unit lost | pass | raw 1705, cleaned 1705 |
| main | geology | every unit has one of the 12 rock classes | pass |  |
| main | geology | all shapes valid after repair | pass | 0 repaired |
| main | geology | under 2% of the land is Archean rock left unclassified | pass | 0.00%:  |
| main | geology | map units do not overlap each other (under 0.1%) | pass | 0.000% overlap |
| main | structures | no structure lost | pass | raw 860, cleaned 860 |
| main | structures | fault count matches a recount from the raw names | pass | {'fault': 683, 'fold': 118, 'major_fault': 59} |
| main | drillholes | every collar lies inside the download box | pass | 0 outside |
| main | drillholes | collar ids are unique | pass | 1182214 collars |
| main | drillholes | depths flagged ok are between 0 and 4000 m | pass | {'ok': 1156922, 'missing': 22102, 'non_positive': 3130, 'implausible_over_4000m': 60} |
| main | drillholes | report years are plausible (1900 to this year) | pass | 1971 to 2026, 0 undated |
| norseman | deposits | no raw record lost or duplicated | pass | raw 1112, deposits 695, occurrences 417 |
| norseman | deposits | every point lies inside the download box | pass | 0 outside |
| norseman | deposits | lon/lat columns equal the geometry | pass |  |
| norseman | deposits | map position agrees with the published latitude/longitude within 30 m | pass | largest gap 1.8 m, 0 sites over 30 m |
| norseman | deposits | training labels hold only gold mines and deposits, no dumps or tailings | pass | 598 label sites in 73 systems, 0 wrong |
| norseman | deposits | mine/deposit count matches a recount from the raw file | pass | cleaned 695, recount 695 |
| norseman | geochemistry | no raw sample lost or duplicated | pass | raw 2105, cleaned 2105 |
| norseman | geochemistry | every point lies inside the download box | pass | 0 outside |
| norseman | geochemistry | lon/lat columns equal the geometry | pass |  |
| norseman | geochemistry | map position agrees with the published dlat/dlong within 30 m | pass | largest gap 1.8 m |
| norseman | geochemistry | assay decoding re-derived from raw for 12 elements (values, limits, qualifiers) | pass | all equal |
| norseman | geochemistry | missing gold is never stored as zero | pass | 0 zeros |
| norseman | geology | no map unit lost | pass | raw 381, cleaned 381 |
| norseman | geology | every unit has one of the 12 rock classes | pass |  |
| norseman | geology | all shapes valid after repair | pass | 0 repaired |
| norseman | geology | under 2% of the land is Archean rock left unclassified | pass | 0.00%:  |
| norseman | geology | map units do not overlap each other (under 0.1%) | pass | 0.000% overlap |
| norseman | structures | no structure lost | pass | raw 276, cleaned 276 |
| norseman | structures | fault count matches a recount from the raw names | pass | {'fault': 205, 'major_fault': 46, 'fold': 25} |
| norseman | drillholes | every collar lies inside the download box | pass | 0 outside |
| norseman | drillholes | collar ids are unique | pass | 113742 collars |
| norseman | drillholes | depths flagged ok are between 0 and 4000 m | pass | {'ok': 112967, 'missing': 651, 'non_positive': 124} |
| norseman | drillholes | report years are plausible (1900 to this year) | pass | 1968 to 2026, 0 undated |
| southern_cross | deposits | no raw record lost or duplicated | pass | raw 2255, deposits 1343, occurrences 912 |
| southern_cross | deposits | every point lies inside the download box | pass | 0 outside |
| southern_cross | deposits | lon/lat columns equal the geometry | pass |  |
| southern_cross | deposits | map position agrees with the published latitude/longitude within 30 m | pass | largest gap 1.9 m, 0 sites over 30 m |
| southern_cross | deposits | training labels hold only gold mines and deposits, no dumps or tailings | pass | 1096 label sites in 168 systems, 0 wrong |
| southern_cross | deposits | mine/deposit count matches a recount from the raw file | pass | cleaned 1343, recount 1343 |
| southern_cross | geochemistry | no raw sample lost or duplicated | pass | raw 1273, cleaned 1273 |
| southern_cross | geochemistry | every point lies inside the download box | pass | 0 outside |
| southern_cross | geochemistry | lon/lat columns equal the geometry | pass |  |
| southern_cross | geochemistry | map position agrees with the published dlat/dlong within 30 m | pass | largest gap 1.9 m |
| southern_cross | geochemistry | assay decoding re-derived from raw for 12 elements (values, limits, qualifiers) | pass | all equal |
| southern_cross | geochemistry | missing gold is never stored as zero | pass | 0 zeros |
| southern_cross | geology | no map unit lost | pass | raw 481, cleaned 481 |
| southern_cross | geology | every unit has one of the 12 rock classes | pass |  |
| southern_cross | geology | all shapes valid after repair | pass | 0 repaired |
| southern_cross | geology | under 2% of the land is Archean rock left unclassified | pass | 0.00%:  |
| southern_cross | geology | map units do not overlap each other (under 0.1%) | pass | -0.000% overlap |
| southern_cross | structures | no structure lost | pass | raw 287, cleaned 287 |
| southern_cross | structures | fault count matches a recount from the raw names | pass | {'fault': 225, 'major_fault': 31, 'fold': 31} |
| southern_cross | drillholes | every collar lies inside the download box | pass | 0 outside |
| southern_cross | drillholes | collar ids are unique | pass | 137409 collars |
| southern_cross | drillholes | depths flagged ok are between 0 and 4000 m | pass | {'ok': 133397, 'missing': 3763, 'non_positive': 249} |
| southern_cross | drillholes | report years are plausible (1900 to this year) | pass | 1971 to 2026, 0 undated |
| murchison | deposits | no raw record lost or duplicated | pass | raw 5925, deposits 3816, occurrences 2109 |
| murchison | deposits | every point lies inside the download box | pass | 0 outside |
| murchison | deposits | lon/lat columns equal the geometry | pass |  |
| murchison | deposits | map position agrees with the published latitude/longitude within 30 m | pass | largest gap 1.9 m, 0 sites over 30 m |
| murchison | deposits | training labels hold only gold mines and deposits, no dumps or tailings | pass | 3386 label sites in 441 systems, 0 wrong |
| murchison | deposits | mine/deposit count matches a recount from the raw file | pass | cleaned 3816, recount 3816 |
| murchison | geochemistry | no raw sample lost or duplicated | pass | raw 6315, cleaned 6315 |
| murchison | geochemistry | every point lies inside the download box | pass | 0 outside |
| murchison | geochemistry | lon/lat columns equal the geometry | pass |  |
| murchison | geochemistry | map position agrees with the published dlat/dlong within 30 m | pass | largest gap 2.0 m |
| murchison | geochemistry | assay decoding re-derived from raw for 12 elements (values, limits, qualifiers) | pass | all equal |
| murchison | geochemistry | missing gold is never stored as zero | pass | 0 zeros |
| murchison | geology | no map unit lost | pass | raw 1160, cleaned 1160 |
| murchison | geology | every unit has one of the 12 rock classes | pass |  |
| murchison | geology | all shapes valid after repair | pass | 0 repaired |
| murchison | geology | under 2% of the land is Archean rock left unclassified | pass | 0.00%:  |
| murchison | geology | map units do not overlap each other (under 0.1%) | pass | -0.000% overlap |
| murchison | structures | no structure lost | pass | raw 711, cleaned 711 |
| murchison | structures | fault count matches a recount from the raw names | pass | {'fault': 595, 'fold': 67, 'major_fault': 49} |
| murchison | drillholes | every collar lies inside the download box | pass | 0 outside |
| murchison | drillholes | collar ids are unique | pass | 318049 collars |
| murchison | drillholes | depths flagged ok are between 0 and 4000 m | pass | {'ok': 312294, 'missing': 4975, 'non_positive': 780} |
| murchison | drillholes | report years are plausible (1900 to this year) | pass | 1971 to 2025, 0 undated |
| agnew_wiluna | deposits | no raw record lost or duplicated | pass | raw 2368, deposits 1309, occurrences 1059 |
| agnew_wiluna | deposits | every point lies inside the download box | pass | 0 outside |
| agnew_wiluna | deposits | lon/lat columns equal the geometry | pass |  |
| agnew_wiluna | deposits | map position agrees with the published latitude/longitude within 30 m | pass | largest gap 1.8 m, 0 sites over 30 m |
| agnew_wiluna | deposits | training labels hold only gold mines and deposits, no dumps or tailings | pass | 1115 label sites in 270 systems, 0 wrong |
| agnew_wiluna | deposits | mine/deposit count matches a recount from the raw file | pass | cleaned 1309, recount 1309 |
| agnew_wiluna | geochemistry | no raw sample lost or duplicated | pass | raw 5474, cleaned 5474 |
| agnew_wiluna | geochemistry | every point lies inside the download box | pass | 0 outside |
| agnew_wiluna | geochemistry | lon/lat columns equal the geometry | pass |  |
| agnew_wiluna | geochemistry | map position agrees with the published dlat/dlong within 30 m | pass | largest gap 1.9 m |
| agnew_wiluna | geochemistry | assay decoding re-derived from raw for 12 elements (values, limits, qualifiers) | pass | all equal |
| agnew_wiluna | geochemistry | missing gold is never stored as zero | pass | 0 zeros |
| agnew_wiluna | geology | no map unit lost | pass | raw 553, cleaned 553 |
| agnew_wiluna | geology | every unit has one of the 12 rock classes | pass |  |
| agnew_wiluna | geology | all shapes valid after repair | pass | 0 repaired |
| agnew_wiluna | geology | under 2% of the land is Archean rock left unclassified | pass | 0.00%:  |
| agnew_wiluna | geology | map units do not overlap each other (under 0.1%) | pass | -0.000% overlap |
| agnew_wiluna | structures | no structure lost | pass | raw 162, cleaned 162 |
| agnew_wiluna | structures | fault count matches a recount from the raw names | pass | {'fault': 143, 'fold': 10, 'major_fault': 9} |
| agnew_wiluna | drillholes | every collar lies inside the download box | pass | 0 outside |
| agnew_wiluna | drillholes | collar ids are unique | pass | 341812 collars |
| agnew_wiluna | drillholes | depths flagged ok are between 0 and 4000 m | pass | {'ok': 334985, 'missing': 5714, 'non_positive': 1113} |
| agnew_wiluna | drillholes | report years are plausible (1900 to this year) | pass | 1983 to 2026, 0 undated |
| plutonic_peak_hill | deposits | no raw record lost or duplicated | pass | raw 1128, deposits 446, occurrences 682 |
| plutonic_peak_hill | deposits | every point lies inside the download box | pass | 0 outside |
| plutonic_peak_hill | deposits | lon/lat columns equal the geometry | pass |  |
| plutonic_peak_hill | deposits | map position agrees with the published latitude/longitude within 30 m | pass | largest gap 2.0 m, 0 sites over 30 m |
| plutonic_peak_hill | deposits | training labels hold only gold mines and deposits, no dumps or tailings | pass | 332 label sites in 82 systems, 0 wrong |
| plutonic_peak_hill | deposits | mine/deposit count matches a recount from the raw file | pass | cleaned 446, recount 446 |
| plutonic_peak_hill | geochemistry | no raw sample lost or duplicated | pass | raw 2616, cleaned 2616 |
| plutonic_peak_hill | geochemistry | every point lies inside the download box | pass | 0 outside |
| plutonic_peak_hill | geochemistry | lon/lat columns equal the geometry | pass |  |
| plutonic_peak_hill | geochemistry | map position agrees with the published dlat/dlong within 30 m | pass | largest gap 2.1 m |
| plutonic_peak_hill | geochemistry | assay decoding re-derived from raw for 12 elements (values, limits, qualifiers) | pass | all equal |
| plutonic_peak_hill | geochemistry | missing gold is never stored as zero | pass | 0 zeros |
| plutonic_peak_hill | geology | no map unit lost | pass | raw 404, cleaned 404 |
| plutonic_peak_hill | geology | every unit has one of the 12 rock classes | pass |  |
| plutonic_peak_hill | geology | all shapes valid after repair | pass | 0 repaired |
| plutonic_peak_hill | geology | under 2% of the land is Archean rock left unclassified | pass | 0.00%:  |
| plutonic_peak_hill | geology | map units do not overlap each other (under 0.1%) | pass | -0.000% overlap |
| plutonic_peak_hill | structures | no structure lost | pass | raw 614, cleaned 614 |
| plutonic_peak_hill | structures | fault count matches a recount from the raw names | pass | {'fault': 406, 'major_fault': 129, 'fold': 79} |
| plutonic_peak_hill | drillholes | every collar lies inside the download box | pass | 0 outside |
| plutonic_peak_hill | drillholes | collar ids are unique | pass | 141167 collars |
| plutonic_peak_hill | drillholes | depths flagged ok are between 0 and 4000 m | pass | {'ok': 139760, 'non_positive': 892, 'missing': 511, 'implausible_over_4000m': 4} |
| plutonic_peak_hill | drillholes | report years are plausible (1900 to this year) | pass | 1967 to 2024, 0 undated |
| ravensthorpe | deposits | no raw record lost or duplicated | pass | raw 590, deposits 411, occurrences 179 |
| ravensthorpe | deposits | every point lies inside the download box | pass | 0 outside |
| ravensthorpe | deposits | lon/lat columns equal the geometry | pass |  |
| ravensthorpe | deposits | map position agrees with the published latitude/longitude within 30 m | pass | largest gap 1.8 m, 0 sites over 30 m |
| ravensthorpe | deposits | training labels hold only gold mines and deposits, no dumps or tailings | pass | 171 label sites in 19 systems, 0 wrong |
| ravensthorpe | deposits | mine/deposit count matches a recount from the raw file | pass | cleaned 411, recount 411 |
| ravensthorpe | geochemistry | no raw sample lost or duplicated | pass | raw 325, cleaned 325 |
| ravensthorpe | geochemistry | every point lies inside the download box | pass | 0 outside |
| ravensthorpe | geochemistry | lon/lat columns equal the geometry | pass |  |
| ravensthorpe | geochemistry | map position agrees with the published dlat/dlong within 30 m | pass | largest gap 1.8 m |
| ravensthorpe | geochemistry | assay decoding re-derived from raw for 12 elements (values, limits, qualifiers) | pass | all equal |
| ravensthorpe | geochemistry | missing gold is never stored as zero | pass | 0 zeros |
| ravensthorpe | geology | no map unit lost | pass | raw 117, cleaned 117 |
| ravensthorpe | geology | every unit has one of the 12 rock classes | pass |  |
| ravensthorpe | geology | all shapes valid after repair | pass | 0 repaired |
| ravensthorpe | geology | under 2% of the land is Archean rock left unclassified | pass | 0.00%:  |
| ravensthorpe | geology | map units do not overlap each other (under 0.1%) | pass | -0.000% overlap |
| ravensthorpe | structures | no structure lost | pass | raw 227, cleaned 227 |
| ravensthorpe | structures | fault count matches a recount from the raw names | pass | {'fault': 180, 'major_fault': 32, 'fold': 15} |
| ravensthorpe | drillholes | every collar lies inside the download box | pass | 0 outside |
| ravensthorpe | drillholes | collar ids are unique | pass | 40947 collars |
| ravensthorpe | drillholes | depths flagged ok are between 0 and 4000 m | pass | {'ok': 39483, 'missing': 1463, 'non_positive': 1} |
| ravensthorpe | drillholes | report years are plausible (1900 to this year) | pass | 1994 to 2024, 0 undated |

## Notes for a person to judge

- **main / deposits / gold label sites by subtype:** {'Unspecified': 5896, 'Openpit': 1172, 'Decline': 127, 'Shaft': 80, 'Shallow workings': 9, 'Costean/Trench': 3, 'Stope': 1}
- **main / deposits / label sites sharing an exact position with another:** 1754 of 7288 (several records of one site; they fall in one cell and one system)
- **main / geochemistry / assay summary:** {'au': {'detected': 8947, 'below_limit': 2839, 'not_measured': 2484, 'max_ppm': 800.0}, 'as': {'detected': 10514, 'below_limit': 1676, 'not_measured': 2080, 'max_ppm': 39639.0}, 'sb': {'detected': 9029, 'below_limit': 2871, 'not_measured': 2370, 'max_ppm': 1836.77001953}, 'ag': {'detected': 4350, 'below_limit': 7791, 'not_measured': 2129, 'max_ppm': 1560.0}, 'cu': {'detected': 12376, 'below_limit': 502, 'not_measured': 1392, 'max_ppm': 168500.0}, 'w': {'detected': 9209, 'below_limit': 2302, 'not_measured': 2759, 'max_ppm': 14500.0}, 'bi': {'detected': 8684, 'below_limit': 3154, 'not_measured': 2432, 'max_ppm': 3544.0}, 'te': {'detected': 1711, 'below_limit': 8282, 'not_measured': 4277, 'max_
- **main / geology / share of mapped area by rock class:** {'granite': 0.638, 'gneiss': 0.117, 'mafic_volcanic': 0.092, 'sedimentary': 0.059, 'felsic_volcanic': 0.053, 'ultramafic': 0.018, 'mafic_intrusive': 0.009, 'late_basin': 0.009, 'cover_other': 0.002, 'bif_chert': 0.001, 'dyke_proterozoic': 0.001, 'syenite': 0.001}
- **main / structures / raw feature names:** {'Fault or shear zone': 683, 'Fold axial trace': 118, 'Fault or shear zone, major': 59}
- **norseman / deposits / gold label sites by subtype:** {'Unspecified': 468, 'Openpit': 109, 'Decline': 18, 'Shaft': 3}
- **norseman / deposits / label sites sharing an exact position with another:** 129 of 598 (several records of one site; they fall in one cell and one system)
- **norseman / geochemistry / assay summary:** {'au': {'detected': 1245, 'below_limit': 346, 'not_measured': 514, 'max_ppm': 1.2000000499999999}, 'as': {'detected': 1492, 'below_limit': 281, 'not_measured': 332, 'max_ppm': 1660.0}, 'sb': {'detected': 1175, 'below_limit': 579, 'not_measured': 351, 'max_ppm': 34.0}, 'ag': {'detected': 574, 'below_limit': 1199, 'not_measured': 332, 'max_ppm': 5.5}, 'cu': {'detected': 1895, 'below_limit': 73, 'not_measured': 137, 'max_ppm': 1020.0}, 'w': {'detected': 1138, 'below_limit': 483, 'not_measured': 484, 'max_ppm': 1140.0}, 'bi': {'detected': 1138, 'below_limit': 622, 'not_measured': 345, 'max_ppm': 22.42000008}, 'te': {'detected': 221, 'below_limit': 1199, 'not_measured': 685, 'max_ppm': 5.5999999}
- **norseman / geology / share of mapped area by rock class:** {'cover_other': 0.462, 'granite': 0.322, 'gneiss': 0.101, 'sedimentary': 0.08, 'mafic_volcanic': 0.023, 'ultramafic': 0.004, 'felsic_volcanic': 0.003, 'bif_chert': 0.002, 'dyke_proterozoic': 0.002, 'mafic_intrusive': 0.002, 'syenite': 0.001, 'late_basin': 0.0}
- **norseman / structures / raw feature names:** {'Fault or shear zone': 205, 'Fault or shear zone, major': 46, 'Fold axial trace': 25}
- **southern_cross / deposits / gold label sites by subtype:** {'Unspecified': 836, 'Openpit': 203, 'Shaft': 28, 'Decline': 23, 'Shallow workings': 5, 'Costean/Trench': 1}
- **southern_cross / deposits / label sites sharing an exact position with another:** 233 of 1096 (several records of one site; they fall in one cell and one system)
- **southern_cross / geochemistry / assay summary:** {'au': {'detected': 791, 'below_limit': 239, 'not_measured': 243, 'max_ppm': 5.71999979}, 'as': {'detected': 931, 'below_limit': 202, 'not_measured': 140, 'max_ppm': 8690.0}, 'sb': {'detected': 708, 'below_limit': 413, 'not_measured': 152, 'max_ppm': 178.0}, 'ag': {'detected': 601, 'below_limit': 532, 'not_measured': 140, 'max_ppm': 20.0}, 'cu': {'detected': 1086, 'below_limit': 47, 'not_measured': 140, 'max_ppm': 1485.0}, 'w': {'detected': 747, 'below_limit': 264, 'not_measured': 262, 'max_ppm': 1730.0}, 'bi': {'detected': 859, 'below_limit': 197, 'not_measured': 217, 'max_ppm': 7.239999770000001}, 'te': {'detected': 219, 'below_limit': 672, 'not_measured': 382, 'max_ppm': 12.0}, 'hg': {'de
- **southern_cross / geology / share of mapped area by rock class:** {'granite': 0.772, 'gneiss': 0.184, 'mafic_volcanic': 0.026, 'sedimentary': 0.009, 'felsic_volcanic': 0.003, 'bif_chert': 0.002, 'ultramafic': 0.002, 'cover_other': 0.001, 'dyke_proterozoic': 0.001, 'mafic_intrusive': 0.0}
- **southern_cross / structures / raw feature names:** {'Fault or shear zone': 225, 'Fault or shear zone, major': 31, 'Fold axial trace': 31}
- **murchison / deposits / gold label sites by subtype:** {'Unspecified': 1936, 'Shaft': 728, 'Openpit': 554, 'Shallow workings': 54, 'Stope': 50, 'Decline': 43, 'Costean/Trench': 19, 'Adit': 1}
- **murchison / deposits / label sites sharing an exact position with another:** 1165 of 3386 (several records of one site; they fall in one cell and one system)
- **murchison / geochemistry / assay summary:** {'au': {'detected': 2189, 'below_limit': 1631, 'not_measured': 2495, 'max_ppm': 24.489999769999997}, 'as': {'detected': 3953, 'below_limit': 1190, 'not_measured': 1172, 'max_ppm': 1380.0}, 'sb': {'detected': 2913, 'below_limit': 1944, 'not_measured': 1458, 'max_ppm': 165.0}, 'ag': {'detected': 2091, 'below_limit': 2992, 'not_measured': 1232, 'max_ppm': 22.799999240000002}, 'cu': {'detected': 5894, 'below_limit': 166, 'not_measured': 255, 'max_ppm': 97417.0}, 'w': {'detected': 3551, 'below_limit': 1180, 'not_measured': 1584, 'max_ppm': 1644.0}, 'bi': {'detected': 3609, 'below_limit': 1309, 'not_measured': 1397, 'max_ppm': 65.48000336}, 'te': {'detected': 474, 'below_limit': 3205, 'not_measure
- **murchison / geology / share of mapped area by rock class:** {'granite': 0.788, 'gneiss': 0.072, 'cover_other': 0.05, 'mafic_volcanic': 0.037, 'mafic_intrusive': 0.014, 'ultramafic': 0.012, 'felsic_volcanic': 0.011, 'sedimentary': 0.01, 'bif_chert': 0.005, 'dyke_proterozoic': 0.0}
- **murchison / structures / raw feature names:** {'Fault or shear zone': 595, 'Fold axial trace': 67, 'Fault or shear zone, major': 49}
- **agnew_wiluna / deposits / gold label sites by subtype:** {'Unspecified': 765, 'Openpit': 259, 'Decline': 42, 'Shaft': 39, 'Shallow workings': 10}
- **agnew_wiluna / deposits / label sites sharing an exact position with another:** 176 of 1115 (several records of one site; they fall in one cell and one system)
- **agnew_wiluna / geochemistry / assay summary:** {'au': {'detected': 2957, 'below_limit': 2223, 'not_measured': 294, 'max_ppm': 186.0}, 'as': {'detected': 4768, 'below_limit': 657, 'not_measured': 49, 'max_ppm': 32300.0}, 'sb': {'detected': 4421, 'below_limit': 955, 'not_measured': 98, 'max_ppm': 204.0}, 'ag': {'detected': 1758, 'below_limit': 3645, 'not_measured': 71, 'max_ppm': 784.0}, 'cu': {'detected': 5279, 'below_limit': 158, 'not_measured': 37, 'max_ppm': 134000.0}, 'w': {'detected': 3782, 'below_limit': 1555, 'not_measured': 137, 'max_ppm': 1615.0}, 'bi': {'detected': 3636, 'below_limit': 1675, 'not_measured': 163, 'max_ppm': 124.0}, 'te': {'detected': 912, 'below_limit': 3864, 'not_measured': 698, 'max_ppm': 50.0}, 'hg': {'detecte
- **agnew_wiluna / geology / share of mapped area by rock class:** {'cover_other': 0.609, 'granite': 0.302, 'gneiss': 0.032, 'mafic_volcanic': 0.032, 'felsic_volcanic': 0.015, 'sedimentary': 0.004, 'dyke_proterozoic': 0.002, 'ultramafic': 0.002, 'mafic_intrusive': 0.001, 'bif_chert': 0.0, 'late_basin': 0.0}
- **agnew_wiluna / structures / raw feature names:** {'Fault or shear zone': 143, 'Fold axial trace': 10, 'Fault or shear zone, major': 9}
- **plutonic_peak_hill / deposits / gold label sites by subtype:** {'Unspecified': 185, 'Openpit': 119, 'Decline': 14, 'Shallow workings': 9, 'Shaft': 4, 'Adit': 1}
- **plutonic_peak_hill / deposits / label sites sharing an exact position with another:** 94 of 332 (several records of one site; they fall in one cell and one system)
- **plutonic_peak_hill / geochemistry / assay summary:** {'au': {'detected': 1073, 'below_limit': 1439, 'not_measured': 104, 'max_ppm': 13.0}, 'as': {'detected': 2394, 'below_limit': 92, 'not_measured': 130, 'max_ppm': 660.0}, 'sb': {'detected': 1931, 'below_limit': 500, 'not_measured': 185, 'max_ppm': 46.0}, 'ag': {'detected': 399, 'below_limit': 2098, 'not_measured': 119, 'max_ppm': 22.17000008}, 'cu': {'detected': 2448, 'below_limit': 51, 'not_measured': 117, 'max_ppm': 55080.0}, 'w': {'detected': 1863, 'below_limit': 579, 'not_measured': 174, 'max_ppm': 690.0}, 'bi': {'detected': 1462, 'below_limit': 969, 'not_measured': 185, 'max_ppm': 177.0}, 'te': {'detected': 261, 'below_limit': 718, 'not_measured': 1637, 'max_ppm': 10.0}, 'hg': {'detected
- **plutonic_peak_hill / geology / share of mapped area by rock class:** {'cover_other': 0.619, 'granite': 0.235, 'gneiss': 0.129, 'mafic_volcanic': 0.006, 'dyke_proterozoic': 0.004, 'sedimentary': 0.004, 'ultramafic': 0.002, 'late_basin': 0.0, 'mafic_intrusive': 0.0}
- **plutonic_peak_hill / structures / raw feature names:** {'Fault or shear zone': 406, 'Fault or shear zone, major': 129, 'Fold axial trace': 79}
- **ravensthorpe / deposits / gold label sites by subtype:** {'Unspecified': 147, 'Openpit': 15, 'Decline': 5, 'Shaft': 4}
- **ravensthorpe / deposits / label sites sharing an exact position with another:** 45 of 171 (several records of one site; they fall in one cell and one system)
- **ravensthorpe / geochemistry / assay summary:** {'au': {'detected': 236, 'below_limit': 49, 'not_measured': 40, 'max_ppm': 14.0}, 'as': {'detected': 223, 'below_limit': 91, 'not_measured': 11, 'max_ppm': 863.5999755900001}, 'sb': {'detected': 154, 'below_limit': 156, 'not_measured': 15, 'max_ppm': 52.099998469999996}, 'ag': {'detected': 72, 'below_limit': 238, 'not_measured': 15, 'max_ppm': 2.0}, 'cu': {'detected': 298, 'below_limit': 14, 'not_measured': 13, 'max_ppm': 432.0}, 'w': {'detected': 206, 'below_limit': 84, 'not_measured': 35, 'max_ppm': 1294.0}, 'bi': {'detected': 224, 'below_limit': 90, 'not_measured': 11, 'max_ppm': 1.5199999800000001}, 'te': {'detected': 21, 'below_limit': 271, 'not_measured': 33, 'max_ppm': 1.2000000499999
- **ravensthorpe / geology / share of mapped area by rock class:** {'cover_other': 0.445, 'gneiss': 0.28, 'granite': 0.258, 'ultramafic': 0.005, 'mafic_volcanic': 0.004, 'felsic_volcanic': 0.003, 'sedimentary': 0.003, 'dyke_proterozoic': 0.002}
- **ravensthorpe / structures / raw feature names:** {'Fault or shear zone': 180, 'Fault or shear zone, major': 32, 'Fold axial trace': 15}
