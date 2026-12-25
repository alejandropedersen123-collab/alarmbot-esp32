# White and graphite shell

![Rear shell, vents and battery switches](../mechanics/views/rear.png)

The white panels sit on a dark spherical core. Intentional gaps expose graphite seams around the single concentric eye. A short crest replaces the earlier horns. The two openings under the eye are the ultrasonic transducers.

## Color guide

These sRGB targets describe the digital design. Compare actual painted or filament samples under the same light.

| Finish | sRGB | Parts |
|---|---|---|
| Satin cool white | `#ebeff5` | Forehead, temples, cheeks, chin, knee covers, shins and rims |
| Soft silver | `#a3a9b5` | Jaws, joint disks, hubs and eye trim |
| Graphite | `#40414d` | Helmet core and hip access caps |
| Matte charcoal | `#292932` | Torso, hips, belly, crest, ribs, bezel and trays |
| Black | `#171821` | Feet and short cable sleeves |
| Dark rubber | `#1d1d26` | TPU soles |
| Blue | `#0099fc` | Halo and blue end of idle pulse |
| Ice cyan | `#70f7ff` | Center lens, shin inserts and cyan end of idle pulse |

## Panel finishing

1. Print one material per [3MF plate](../mechanics/plates) or group parts by the [inventory](../mechanics/inventory.csv) for later painting. Mark left and right on the inside.
2. Dry-fit the panels. Center the forehead using the crest and bezel. Align the eye edges first, then the sides. Keep the seams open.
3. Mask the screw seats, shafts, joints, bonding surfaces and sensor windows. Prime lightly. Use satin white for the panels, matte charcoal for the chassis and soft metallic paint for disks.
4. For subtle wear, wipe almost all the silver from a dry brush before touching the outer chassis edges and hubs. Keep the lens and white panels clean. Clear all dust before fitting electronics.
5. Hide the cover screw holes with removable white vinyl dots. Sleeve the short moving leads in black and check the slack loop at each hip with the covers fitted.

## Eye and shin strips

The **12-pixel WS2812B ring** lights the eye. Use neutral translucent filament for 13 and 14 to preserve all alarm colors. Saturated blue plastic filters some of the red. Lightly frost the inside of the lens and check diffusion before bonding. Leave both sonar apertures bare.

The four 22 strips are passive. The renders and viewer simulate their glow. Reflective or photoluminescent cyan material approximates this appearance without wiring moving joints.

The default `OJO_CIAN = true` in [main.cpp](../src/main.cpp) sets the idle and walking pulse to blue and cyan. Set it to `false` and rebuild for the original yellow and green idle pulse and green walking light. Both modes keep the yellow alert, lilac windup and red and violet alarm.

For the alternate finish, use yellow `#fadc31` instead of white, green `#68b282` accents, lilac `#e188fc` graphics, purple `#4a3e78` secondary panels and charcoal `#34312b` on the chassis.
