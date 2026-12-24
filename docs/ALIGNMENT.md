# Alignment checks

Each check compares the model with a source it was not positioned from, unless noted.

| Check | Result |
|---|---|
| Viewer coordinates against PROJ, 2,000 points | Largest error 0.05 mm |
| Terrain against 42 NGS survey marks | Median 0.46 m, bias -0.17 m, 90th percentile 7.01 m, RMSE 25.3 m |
| OSM roads against Census TIGER, 6,243 points | Median 0.60 m, 90th percentile 4.54 m, RMSE 24.0 m |
| River banks against Census TIGER | 90.6% overlap, median 6.0 m, 90th percentile 63 m |
| Footprints against 2024 lidar roofs, 218 buildings | Median 1.06 m, RMSE 1.44 m, shift 0.02 m east and 0.56 m south |
| PPL Building outline above 60 m and above 85 m | 0.5 m each |
| PPL Center outline above 10 m and above 22 m | 0.5 m and 0.0 m |
| Monument shaft and base centre | 0.24 m and 0.18 m |
| Eighth Street Bridge deck against 2019 lidar, not used to build it, 380 points | Median -0.01 m, 90th percentile 0.28 m |
| Eighth Street Bridge centreline, north, middle, south | 0.11, 0.04 and 0.01 m |
| Eighth Street Bridge lamp posts, ten pairs | 0.46 m at most |
| Ground beside that bridge against 2024 lidar, north, valley, south | Median 0.01, 0.01 and 0.00 m |
| 2019 lidar trees against 2024 lidar trees, 2,269 trees | 62% matched within 4 m; height -1.34 m bias, 1.43 m median error |

**Eighth Street Bridge.** OpenStreetMap draws the road up to 4.4 m from the measured centre, so the model follows the lidar line. Past the end of the 2024 survey the deck sits 0.28 m from 24 points of 2019 lidar. Details are in `docs/eighth_bridge_check.json`.

The other landmark rows compare with the same 2024 lidar that supplied their heights, so they test the modelling and are not independent. Outline fits are searched in 0.5 m steps.

**Large errors in the survey mark row.** RMSE is driven by a few marks, including one 160.5 m apart. Several marks sit on bridges, walls or buildings, or have a poor published height. They were kept in the result.

**River banks.** The two sources draw islands, canals and dams differently, which produces the long tail.

## PPL Center at the x = 0 tile seam
The building is held by one tile only, `L1_456_4492`. Its extent, -81.5 to 65.4 m, equals the source footprint, so it is not clipped. No building ID appears in both neighbouring tiles. The detailed version has 9 coincident triangles out of 37,283.

This check also found a real mistake, now fixed. About 150 m2 at the north corner stood 37 m tall where lidar shows a 4 m roof. The roof builder was absorbing any level smaller than 1.2% of a footprint. It now keeps every level above 60 m2, or 1.2% if that is smaller, on all buildings with a stepped roof.
