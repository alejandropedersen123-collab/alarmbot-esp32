# V3 printing and assembly guide

> **Creator credit**
> If you work on this project or 3D-print any of its parts, tag me on Instagram as [@Cocina017](https://www.instagram.com/Cocina017/) or mention me on GitHub as [@alejandropedersen123-collab](https://github.com/alejandropedersen123-collab). One mention on either platform is enough.

<p align="center"><img src="views/front.png" width="570" alt="Front view with the cyan eye, exposed ultrasonic transducers and four rounded feet"></p>

The neutral stance measures **289.9 × 273.8 × 217.8 mm** in width, depth and height. The frame measures 132 × 108 mm. The eye houses the LED ring. The two smaller torso openings expose the sonar transducers.

Extract the project and open [Viewer.html](Viewer.html) locally. Drag to rotate and pinch or scroll to zoom. Select **Exploded**, **Electronics** or **Battery** to inspect the layers. You can also use the [color GLB](Alarmbot.glb). The [assembly 3MF](Assembly_do_not_slice.3mf) shows the relative positions of all printed parts. Do not slice it as one object.

## Start with a fit test

1. Print the [fit coupon](STL/00_fit_coupon.stl) at 100% without supports. Try one MG90S, check the pilot holes and fit both sonar cylinders together. The coupon holes are Ø17.5 mm, 0.1 mm smaller than those in the torso.
2. Build **one front right leg**. Use one each of 16_A, 17_A, 18, 19_A, 20, 21, 22, 23_A and 25, plus two 24 hubs. Check the double horns, screwdriver access, foot joint and cable slack before printing more.
3. For the whole robot, choose [individual STL files](STL) with quantities from the [parts inventory](inventory.csv) or [14 prearranged print plates](plates). Both routes produce **65 parts**. The coupon is separate. If the test leg fits, subtract those eleven pieces using [plate contents](plates/contents.csv).
4. Adjust individual fit parameters in [generate.py](source/generate.py) if needed. Rescaling the whole robot also changes the shaft spacing and screw pitch.

### Slicer settings

- Use a 0.4 mm nozzle, 1.75 mm filament, 0.20 mm layers, three perimeters and 15% infill as a starting point. The files are in millimeters, with the print surface at Z = 0. Check layer bonding on 16 and 19 before applying weight.
- Use rigid PETG for the frame and shell, translucent PETG for 13 and 14, cyan or reflective material for 22, and TPU 95A for 25. A neutral opal lens preserves the red and violet signal colors.
- Each 3MF uses a 200 × 200 mm bed with at least 9 mm margins and 13 mm between part bounding boxes. Rearrange the STL files if the printer reserves part of the bed. The 3MF files contain geometry and color. Choose your machine profile, temperatures, adhesion and supports.
- The [PrusaSlicer 2.9.8 check](slicing.json) used snug supports at a 45° threshold on white, graphite, charcoal, silver and black plates. Ice and rubber used a 3 mm brim. Inspect the core interior, panels 05–11, hip bridge and shin socket. Clear supports before wiring.
- Estimated material use was **958.83 g including supports**, plus 4.57 g for the coupon. Allow extra for trials and purging. Weigh the assembled robot separately when assessing joint loads.

### Check the physical components

| Component | Nominal size or available space | Mounting |
|---|---|---|
| Eight positional MG90S units | 22.8 × 12.2 mm cases, 23.6 × 13 mm cutouts, 28 mm tab pitch | Ø1.7 mm pilots and cable notches |
| Shafts and horns | 5.7 mm outward shaft offset, 21 mm behind tabs, 14.5 mm from tab plane to outer horn face | Double horns up to 30.8 mm long with usable holes 7.1–12.1 mm from center |
| Protected 2S1P 18650 pack | 74 × 40 × 21 mm maximum including wrap and protection | Two straps up to 8 mm wide and a thin insulating pad |
| Two buck regulators | Up to 39.6 × 20 × 15 mm each | Insulation and 2 mm ties |
| PCA9685 | 64 × 26 × 21 mm including connectors | Front cradle in 02 |
| Classic ESP32 | Up to 55 × 28 × 12 mm | Rear cradle in 02. Remove helmet to reach USB |
| 74AHCT125 daughterboard | Up to 17 × 35 × 11 mm | Rear of 15 |
| HC-SR04 | 45.4 × 20.4 mm PCB, transducers on 26 mm centers | 46.6 × 21.5 mm seat in 03. Use angled pins or low-profile wires |
| WS2812B ring | 12 pixels, Ø37 × 1.6 mm board, nominal Ø23.2 mm center opening | Bezel 12 in front of 15 |
| Piezo and switches | Ø14.8 × 4.2 mm piezo, two 13.3 × 8.3 mm switch openings | Rear of 03. Adapt openings for larger switches before printing |

The CAD uses component envelopes. Dry-fit real connectors, solder joints, insulation, capacitors, inline fuse and wiring before closing the body. Large 45 × 24 mm converter modules and spring battery holders exceed the space. Keep the protected pack removable and free from compression.

### Fasteners and supplies

Lengths are measured under the head. Test plastic pilots on the coupon and adjust for actual tabs and horns.

| Quantity | Item | Joint |
|---:|---|---|
| 4 | M3 × 40 mm low-head screws | 01 through 03 into 04 |
| 4 | M2.5 × 8 mm screws | 02 to posts on 01 |
| 16 | Approx. 2 × 5 mm self-tapping screws | Two per servo. Check tip clearance |
| 8 + 16 | Original spline screws and small horn screws | One center screw and two lateral screws per joint |
| 8 | M2 × 6 mm low-head screws | Two per knee cover 17 into 16 |
| 1 set | Insulation, thin ties, black sleeving, two straps and a pad | Power pack, boards and harness |
| 1 set | PETG-compatible structural adhesive, removable flexible adhesive and transparent optical adhesive | Feet, panels, covers and lens |

## Frame and electronics

<p align="center"><img src="views/exploded.png" width="540" alt="Exploded helmet, optical cartridge, tray and lower frame"></p>

Keep the pack disconnected during assembly. Follow the [wiring guide](../docs/wiring.md) for the ECHO divider, separate positive rails, common ground and servo cutoff.

1. Insert the hip servos from below 01 with shafts pointing down and offset toward the outer sides. Feed the wires through the notches.
2. Strap the pack into the center cradle. Install one converter on each side with insulation under solder joints. Attach belly cover 26 by its two lips with removable adhesive after routing the straps.
3. Fit the switches and piezo from inside 03. Fit the HC-SR04 with both transducers facing forward and completely uncovered. Secure the insulated PCB edges. Lower 03 onto 01 and route the harness upward.
4. Seat 02 on the four posts with the PCA toward the sonar and the ESP32 behind it. Insulate the board mounts and keep the antenna clear. Leave the four closure holes accessible and provide a keyed disconnect for the eye.

| Power pack and regulators | Logic tray |
|---|---|
| ![Battery and regulators](views/battery.png) | ![ESP32 and servo controller](views/electronics.png) |

### Helmet and eye

1. Dry-fit the panels on 04 using 12 as a centering guide. Align 05 and 10 with the centerline. Match temples 06, cheeks 07 and jaws 08 by side. Center chin 09 below the eye and ribs 11 beside the rear vent. Leave the graphite seams exposed. Apply a thin adhesive film clear of the seats and mounting holes.
2. Route the LED leads to the rear of bezel 12. Insert the board from the front with pixels facing out until it touches the inner shoulder. Route wires through the notch. Secure the edge without covering emitters.
3. Mount the insulated daughterboard in the rear cradle of 15. Run leads through the windows and attach 15 to the bezel with removable adhesive. Test lighting before sealing. Insert lens 14 from the front, wide flange inward. Halo 13 fits around the lens and retains its flange. Bond the seats of 13, 14 and trim 27 with small dots of clear adhesive.
4. Insert the cartridge through the front of 04. If the plugs protrude, feed the harness first and install 15 from inside. Secure the bezel with removable adhesive. Connect the eye and align the four posts. Fit M3 screws from below 01 after testing. See the [finishing guide](../docs/aesthetics_and_shell.md).

## Legs and calibration

<p align="center"><img src="views/leg.png" width="480" alt="Exploded A leg, hip and knee actuators, covers and foot"></p>

The second hub goes on the opposite side of the foot. Left and right follow the robot's viewpoint. Match the same letter on parts 16, 17, 19 and 23.

| Leg | Set | Hip and knee | Neutral hip angle from transverse axis |
|---|---|---|---|
| Front left | B | CH0 / CH1 | 59° forward |
| Front right | A | CH2 / CH3 | 59° forward |
| Rear left | A | CH4 / CH5 | 31° backward |
| Rear right | B | CH6 / CH7 | 31° backward |

1. [Center all eight servos](../README.md#build-and-calibrate) without horns. Disconnect power before touching the shafts. Print the [A4 alignment sheet](alignment.svg) at actual size and verify the 50 mm scale.
2. Fit each knee servo horizontally in 16 with the spline farthest from the hip. The front pair faces forward and the rear pair faces backward. Sleeve the lead and route it along the top channel. Leave slack at the hip and check for pinching under 17.
3. Align the hip horn with the blue line on the sheet and the knee horn vertically. Use both slots for the horn fasteners and the center opening for the spline screw. Face the foot and shin strip outward. Choose the closest spline position without forcing the shaft.
4. Insert the tenon on 23 into 19 and compare all four foot heights. Bond the tenons once the fit is correct. Insert 25 into the flat base with tread downward. Fit two 24 hubs and one 22 strip. The feet are fixed supports with decorative hubs.
5. After testing, fasten 17 with two screws. Fit 18 below the hip disk with the cutout toward the arm. Fit rim 20 and disk 21 into 19. Use removable adhesive to keep access to the screws. Removable white vinyl dots can conceal the screw recesses.

## First movement test

- Suspend the chassis. Connect to **Alarmbot-AP** and open **http://192.168.4.1/**. Read the password on serial at 115200 baud. Test each direction, release, Wi-Fi loss and the alert sequence with a target under 40 cm away.
- Adjust the channel offsets and signs with the feet clear. During forward motion the lifted foot should move toward the sensor and push backward during stance. Nominal swings are ±14° at the front, ±6° at the rear and up to 12° of lift. The ideal fore-aft travel is about 15 mm per pair. Actual travel depends on friction and load distribution.
- Test without decorative panels first and add weight gradually. At the nominal 22 mm radial offset, a vertical load of 0.5 kgf centered on one foot requires about 1.1 kgf·cm at that knee before acceleration or lateral friction. [Tower Pro](https://towerpro.com.tw/product/mg90s-3/) lists 1.8 kgf·cm stall torque at 4.8 V. Continuous usable torque is lower. Watch for heat, noise, flex and sag. Cut servo power if a joint gives way.
- The 5 V / 3 A servo supply may be insufficient. Measure current peaks and voltage drop. Size the regulator, conductors, protection and enclosure to the measured demand. Keep a physical cutoff accessible.

## Regenerate the model

Use Python 3.12 in a virtual environment and a clean copy of the project. From the repository root run

```sh
python -m pip install -r mechanics/source/requirements.txt
python mechanics/source/generate.py
python mechanics/source/plates.py
python mechanics/source/viewer.py
```

[generate.py](source/generate.py) defines the dimensions, shapes and checks. [plates.py](source/plates.py) arranges the copies by color. [viewer.py](source/viewer.py) embeds the GLB in the offline viewer. After changing the design, update the renders, alignment sheet, viewer dimensions and slicing report. Use only plates listed in the new CSV.

[Validation results](validation.json) cover reimported mesh integrity, static overlaps above 0.001 mm³ and 210 sampled poses using left-right symmetry. The test swept hip angles from −14° to +14° and lift from 0° to 12° in 2° steps, including extra rear travel. It checked the body, knee mount and the symmetry planes separating legs. The model excludes hardware fasteners, moving wires, manufacturing tolerances, flex, dynamic balance and available drive torque. Verify these physically.
