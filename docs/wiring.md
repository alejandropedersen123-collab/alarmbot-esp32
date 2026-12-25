# Wiring and power

Use a classic ESP32 DevKitC and a PCA9685 with 3.3 V logic. Disconnect power before wiring. Confirm the output of each regulator with a meter before attaching the boards or servos.

## Power distribution

```text
Protected 2S pack → fuse → main switch
                            ├─ 5 V buck A → servo cutoff → PCA9685 V+
                            └─ 5 V buck B → peripherals and DevKitC 5V
Battery return, both buck returns and all circuit grounds → common ground
```

- Use a commercial protected 2S 18650 pack with balancing and a matching charger. Confirm the input range of both converters across the pack's operating range. Size the fuse for the pack, wiring and connectors. Avoid loose or salvaged cells. See the [CPSC battery warning](https://www.cpsc.gov/Newsroom/News-Releases/2021/CPSC-Issues-Consumer-Safety-Warning-Serious-Injury-or-Death-Can-Occur-if-Lithium-Ion-Battery-Cells-Are-Separated-from-Battery-Packs-and-Used-to-Power-Devices).
- Keep the two positive rails separate. Run the motor return directly to the distribution point. Keep high servo current off breadboards and jumper wires. Observe polarity when placing 1000 µF / 10 V across V+ and ground at the PCA and another across the LED ring supply.
- **A 3 A rail gives only 375 mA per servo if all eight draw equally.** Simultaneous peaks can exceed that. Measure V+ and peak current with the feet off the ground, then under increasing load. If voltage drops, the ESP32 resets, wiring heats up or the regulator limits current, switch off and resize the regulator, wiring and protection. A capacitor only helps with short transients. See [Adafruit's PCA9685 power guidance](https://learn.adafruit.com/16-channel-pwm-servo-driver/hooking-it-up).
- Power the DevKitC from one source at a time. While flashing by USB, disconnect the pack and isolate the peripheral 5 V harness to prevent backfeeding. USB can supply the ESP32 and PCA logic. For calibration, power just the separate servo branch on V+ with a common return. Disconnect USB before restoring the complete battery circuit. See [DevKitC power inputs](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html).

## Pin map

| From | To | Notes |
|---|---|---|
| ESP32 3V3 | PCA VCC | Keep logic and I²C pull-ups at 3.3 V |
| GPIO 21 | PCA SDA | Address `0x40`, A0–A5 open |
| GPIO 22 | PCA SCL | If pull-ups are missing, add 4.7 kΩ from each line to 3V3 |
| Buck A | PCA V+ and GND | Servo power terminal |
| GPIO 5 | 74AHCT125 pin 5 → pin 6 → HC-SR04 TRIG | Pin 4 to GND. Avoid forcing GPIO 5 during boot |
| HC-SR04 ECHO | 2.2 kΩ → junction → GPIO 18 | 3.3 kΩ from junction to GND, both resistors 1% |
| GPIO 25 | 330 Ω → passive piezo → GND | High impedance, 3.3 V compatible. A magnetic buzzer needs a driver |
| GPIO 26 | 74AHCT125 pin 2 → pin 3 → 330 Ω → DIN | Pin 1 to GND. Place resistor near first pixel |
| Buck B | HC-SR04 VCC, LED ring +5V, 74AHCT125 pin 14 | 100 nF close to pins 14 and 7 |
| Common ground | ESP32, PCA, sonar, piezo, ring and pin 7 | Check continuity with power removed |

**Never connect ECHO directly to the ESP32.** The divider gives a nominal 5 × 3.3 / (2.2 + 3.3) = 3.0 V. On the 14-pin 74AHCT125, tie unused enable pins 10 and 13 to +5 V and input pins 9 and 12 to GND. Leave outputs 8 and 11 open. Check DIN → DOUT orientation.

| Leg, facing the same way as the robot | Hip | Knee |
|---|---|---|
| Front left | CH0 | CH1 |
| Front right | CH2 | CH3 |
| Rear left | CH4 | CH5 |
| Rear right | CH6 | CH7 |

Each PCA channel takes signal at PWM, positive at V+ and negative at GND. Check each connector. If a servo does not accept a 3.3 V PWM input, level-shift that signal while keeping the I²C bus at 3.3 V.

## Cable routing and test

1. Label both ends of each cable. Secure the harness at the frame and route high-current wiring away from SDA, SCL and ECHO.
2. Sleeve each knee lead in black mesh. Route it along the hip arm channel and leave a slack loop near the pivot. Check both ends of travel with the covers fitted. Keep cable and sleeving off the splines.
3. Use a removable eye connector, keep the ESP32 antenna clear and leave the servo cutoff accessible. The PCA can hold its last output if I²C fails.
4. Test with a perpendicular flat target at 50 cm and 30 cm. The firmware requests a 12 µs trigger every 70 ms. It discards echoes shorter than 116 µs or longer than 23,200 µs and times out after 30 ms.

## Component references

- [ESP32 pin and boot specifications](https://documentation.espressif.com/esp32_datasheet_en.pdf) and [MG90S specifications](https://towerpro.com.tw/product/mg90s-3/).
- [HC-SR04 timing](https://cdn.sparkfun.com/datasheets/Sensors/Proximity/HCSR04.pdf) and [ECHO level shifting](https://learn.adafruit.com/ultrasonic-sonar-distance-sensors/pinouts).
- [74AHCT125 data sheet](https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf) and [NeoPixel wiring practices](https://learn.adafruit.com/adafruit-neopixel-uberguide/best-practices).
