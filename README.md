# Alarmbot ESP32

A 3D-printable, eight-servo quadruped inspired by Killjoy’s Alarmbot from VALORANT. Drive it from a phone over local Wi-Fi. A front ultrasonic sensor can interrupt the gait and trigger a light and sound sequence.

<p align="center"><img src="mechanics/views/assembly.png" width="680" alt="CAD rendering of the white and graphite quadruped with a circular cyan eye"></p>

**[Download the project](https://github.com/alejandropedersen123-collab/alarmbot-esp32/archive/refs/heads/main.zip)** · [Print and assemble](mechanics/README.md) · [Wire the electronics](docs/wiring.md) · [Drive the robot](#phone-and-keyboard-controls)

> **Creator credit**
> If you work on this project or 3D-print any of its parts, tag me on Instagram as [@Cocina017](https://www.instagram.com/Cocina017/) or mention me on GitHub as [@alejandropedersen123-collab](https://github.com/alejandropedersen123-collab). One mention on either platform is enough.

> **V3 prototype.** The firmware builds, and the control logic, phone interface, CAD clearances and slicing have been checked digitally. The robot has yet to be built and tested under load. Start with the [fit coupon](mechanics/STL/00_fit_coupon.stl) and a single leg.

| Specification | V3 design |
|---|---|
| Size at rest | 290 × 274 × 218 mm, width × depth × height |
| Joints | Four hips and four knees, each driven by an MG90S |
| Printing | [35 part designs plus a fit coupon](mechanics/STL), [14 print plates](mechanics/plates), 65 parts in the assembly |
| Motion | Forward, reverse, turn left, turn right, stop |
| Feedback | HC-SR04 front range, 12-pixel WS2812B eye, passive piezo |
| Controller | ESP32 DevKitC with Arduino and PlatformIO, PCA9685 over I²C |

To explore the model, extract the ZIP and open [mechanics/Viewer.html](mechanics/Viewer.html) in a WebGL 2 browser. It works offline. Rotate the model, separate the shell or inspect the two electronics levels. A [GLB model](mechanics/Alarmbot.glb) is also included.

## What you need

| Quantity | Component |
|---:|---|
| 1 each | Classic ESP32 DevKitC and PCA9685 breakout with a separate V+ terminal |
| 8 | Positional MG90S servos rated for your supply, with double-ended horns and screws |
| 1 each | HC-SR04 sensor and high-impedance 3.3 V passive piezo |
| 1 | 5 V WS2812B ring, 12 pixels, 37 mm board diameter |
| 1 each | 14-pin 74AHCT125 and 100 nF bypass capacitor |
| 4 | One 2.2 kΩ and one 3.3 kΩ resistor, both 1%, plus two 330 Ω resistors |
| 2 | 1000 µF, 10 V electrolytic capacitors |
| 1 | Commercial protected 2S 18650 pack and compatible balance charger |
| 2 | Separate 5 V buck converters, nominally 3 A for servos and 2 A for logic and peripherals |
| 1 set | Fuse, main switch, servo power switch, wiring, connectors, sleeving and heat shrink |
| 1 set | Rigid and translucent PETG, TPU soles, [fasteners and adhesives](mechanics/README.md#fasteners-and-supplies) |

**Check power before fitting the horns.** Use a divider on ECHO. Eight moving servos can exceed the 3 A supply budget. Test the rail under increasing load, keep the servo cutoff accessible and support the chassis with all four feet clear. Follow the [pin map and power checks](docs/wiring.md).

## Build and calibrate

Install [PlatformIO](https://platformio.org/install/ide?install=vscode) and open the directory containing [platformio.ini](platformio.ini). The two environments select separate Arduino programs for the classic ESP32.

```sh
pio run -e robot -e calibrate
pio run -e calibrate -t upload
pio device monitor -b 115200
```

1. Remove the horns and switch off servo power before uploading. Wire the logic, enable the servo rail and reset. The [calibration program](src/calibrate_90.cpp) centers CH0–CH7 at 300 ms intervals, using a nominal 1500 µs pulse.
2. Wait for the completion message and disconnect power. Fit the horns on the closest spline without turning the shafts. Use the [full-size alignment sheet](mechanics/alignment.svg). The front hips point 59° forward and the rear hips 31° backward from the transverse axis. The knee horns are vertical.
3. Fit the legs without their covers. In [main.cpp](src/main.cpp), adjust `OFFSET` by channel in 1° steps. Check `GIRO` for hip direction and `ELEVAR` for lift direction. The channel order is front left, front right, rear left, rear right. The default PWM scale is 117–497 counts at 50 Hz for 0–180°, about 10.3 µs per degree. To check it with the bare horns on, set one `OFFSET` to 30: that horn should turn 30°. The walking program clamps targets to 60–120°.
4. Close the serial monitor, switch off servo power and upload the drive firmware.

```sh
pio run -e robot -t upload
pio device monitor -b 115200
```

5. Press EN to print the local address and the generated 16-character Wi-Fi password. It is saved in NVS on the ESP32. Keep it private. Disconnect USB before restoring battery power. Test every direction and stop behavior while the body is supported. Fit the [shell and lens](docs/aesthetics_and_shell.md) after checking travel and current.

## Phone and keyboard controls

Connect to **Alarmbot-AP** and stay connected even if the phone reports no internet. Open **http://192.168.4.1/** in a browser, or use the address printed over serial. Wait for **Online** and for centering to finish.

<p align="center"><img src="docs/remote.png" width="320" alt="English phone controller with simulated front range, directional buttons, Stop and Test alarm"></p>

| Action | Touch | Keyboard |
|---|---|---|
| Forward or reverse | Hold Forward or Reverse | ↑ / ↓ or W / S |
| Turn | Hold Left or Right | ← / → or A / D |
| End movement | Release or slide off the button | Release the key |
| Stop and mute | Stop | Space or Escape |

Release before changing direction. The remote renews a held command about 105 ms after each response. The ESP32 cancels motion **450 ms after the last valid command** if communication stops. Hiding the page or losing focus also requests a stop. A fresh press is required to resume. One controller drives at a time, and any connected client can stop the robot. Stopping returns the legs to neutral and leaves servo power on.

### Alarm sequence

| State | Behavior |
|---|---|
| `IDLE` | Neutral stance, pulsing blue and cyan eye, silent piezo |
| `WALK_FORWARD`, `WALK_BACKWARD`, `TURN_LEFT`, `TURN_RIGHT` | Repeating 1.44-second gait while held |
| `ALERT_PHASE` | A valid echo below 40 cm or **Test alarm** interrupts walking and flashes yellow for at least 500 ms |
| `WINDUP_PHASE` | At least 500 ms of lilac. Across both phases, flashing ramps from 2 to 8 Hz and the piezo rises from 700 to about 2700 Hz |
| `ALARM_TRIGGERED` | After at least one full second, red and violet alternate with sound for two seconds, then the robot returns to idle |

While the alarm is active, movement is locked. After it ends or you press Stop, only a new reverse command is accepted if the obstacle remains. **Check behind the robot before reversing. There is no rear sensor.** Detection rearms after three consecutive readings of at least 45 cm or missing echoes. A missing echo does not guarantee a clear path. Supervise the robot and be aware of flashing lights and high tones.

With the chassis suspended, hold Forward for two cycles, release and check centering. Repeat while disconnecting Wi-Fi. After reconnecting, the robot should remain idle. Use the physical servo cutoff if anything jams.

## Source and tests

The [state machine](src/control.h) uses wrap-safe microsecond differences for alarm timing. The main loop schedules outputs with `millis()`, captures sonar edges by interrupt and runs the [web remote](src/portal.h) in a separate task. Run the host tests with a C++11 compiler.

```sh
g++ -std=c++11 -Wall -Wextra -Werror test/control.cpp -o control-test
./control-test
```

[GitHub Actions](.github/workflows/ci.yml) runs the host tests and builds both firmware environments. See the [CAD sources](mechanics/source) and [regeneration steps](mechanics/README.md#regenerate-the-model) to modify the printed parts. When reporting an issue, include the board, firmware revision, channel map, loaded rail voltage and reproduction steps. Remove Wi-Fi credentials from logs.

## License and attribution

Original software and documentation are available under the [MIT License](LICENSE). This is an unofficial fan project, independent of Riot Games. VALORANT, Killjoy and the Alarmbot design belong to their respective rights holders. The license does not grant rights to third-party art, trademarks or models. For third-party STL files, link to the original page, credit the creator and follow the model license. Do not redistribute restricted files.
