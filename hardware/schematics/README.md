# Empower Vision — Cirkit Designer Schematics

Editable `.ckt` circuit project files and exported high-resolution wiring diagrams for all three physical subsystems of Empower Vision.

## Subsystems & Live Links

| Subsystem | Editable `.ckt` Source | High-Res Schematic PNG | Cirkit Designer Interactive View |
| :--- | :--- | :--- | :--- |
| **Smart Walking Stick** (Fall & SOS Unit) | [`smart_walking_stick.ckt`](smart_walking_stick.ckt) | [`smart_walking_stick_schematic.png`](../../docs/assets/smart_walking_stick_schematic.png) | [Open in Cirkit Designer](https://app.cirkitdesigner.com/project/6cfd0a65-0a0e-4b1e-83fc-c6dafee31698) |
| **Wearable Haptic Jacket** (Obstacle Avoidance) | [`wearable_jacket.ckt`](wearable_jacket.ckt) | [`wearable_jacket_schematic.png`](../../docs/assets/wearable_jacket_schematic.png) | [Open in Cirkit Designer](https://app.cirkitdesigner.com/project/30e3754c-f77a-403a-ad19-511b388acd45) |
| **Smart Eyeglasses Vision Unit** (ESP32-CAM) | [`smart_eyeglasses_esp32cam.ckt`](smart_eyeglasses_esp32cam.ckt) | [`smart_eyeglasses_esp32cam_schematic.png`](../../docs/assets/smart_eyeglasses_esp32cam_schematic.png) | [Open in Cirkit Designer](https://app.cirkitdesigner.com/project/2e0b42a8-3d44-4e20-b470-a11f2e5ccdb5) |

## Hardware & Safety Engineering Notes

1. **Smart Walking Stick (`ESP32-WROOM-32`):**
   - `SW-520D` Tilt Switch -> `GPIO 21` (`INPUT_PULLUP`) & `GND` *(bench prototype firmware used `GPIO 27`; update `tiltPin` to match hardware build)*.
   - Tactile SOS Push Button -> `3.3V` and `GPIO 13` with a `10kΩ` pull-down resistor to `GND`.
   - Active Piezo Buzzer -> `GPIO 12` & `GND`.
   - Status Red LED + `220Ω` resistor -> **`GPIO 14`** (safe non-strapping pin, separated from `GPIO 12`/`MTDI` flash-voltage strapping sensitivity during boot).
   - Regulated power: `9V` battery via barrel jack -> `MB102` (`5V` jumper) -> `ESP32 VIN` / `GND`.

2. **Wearable Haptic Jacket (`Arduino Nano`):**
   - Left `HC-SR04`: `TRIG -> D3`, `ECHO -> D4`, `VCC -> 5V`, `GND -> GND`.
   - Right `HC-SR04`: `TRIG -> D9`, `ECHO -> D10`, `VCC -> 5V`, `GND -> GND`.
   - Left & Right `3V` Vibration Motors: PWM low-side switches driven from `D5` and `D11` through `1kΩ` base resistors into `2N2222` NPN transistors (`Emitter -> GND`, `Collector -> Motor (-)`), with **antiparallel `1N4007` flyback diodes** across each motor to protect the Arduino Nano and MB102 supply from inductive kickback.

3. **Smart Eyeglasses Vision Unit (`ESP32-CAM OV2640`):**
   - Bench breadboard configuration: `9V` battery -> `MB102` (`5V` rail) -> `ESP32-CAM 5V` & `GND`.
   - **Field power note:** Peak Wi-Fi streaming + camera capture bursts reach `300–500 mA`; use a regulated `5V / 2A` USB power bank on the wearable eyeglass frame for sustained sessions rather than a primary `9V` alkaline cell.

## Re-exporting Crisp PNGs from `.ckt`

In Cirkit Designer (`Import Project -> From File`), export via **Export -> Image -> SVG -> Download SVG** rather than direct browser PNG export so all breadboard orthogonal wire strokes (`cachedBreadboardPrettyViewWires`) remain preserved, then rasterize cleanly:

```bash
rsvg-convert -u -w 5200 exported.svg -o schematic.png
```
