# Empower Vision

**An edge-to-cloud assistive vision and wearable safety system for visually impaired pedestrians, pairing an ESP32-CAM OV2640 stream with YOLO obstacle detection, five-region monocular distance estimation, WebSocket audio navigation cues, an Arduino Nano dual-ultrasonic haptic jacket, and an ESP32 cane tilt/SOS Twilio alert unit.**

<table>
  <thead>
    <tr>
      <th align="center" width="50%">Live ESP32-CAM Field Demo (<code>5kilo.mp4</code>)</th>
      <th align="center" width="50%">Ground Hole Alert Frame (<code>800×600</code> OV2640)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td align="center" width="50%"><img src="docs/assets/demo-5kilo-holes.gif" alt="ESP32-CAM 800x600 live sidewalk run detecting open ground holes and issuing right! hole in path. navigation cues" width="100%" /></td>
      <td align="center" width="50%"><img src="docs/assets/esp32cam-5kilo-hole-alert.jpg" alt="ESP32-CAM frame showing open sidewalk holes boxed with right! hole in path. prompt" width="100%" /></td>
    </tr>
    <tr>
      <td align="center" width="50%"><em>Live 5-Kilo walk (<code>800×600</code>): detects <code>hole</code>, <code>pole</code>, <code>person</code>, <code>car</code></em></td>
      <td align="center" width="50%"><em>Center-zone <code>hole</code> hazard boxed (<code>"right! hole in path."</code>)</em></td>
    </tr>
  </tbody>
</table>

