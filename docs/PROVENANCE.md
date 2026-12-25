# Provenance and rights by layer

Four parts are kept separate so each can carry its own terms: renderer code, source data, derived tiles, and original modelling. The code is under the MIT license. Map data, derived tiles and `landmarks/` are under the Open Database License. See `LICENSE` and `DATA-LICENSE.md`. This file records facts and is not legal advice.

## Source data
| Layer | Source | Date | Rights | Attribution |
|---|---|---|---|---|
| Terrain, region | USGS 3DEP 1/3 arc second DEM | Current edition when downloaded, Dec 2026 | Public domain | U.S. Geological Survey |
| Terrain, city cores | USGS 1 m lidar DEM | 2024 Allentown, 2019 elsewhere | Public domain | U.S. Geological Survey |
| Lidar, downtown Allentown | USGS PA_AllentownOrthoLidar_D24, four tiles | 2024 | Public domain | U.S. Geological Survey |
| Lidar, both counties | USGS PA_Northcentral_B5_2019 | 2019 | Public domain | U.S. Geological Survey |
| Aerial imagery | USDA NAIP through The National Map | Apr to Jul 2022 | Public domain | USDA |
| Roads, water, bridges, footprints | OpenStreetMap, Geofabrik Pennsylvania extract | Dec 2026 | ODbL 1.0 | OpenStreetMap contributors |
| More footprints | Overture Maps release 2026-12-16.0 | Dec 2026 | ODbL 1.0; per source terms listed by Overture | OpenStreetMap, Microsoft, Esri Community Maps contributors, Overture Maps Foundation |
| County outlines and check data | US Census TIGER 2024, NOAA NGS survey marks | 2024 and current | Public domain | US Census Bureau, NOAA |

## Derived tiles and exports
| Files | Built from | Terms that follow the data |
|---|---|---|
| `site/tiles/T_*` | DEM, NAIP, OSM masks | Attribution, and ODbL for the OSM part |
| `site/trees/*` | 1.77 million tree positions and heights from 2019 USGS 3DEP lidar, kept clear of OpenStreetMap roads and buildings, made by `tools/make_trees.py` | ODbL, credit OpenStreetMap and USGS |
| `site/photo/*` | NAIP at its full 0.6 m detail, made by `tools/make_photo.py` | Public domain, credit USDA |
| `site/tiles/B_*` | OSM and Overture footprints, USGS heights | ODbL |
| `site/tiles/BR.lvb` | OSM centrelines, 2019 lidar decks, 2024 lidar for the Eighth Street Bridge | ODbL |
| `site/tiles/TR*.lvb` | USGS lidar, filtered with OSM footprints | Attribution; ODbL may apply to the filtering |
| `site/tiles/H_*`, `landmarks/` | 2024 lidar, OSM, original modelling | ODbL for the footprints and mapped objects |

The manifest also holds a woodland map from 2019 lidar. The viewer uses it to even out leaf color. The images in the tiles are unchanged.

## Original modelling and code
Facade patterns, doors, lamps, signals, vehicles, tree shapes, monument figures and all surface patterns were made for this project in code with AI assistance. There are no texture files, logos, business names or people.
Third party code: three.js, MIT license, is bundled in `site/app.js`. esbuild, Playwright, meshoptimizer and the Khronos validator are build and test tools.

## Stable IDs
Buildings keep their source ID, such as `w43022965` for OSM way 43022965. Bridges keep their OSM way ID. IDs in the building tiles are unique, tested by `pipeline/30_check_tiles.py`.

## Evidence codes
Buildings: 1 lidar 2019, 2 lidar 2019 with sparse returns, 3 OSM height tag, 4 OSM levels times 3.2 m, 5 inferred, 6 lidar 2024.
Hamilton Street, bridges and landmarks, per vertex `_EVIDENCE`: 4 mapped, 5 inferred, 6 measured, 7 guided by dated photographs.
