# Limitations

**Buildings.** 86.3% of the 346,515 buildings inside the two counties have measured heights. 46,313 are inferred and 1,176 come from mapped floor counts. Windows and wall colors outside Hamilton Street are generic patterns, not observations. Footprints sit about 0.56 m south of the 2024 lidar downtown.

**Hamilton Street.** Rooflines, curbs seen by lidar, poles, planters and the monument profile are measured. Curbs hidden from the scanner were bridged by estimate, and traced edges are good to about 0.3 m. Facade colors, window counts, storefront layouts, lamp style and interiors are inferred, some guided by dated photographs. The two display pylons at the arena are left dark.

**Small wall gaps.** From 12 points on the walk, 31 of 7,620 sight lines (0.4%) still meet the back of a surface first. Walls are now drawn from both sides, so these spots show a wall and not the sky. The narrow gaps in the mesh itself remain. Run `scripts/32_wall_gaps.py` to repeat the test.

**Vehicles and trees.** Vehicles stand where the 2024 survey recorded them and are generic shapes. Tree positions and heights are measured; crowns and species are generic. Individual trees cover square areas around three city centers: 2.6 km out in Allentown and Easton, 3 km in Bethlehem. Bethlehem and Easton use 2019 lidar, which reads tree heights about 1.3 m lower than 2024 lidar in a downtown Allentown test. In dense woods one crown can stand for several trees. Elsewhere trees appear in the aerial image.

**Bridges.** 696 of 1,688 decks were measured. The other 992 are inferred, as are piers, parapets and default widths on every bridge but Eighth Street.

**Eighth Street Bridge.** Deck, width, rails, lamps and south piers are measured. The arch shape follows dated photographs. Arch rise, rib and pier thickness, the small arcade, the north approach piers and the last 52 m at the south end are inferred.

**Imagery.** NAIP was flown on several dates in 2022. Woods photographed bare are tinted green in the viewer, only where lidar shows woodland. This is a visual adjustment, not an observation. The **Even leaf color** switch turns it off, and the stored images and exports keep the original color. Fields and towns still differ in tone between flights, and the south looks hazier. Land outside the two counties is shown in grey. Close to the ground outside Hamilton Street the image is soft.

**Riverbanks.** Wet edges and shallow water color are visual shading along the mapped shoreline. Water depth is not modelled.

**Age.** Region wide heights date from 2019 and downtown from 2024. Later construction is missing.