> **Full-length demo videos ([`v1.0.0` Release](https://github.com/nathnael-desta/empower-vision/releases/tag/v1.0.0)):** [`esp32cam_5kilo_final_demo.mp4`](https://github.com/nathnael-desta/empower-vision/releases/download/v1.0.0/esp32cam_5kilo_final_demo.mp4) (`5kilo.mp4`, `108.9s`, `800×600` — open sidewalk `hole` + `"right! hole in path."`), [`esp32cam_5kilo2nd_demo.mp4`](https://github.com/nathnael-desta/empower-vision/releases/download/v1.0.0/esp32cam_5kilo2nd_demo.mp4) (`94.9s`, `800×600` — `hole`, `step`, `pole`, `rock`, `car`), [`esp32cam_sidewalk_take2_demo.mp4`](https://github.com/nathnael-desta/empower-vision/releases/download/v1.0.0/esp32cam_sidewalk_take2_demo.mp4) (`108.9s`, `800×600`), and [`sidewalk_obstacle_decision_720p.mp4`](https://github.com/nathnael-desta/empower-vision/releases/download/v1.0.0/sidewalk_obstacle_decision_720p.mp4) (`66.9s`, `1280×720`).

---

## Problem & Approach

Standard white canes detect ground-level obstacles only within arm's reach and cannot warn users about upcoming open drains, uneven curbs, overhanging branches, parked vehicles, or crowded sidewalks ahead. Empower Vision splits the problem into three lightweight layers:

1. **Five-Region Spatial Zone Analysis:** Each `800x600` frame from the wearable ESP32-CAM is divided into five vertical `160px` columns (`Region 1` far-left through `Region 5` far-right). Every detected bounding box is assigned to the horizontal zone(s) it spans. If the center zone (`Region 3`) contains an obstacle within `DISTANCE_THRESHOLD`, the decision engine checks left (`Regions 1-2`) and right (`Regions 4-5`) clearances and emits concise directional cues (`"Go right!"`, `"Go left!"`, `"Move left or right!"`, `"Obstacle ahead, stop!"`, or `"Path is clear!"`).
2. **Monocular Pinhole Distance Estimation:** Rather than adding stereo cameras or depth sensors, object distance is estimated from bounding-box pixel height using known average object heights $H_a$ (e.g., `person: 1.7m`, `car: 1.5m`, `pole: 2.0m`, `bollards: 0.9m`, `step: 0.25m`), calibrated focal length ($f = 800\text{ px}$), and a scale factor:
   $$\text{distance} = \frac{f \times H_a}{h_{\text{bbox}} \times \text{calibration\_factor}}$$
   For uncalibrated classes occupying at least two-thirds of the frame height (`h_bbox >= frame_height / 1.5`), a conservative `2.0 m` proximity fallback triggers an avoidance cue.
3. **Wearable Haptic Jacket (Close-Range Ultrasonic Avoidance):** An Arduino Nano polls left (`D3`/`D4`) and right (`D9`/`D10`) HC-SR04 ultrasonic sensors independently of network connectivity and modulates dual 3V vibration motors (`D5`/`D11` PWM through `1kΩ` base resistors, `2N2222` NPN low-side drivers, and `1N4007` flyback diodes) whenever obstacles enter `<= 30 cm`.
4. **Smart Walking Stick (Tilt & SOS Emergency Fallback):** An ESP32-WROOM-32 node monitors an `SW-520D` tilt switch (`GPIO 21` on cane mount; `GPIO 27` on early bench build) and a manual SOS push button (`GPIO 13` with `10kΩ` pull-down). Sustained tilt activates local piezo buzzer/LED alerts (`GPIO 12` / `GPIO 14`) and broadcasts a WebSocket trigger so the FastAPI backend dispatches a Twilio SMS (with location payload) and automated voice call via `POST /emergency`.

---

## System Architecture

```mermaid
flowchart LR
    subgraph Wearable["Wearable Hardware (ESP32 & Arduino)"]
        CAM["ESP32-CAM (OV2640)<br/>HTTP JPEG /cam-hi.jpg (800x600)"]
        TILT["Smart Walking Stick (ESP32)<br/>SW-520D Tilt (GPIO 21) + SOS (GPIO 13)<br/>Piezo Buzzer (GPIO 12) + LED (GPIO 14)"]
        HAPTIC["Wearable Haptic Jacket (Arduino Nano)<br/>Dual HC-SR04 (D3/D4, D9/D10)<br/>PWM Motors via 2N2222 + 1N4007 (D5, D11)"]
    end

    subgraph Backend["FastAPI Inference & Alert Server"]
        API["FastAPI + Ultralytics YOLO<br/>5-Region Zone Partitioning<br/>Pinhole Distance Estimation"]
        WS["WebSocket /ws/predict<br/>JSON {speaking, object}"]
        EM["POST /emergency<br/>Location + Escalation"]
    end

    subgraph Output["User Feedback & Caregiver Alerts"]
        TTS["Audio Navigation Prompts<br/>(Client / Desktop pyttsx3 TTS)"]
        VIB["Directional Shoulder Haptics<br/>(Offline Close-Range Vibration)"]
        TW["Twilio REST API<br/>Emergency SMS + Voice Call"]
    end

    CAM -- "Wi-Fi HTTP JPEG frames" --> API
    API --> WS
    WS -- "Real-time spoken cues" --> TTS
    HAPTIC -- "Direct PWM <= 30 cm" --> VIB
    TILT -- "WebSocket / Tilt & Button trigger" --> EM
    EM -- "TWILIO_ACCOUNT_SID / AUTH_TOKEN" --> TW
```

---

## Hardware Prototype & Circuit Schematics

### Wearable & Cane Prototypes

<table>
  <thead>
    <tr>
      <th align="center" width="33%">Cane-Mounted Walking Stick</th>
      <th align="center" width="34%">ESP32-CAM OV2640 + MB102 Supply</th>
      <th align="center" width="33%">Bench Prototype &amp; Alert Circuit</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td align="center" width="33%"><img src="docs/assets/hardware-walking-stick.jpg" alt="Cane-mounted ESP32-WROOM-32, MB102 5V supply, 9V battery, buzzer, LED, SOS button, and SW-520D tilt switch" width="100%" /></td>
      <td align="center" width="34%"><img src="docs/assets/hardware-esp32-cam.jpg" alt="Close-up of AI-Thinker ESP32-CAM OV2640 mounted on MB102 3.3V/5V breadboard power module" width="100%" /></td>
      <td align="center" width="33%"><img src="docs/assets/hardware-wearable-alert.jpg" alt="Bench ESP32 DevKit wired to piezo buzzer, tactile panic button, and red/green status LEDs" width="100%" /></td>
    </tr>
    <tr>
      <td align="center" width="33%"><em>Cane-mounted Smart Walking Stick (<code>SW-520D</code> tilt, buzzer, SOS button, <code>MB102</code> + <code>9V</code>)</em></td>
      <td align="center" width="34%"><em>AI-Thinker ESP32-CAM (<code>OV2640</code>) with MB102 regulated breadboard power</em></td>
      <td align="center" width="33%"><em>Bench ESP32 DevKit alert circuit (<code>GPIO 12/14/13</code>, buzzer &amp; button)</em></td>
    </tr>
  </tbody>
</table>

### Hardware vs. Cirkit Designer Schematics

All three subsystems were modeled in Cirkit Designer to match the physical breadboard prototypes cleanly with orthogonal 90° wire routing, color-coded rails (`Red` = 5V/3.3V, `Black` = GND, `Blue/Green/Yellow/Orange` = signals), and editable [`.ckt` project files](hardware/schematics/README.md).

<p align="center">
  <img src="docs/assets/hardware-vs-schematic-montage.png" alt="Side-by-side comparison of physical prototypes and Cirkit Designer schematics across all three Empower Vision subsystems" width="96%" />
</p>

<table>
  <thead>
    <tr>
      <th align="left" width="19%">Subsystem</th>
      <th align="center" width="42%">High-Resolution Schematic</th>
      <th align="left" width="27%">Key Connections &amp; Engineering Notes</th>
      <th align="left" width="12%">Interactive CAD &amp; Source</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td align="left" width="19%"><strong>1. Smart Walking Stick</strong><br/><em>(Fall &amp; SOS Unit)</em></td>
      <td align="center" width="42%"><img src="docs/assets/smart_walking_stick_schematic.png" alt="Smart Walking Stick ESP32 Cirkit Designer Schematic" width="100%" /></td>
      <td align="left" width="27%"><strong>Power:</strong> <code>9V</code> battery → <code>MB102</code> (<code>5V</code>) → <code>ESP32 VIN</code>/<code>GND</code>.<br/><strong>Inputs:</strong> <code>SW-520D</code> tilt switch → <code>GPIO 21</code> (<code>INPUT_PULLUP</code>) &amp; <code>GND</code>; SOS button → <code>3.3V</code> &amp; <code>GPIO 13</code> (<code>10kΩ</code> pull-down).<br/><strong>Outputs:</strong> Piezo buzzer → <code>GPIO 12</code>; Status LED + <code>220Ω</code> → <strong><code>GPIO 14</code></strong> (avoids <code>GPIO 12</code>/<code>MTDI</code> boot-strapping conflict).</td>
      <td align="left" width="12%"><a href="https://app.cirkitdesigner.com/project/6cfd0a65-0a0e-4b1e-83fc-c6dafee31698">Cirkit Project</a><br/><a href="hardware/schematics/smart_walking_stick.ckt"><code>.ckt</code></a></td>
    </tr>
    <tr>
      <td align="left" width="19%"><strong>2. Wearable Haptic Jacket</strong><br/><em>(Obstacle Avoidance)</em></td>
      <td align="center" width="42%"><img src="docs/assets/wearable_jacket_schematic.png" alt="Wearable Haptic Jacket Arduino Nano Cirkit Designer Schematic" width="100%" /></td>
      <td align="left" width="27%"><strong>Left HC-SR04:</strong> <code>TRIG → D3</code>, <code>ECHO → D4</code>.<br/><strong>Right HC-SR04:</strong> <code>TRIG → D9</code>, <code>ECHO → D10</code>.<br/><strong>Motors (<code>3V</code>):</strong> <code>D5</code> &amp; <code>D11</code> PWM → <code>1kΩ</code> → <code>2N2222</code> NPN low-side driver (<code>Emitter → GND</code>, <code>Collector → Motor (-)</code>), with <strong><code>1N4007</code> flyback diodes</strong> antiparallel across each motor.</td>
      <td align="left" width="12%"><a href="https://app.cirkitdesigner.com/project/30e3754c-f77a-403a-ad19-511b388acd45">Cirkit Project</a><br/><a href="hardware/schematics/wearable_jacket.ckt"><code>.ckt</code></a></td>
    </tr>
    <tr>
      <td align="left" width="19%"><strong>3. Smart Eyeglasses</strong><br/><em>(ESP32-CAM Vision)</em></td>
      <td align="center" width="42%"><img src="docs/assets/smart_eyeglasses_esp32cam_schematic.png" alt="Smart Eyeglasses ESP32-CAM Cirkit Designer Schematic" width="100%" /></td>
      <td align="left" width="27%"><strong>Power:</strong> <code>9V</code> battery barrel input → <code>MB102</code> (<code>5V</code> rail) → <code>ESP32-CAM 5V</code> &amp; <code>GND</code> pins.<br/><strong>Field power note:</strong> Peak Wi-Fi streaming bursts draw <code>300–500 mA</code>; use a regulated <code>5V / 2A</code> USB power bank for field sessions.</td>
      <td align="left" width="12%"><a href="https://app.cirkitdesigner.com/project/2e0b42a8-3d44-4e20-b470-a11f2e5ccdb5">Cirkit Project</a><br/><a href="hardware/schematics/smart_eyeglasses_esp32cam.ckt"><code>.ckt</code></a></td>
    </tr>
  </tbody>
</table>

### Five-Region Navigation, Live ESP32-CAM Stream & Monocular Distance Estimation

<table>
  <thead>
    <tr>
      <th align="center" width="50%">ESP32-CAM 5-Kilo Street Walk (<code>5kilo2nd.mp4</code>)</th>
      <th align="center" width="50%">Sidewalk Ground Holes &amp; Stop Cue (<code>720p</code>)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td align="center" width="50%"><img src="docs/assets/demo-esp32cam-5kilo.gif" alt="ESP32-CAM 800x600 walk detecting hole, step, pole, person, and car" width="100%" /></td>
      <td align="center" width="50%"><img src="docs/assets/demo-sidewalk-holes.gif" alt="Sidewalk hole, step, pedestrian, and vehicle detection with Obstacle ahead, stop! cue" width="100%" /></td>
    </tr>
    <tr>
      <td align="center" width="50%"><em><code>hole</code>, <code>step</code>, <code>pole</code>, <code>person</code>, and <code>car</code> tracking with dynamic turn cues</em></td>
      <td align="center" width="50%"><em>Ground <code>hole</code> hazards boxed on tiled sidewalk (<code>"Obstacle ahead, stop!"</code>)</em></td>
    </tr>
  </tbody>
</table>

<table>
  <thead>
    <tr>
      <th align="center" width="50%">Initial Ethiopian Sidewalk Run</th>
      <th align="center" width="50%">Five-Region Urban Debug Overlay</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td align="center" width="50%"><img src="docs/assets/demo-ethiopian-sidewalk.gif" alt="Real-time 5-region sidewalk obstacle detection and navigation cue demo" width="100%" /></td>
      <td align="center" width="50%"><img src="docs/assets/demo-five-region-navigation.gif" alt="Five-region navigation debug overlay switching between Path is clear and Move left or right" width="100%" /></td>
    </tr>
    <tr>
      <td align="center" width="50%"><em>Sidewalk pedestrian and parked-car zone monitoring</em></td>
      <td align="center" width="50%"><em>High-density crowd zone clearing (<code>"Path is clear!"</code> / <code>"Move left or right!"</code>)</em></td>
    </tr>
  </tbody>
</table>

<table>
  <thead>
    <tr>
      <th align="center" width="26%">Live ESP32-CAM Capture</th>
      <th align="center" width="37%">Campus Distance Estimation</th>
      <th align="center" width="37%">5-Region Partitioning Logic</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td align="center" width="26%"><img src="docs/assets/esp32cam-live-capture.png" alt="Live ESP32-CAM OV2640 detection capture recognizing person and cell phone" width="100%" /></td>
      <td align="center" width="37%"><img src="docs/assets/campus-distance-result.jpg" alt="Campus multi-person pinhole distance estimation output" width="100%" /></td>
      <td align="center" width="37%"><img src="docs/assets/five-region-decision.png" alt="Five-region bounding box partitioning issuing Go right decision around bollards and pedestrians" width="100%" /></td>
    </tr>
    <tr>
      <td align="center" width="26%"><em>OV2640 stream (<code>person</code> + <code>cell phone</code>)</em></td>
      <td align="center" width="37%"><em>Multi-person monocular depth (<code>1.37m</code>–<code>12.62m</code>)</em></td>
      <td align="center" width="37%"><em>Five <code>160px</code> zones around bollards &amp; pedestrians</em></td>
    </tr>
  </tbody>
</table>

<table>
  <thead>
    <tr>
      <th align="center" width="26%">Live <code>/cam-hi.jpg</code> (<code>3.05 FPS</code>)</th>
      <th align="center" width="37%">Pinhole Distance Model</th>
      <th align="center" width="37%">Step &amp; Drain Grate Detection</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td align="center" width="26%"><img src="docs/assets/esp32cam-live-stream-fps.png" alt="Live ESP32-CAM OV2640 HTTP stream running 5-region YOLO at 3.05 Avg FPS" width="100%" /></td>
      <td align="center" width="37%"><img src="docs/assets/pinhole-distance-geometry.png" alt="Pinhole camera geometry formula Hc/Dc = Ha/Da" width="100%" /></td>
      <td align="center" width="37%"><img src="docs/assets/detection-hole-step.png" alt="Sidewalk curb step (0.56) and drainage grate hole (0.62) hazard detection" width="100%" /></td>
    </tr>
  </tbody>
</table>

---

## Verified Model Benchmarks & Dataset Evolution

All metrics below are extracted directly from the saved PyTorch checkpoints (`weights/*.pt`, `opencv-esp32/*.pt`) and training/inference notebook logs (`notebooks/latest.ipynb`, `notebooks/final.ipynb`).

### Dataset Iterations

| Stage | Classes (`nc`) | Dataset Details | Purpose |
| --- | --- | --- | --- |
| **Jan 25 Baseline** | `30` | `195` total annotated images (`155` train / `20` val in `latest.ipynb`, `20` test). Contains legacy Roboflow/COCO label artifacts (`meatballs`, `tv`, `cavity`, and typos such as `bik`, `tre`, `ste`). | Initial multi-architecture YOLO benchmark (`YOLOv5su`, `YOLOv8n`, `YOLOv5n6u`, `YOLOv11n`, `YOLOv11n-downsampled`). |
| **Jan 25 + Traffic/Road Mod** | `33` | Jan 25 taxonomy extended with `green light`, `red light`, and `damaged road` (`bestv11.pt` in `esp32_websocket`). | Extended intersection & pavement hazard experiments (`mAP50 = 0.628`). |
| **June 2025 Cleaned & Downsampled** | `12–14` | Noisy food/indoor labels removed via [`scripts/image_dataset_cleaner/cleaner.py`](scripts/image_dataset_cleaner/cleaner.py) (`12` classes in `yolov11nmod.pt`), [`sidewalk dataset (jan 25).yaml`](scripts/sklearn_splitter/sidewalk/sidewalk%20dataset%20(jan%2025).yaml) (`13` classes), and [`changeLable.py`](scripts/label-order-changer/changeLable.py) (`14` classes adding `bus`), paired with ESP32-CAM degradation via [`downsampler.py`](scripts/image_downsampler/downsampler.py). | Eliminates class pollution and matches `800x600` JPEG quality-80 OV2640 blur/noise (`yolov11nmod.pt` `mAP50 = 0.499`, `Precision = 0.748`). |

### Checkpoint Comparison (`imgsz=640`, `100` Epochs)

| Model Architecture | Checkpoint | Dataset (`nc`) | Precision | Recall | mAP@0.50 | mAP@0.50:0.95 | Size |
| --- | --- | --- | :---: | :---: | :---: | :---: | :---: |
| **YOLOv5su** | `bestv5.pt` (`best (2).pt`) | Jan 25 (`30`) | `0.715` (`0.717` fused) | `0.446` | **`0.542`** | **`0.292`** | `18.5 MB` |
| **YOLOv11n (Double-Downsampled)** | `yolo11ndown.pt` | Jan 25 Downsampled (`30`) | `0.686` | `0.421` | `0.506` | `0.254` | `5.5 MB` |
| **YOLOv5su (Jan 26 Run)** | `yolov5su_- - 26 january 2025.pt` | Jan 25 (`30`) | `0.818` | `0.468` | `0.496` | `0.268` | `18.5 MB` |
| **YOLOv8n** | `bestv8n.pt` | Jan 25 (`30`) | `0.309` | `0.389` | `0.434` | `0.232` | `6.3 MB` |
| **YOLOv5n6u** | `bestv5w.pt` | Jan 25 (`30`) | `0.710` | `0.306` | `0.414` | `0.243` | `8.6 MB` |
| **YOLOv11n** | `bestv11n.pt` | Jan 25 (`30`) | `0.248` | `0.388` | `0.405` | `0.241` | `5.5 MB` |
| **YOLOv11n (Cleaned 12-Class)** | `yolov11nmod.pt` | June 2025 Cleaned (`12`) | `0.748` | `0.464` | `0.499` | `0.275` | `5.5 MB` |
| **YOLOv11n (Traffic/Road Mod)** | `bestv11.pt` | Extended (`33`) | `0.678` | `0.546` | `0.628` | `0.361` | `5.5 MB` |

### Per-Class Validation & Inference Speed

From [`notebooks/latest.ipynb`](notebooks/latest.ipynb) (`YOLOv5su` fused, `20` validation images, `73` instances):

- **High-performing classes:** `car` (`0.995` mAP50), `pole` (`0.995`), `bollards` (`0.995`), `person` (`0.931`)
- **Challenging small/ground hazards:** `hole` (`0.459` mAP50, `5` instances), `step` (`0.304` mAP50, `36` instances), `tree` (`0.203` mAP50, `7` instances)
- **GPU vs. CPU Latency:**
  - **Tesla T4 GPU forward pass** ([`notebooks/latest.ipynb`](notebooks/latest.ipynb)): **`2.8 ms`** inference (`0.2 ms` preprocess, `0.9 ms` postprocess per `640x640` image; `9.12M` params, `23.9 GFLOPs`)
  - **CPU video/image inference** ([`notebooks/final.ipynb`](notebooks/final.ipynb)): **`313.6 – 524.8 ms`** per `640x384` video frame (`~2–3 FPS`), and `414.8 ms` on a single `640x480` test frame

<p align="center">
  <img src="docs/assets/model-comparison.png" alt="Model checkpoint mAP50 and per-class validation mAP50 comparison chart" width="95%" />
</p>

<p align="center">
  <img src="docs/assets/training-metrics-curve.png" alt="YOLOv5su 100-epoch validation training curves ending at mAP50 0.542 and mAP50-95 0.292" width="95%" />
</p>

---

## Tech Stack

- **Vision & Inference:** Ultralytics (`YOLOv5su`, `YOLOv8n`, `YOLOv11n`), PyTorch, OpenCV
- **Backend & Real-Time Streaming:** FastAPI, Uvicorn, WebSockets, Python-dotenv
- **Emergency Notifications:** Twilio Programmable SMS & Voice REST API
- **Embedded Firmware:** Arduino C++ for ESP32-CAM (`OV2640`, `esp32cam`, `WebServer`), ESP32-WROOM-32 (`WebSocketsServer`), and Arduino Nano (`HC-SR04` ultrasonic ranging + PWM haptic drivers)
- **Hardware CAD:** Cirkit Designer editable `.ckt` projects (`hardware/schematics/`) & high-resolution orthogonal wiring diagrams
- **Desktop Prototype & TTS:** OpenCV DNN (`MobileNet-SSD` baseline), `pyttsx3` offline speech synthesis, HTML5 MJPEG viewer

---

## Quickstart & Reproducibility

### 1. Flash Embedded Firmware

1. **Camera Streamer (`firmware/esp32_cam_http/`):**
   Copy `secrets.h.example` to `secrets.h`, fill in your Wi-Fi credentials, and flash [`esp32_cam_http.ino`](firmware/esp32_cam_http/esp32_cam_http.ino) to an AI-Thinker ESP32-CAM. Note the serial-printed `/cam-hi.jpg` IP.
2. **Smart Walking Stick / Alert Node (`firmware/wearable_alert/`):**
   Copy `secrets.h.example` to `secrets.h`, configure Wi-Fi, and flash [`wearable_alert.ino`](firmware/wearable_alert/wearable_alert.ino) to an ESP32-WROOM-32 wired per [`smart_walking_stick.ckt`](hardware/schematics/smart_walking_stick.ckt) (adjust `tiltPin` to `21` for the cane build or `27` for the bench build).
3. **Wearable Haptic Jacket (`firmware/haptic_jacket/`):**
   Flash [`haptic_jacket.ino`](firmware/haptic_jacket/haptic_jacket.ino) to an Arduino Nano wired to the dual `HC-SR04` sensors and `2N2222` motor driver stages per [`wearable_jacket.ckt`](hardware/schematics/wearable_jacket.ckt).

### 2. Run the FastAPI WebSocket & Emergency Server

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env with ESP32_CAM_URL, YOLO_MODEL_PATH, and Twilio credentials

uvicorn main:app --host 0.0.0.0 --port 8000
```

Endpoints:
- `GET /health` — Server status, active camera URL, and configured model path
- `WS /ws/predict` — Streams `{"speaking": "<decision>", "object": "<closest_label>"}` JSON cues
- `POST /emergency` — Accepts `{"location": "..."}` and dispatches Twilio SMS + voice call

### 3. Run the Desktop Prototype (Optional Local Visualization + TTS)

```bash
cd desktop_prototype
pip install -r requirements.txt
export ESP32_CAM_URL="http://<ESP32_CAM_IP>/cam-hi.jpg"
export YOLO_MODEL_PATH="/path/to/bestv11.pt"
python custom_yolo_implementation.py
```

You can also open [`desktop_prototype/stream.html`](desktop_prototype/stream.html) in a browser (optionally appending `?url=http://<ESP32_CAM_IP>/cam-hi.jpg`) to inspect the raw ESP32-CAM feed.

---

## Project Structure

```text
empower-vision/
├── backend/
│   ├── main.py                              # FastAPI WebSocket inference + Twilio /emergency API
│   ├── requirements.txt                     # Backend Python dependencies
│   └── .env.example                         # Environment template (camera URL, model path, Twilio)
├── firmware/
│   ├── esp32_cam_http/
│   │   ├── esp32_cam_http.ino               # AI-Thinker ESP32-CAM HTTP JPEG server (/cam-lo.jpg, /cam-hi.jpg)
│   │   └── secrets.h.example                # Wi-Fi credential template
│   ├── haptic_jacket/
│   │   └── haptic_jacket.ino                # Arduino Nano dual HC-SR04 -> PWM motor driver firmware
│   └── wearable_alert/
│       ├── wearable_alert.ino               # ESP32 DevKit tilt switch + panic button WebSocket broadcaster
│       └── secrets.h.example                # Wi-Fi credential template
├── hardware/
│   └── schematics/
│       ├── smart_walking_stick.ckt          # Editable Cirkit Designer project (Smart Walking Stick)
│       ├── wearable_jacket.ckt              # Editable Cirkit Designer project (Wearable Haptic Jacket)
│       ├── smart_eyeglasses_esp32cam.ckt    # Editable Cirkit Designer project (ESP32-CAM Vision Unit)
│       └── README.md                        # Pinout verification, electrical safety notes, & SVG export guide
├── desktop_prototype/
│   ├── custom_yolo_implementation.py        # 5-region OpenCV visualizer + pyttsx3 offline TTS
│   ├── object_detection.py                  # Early MobileNet-SSD COCO baseline prototype
│   ├── stream.html                          # Configurable browser MJPEG/JPEG viewer
│   └── requirements.txt                     # Desktop prototype dependencies
├── scripts/
│   ├── dataset_even_shuffler/shuffler.py    # Class-stratified 70/20/10 train/val/test splitter
│   ├── image_dataset_cleaner/cleaner.py     # Remaps 30-class Jan 25 labels to 12 sidewalk classes
│   ├── image_downsampler/downsampler.py     # Simulates ESP32-CAM 800x600 JPEG + blur + sensor noise
│   ├── label-order-changer/changeLable.py   # Remaps class IDs across 14-class label orderings
│   ├── sklearn_splitter/                    # scikit-learn train/val/test splitting helpers & YAML
│   └── README.md                            # Script reference guide
├── notebooks/
│   ├── latest.ipynb                         # YOLOv5su Ultralytics HUB training & T4 validation logs
│   ├── final.ipynb                          # CPU video inference, 5-region logic, and audio generation
│   └── distance.ipynb                       # Segmentation & pinhole distance estimation experiments
├── docs/assets/                             # Hardware photos, Cirkit schematics, comparison montage, charts, & GIFs
├── .gitignore                               # Excludes secrets, virtualenvs, weights (.pt), datasets, raw .mp4
└── LICENSE                                  # MIT License
```

Pre-trained YOLO weights (`bestv11.pt`, `bestv5.pt`, `yolo11ndown.pt`, `yolov11nmod.pt`), full-length ESP32-CAM & sidewalk obstacle detection demo videos (`esp32cam_5kilo_final_demo.mp4`, `esp32cam_5kilo2nd_demo.mp4`, `esp32cam_sidewalk_take2_demo.mp4`, `sidewalk_obstacle_decision_720p.mp4`), and the Cirkit Designer schematic walkthrough video (`empower_vision_cirkit_montage.mp4`) are attached to the [`v1.0.0` GitHub Release](https://github.com/nathnael-desta/empower-vision/releases/tag/v1.0.0).

---

## License

This project is licensed under the [MIT License](LICENSE).
