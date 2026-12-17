# Empower Vision

**An edge-to-cloud assistive vision wearable for visually impaired pedestrians, pairing an ESP32-CAM OV2640 stream with YOLO obstacle detection, five-region monocular distance estimation, WebSocket audio navigation cues, and an ESP32 tilt/button Twilio emergency alert unit.**

<p align="center">
  <img src="docs/assets/demo-ethiopian-sidewalk.gif" alt="Real-time 5-region sidewalk obstacle detection and navigation cue demo" width="58%" />
  <img src="docs/assets/hardware-bench-setup.jpg" alt="Hardware bench prototype with ESP32-CAM, breadboard alert circuit, and ESP32 DevKit" width="38%" />
</p>

---

## Problem & Approach

Standard white canes detect ground-level obstacles only within arm's reach and cannot warn users about upcoming open drains, uneven curbs, overhanging branches, parked vehicles, or crowded sidewalks ahead. Empower Vision splits the problem into three lightweight layers:

1. **Five-Region Spatial Zone Analysis:** Each `800x600` frame from the wearable ESP32-CAM is divided into five vertical `160px` columns (`Region 1` far-left through `Region 5` far-right). Every detected bounding box is assigned to the horizontal zone(s) it spans. If the center zone (`Region 3`) contains an obstacle within `DISTANCE_THRESHOLD`, the decision engine checks left (`Regions 1-2`) and right (`Regions 4-5`) clearances and emits concise directional cues (`"Go right!"`, `"Go left!"`, `"Move left or right!"`, `"Obstacle ahead, stop!"`, or `"Path is clear!"`).
2. **Monocular Pinhole Distance Estimation:** Rather than adding stereo cameras or depth sensors, object distance is estimated from bounding-box pixel height using known average object heights $H_a$ (e.g., `person: 1.7m`, `car: 1.5m`, `pole: 2.0m`, `bollards: 0.9m`, `step: 0.25m`), calibrated focal length ($f = 800\text{ px}$), and a scale factor:
   $$\text{distance} = \frac{f \times H_a}{h_{\text{bbox}} \times \text{calibration\_factor}}$$
   For uncalibrated classes occupying at least two-thirds of the frame height (`h_bbox >= frame_height / 1.5`), a conservative `2.0 m` proximity fallback triggers an avoidance cue.
3. **Wearable Tilt & Panic Emergency Fallback:** A separate ESP32 DevKit node monitors a tilt switch (`GPIO 27`) and a manual panic button (`GPIO 13`). Sustained tilt triggers a local warning indicator after `3 s` (`GPIO 12`) and an escalated alert after `15 s` (`GPIO 14`), broadcasting a trigger over WebSocket so the FastAPI backend dispatches a Twilio SMS (with location payload) and automated voice call via `POST /emergency`.

---

## System Architecture

```mermaid
flowchart LR
    subgraph Wearable["Wearable Hardware (ESP32)"]
        CAM["ESP32-CAM (OV2640)<br/>HTTP JPEG /cam-hi.jpg (800x600)"]
        TILT["Wearable ESP32 (tiltcheck)<br/>Tilt GPIO 27 + Panic GPIO 13<br/>Immediate/Delayed LEDs"]
    end

    subgraph Backend["FastAPI Inference & Alert Server"]
        API["FastAPI + Ultralytics YOLO<br/>5-Region Zone Partitioning<br/>Pinhole Distance Estimation"]
        WS["WebSocket /ws/predict<br/>JSON {speaking, object}"]
        EM["POST /emergency<br/>Location + Escalation"]
    end

    subgraph Output["User Feedback & Caregiver Alerts"]
        TTS["Audio Navigation Prompts<br/>(Client / Desktop pyttsx3 TTS)"]
        TW["Twilio REST API<br/>Emergency SMS + Voice Call"]
    end

    CAM -- "Wi-Fi HTTP JPEG frames" --> API
    API --> WS
    WS -- "Real-time spoken cues" --> TTS
    TILT -- "WebSocket / Tilt & Button trigger" --> EM
    EM -- "TWILIO_ACCOUNT_SID / AUTH_TOKEN" --> TW
```

---

## Hardware Prototype & Field Demos

### Wearable & Bench Electronics

| Full Bench Prototype | ESP32-CAM OV2640 + MB102 Supply | ESP32 DevKit Alert Circuit |
| :---: | :---: | :---: |
| <img src="docs/assets/hardware-bench-setup.jpg" alt="ESP32-CAM, breadboard LEDs/button, and ESP32 DevKit powered via USB/power bank" width="280"/> | <img src="docs/assets/hardware-esp32-cam.jpg" alt="Close-up of AI-Thinker ESP32-CAM OV2640 mounted on MB102 3.3V/5V breadboard power module" width="280"/> | <img src="docs/assets/hardware-wearable-alert.jpg" alt="ESP32 DevKit wired to piezo buzzer, tactile panic button, and red/green status LEDs" width="280"/> |
| *ESP32-CAM stream node, breadboard alert indicators, and wearable ESP32 DevKit* | *AI-Thinker ESP32-CAM (`OV2640`) with MB102 regulated breadboard power* | *Wearable ESP32 DevKit (`tiltcheck`) with tactile panic button, buzzer, and LEDs* |

### Five-Region Navigation & Monocular Distance Estimation

<p align="center">
  <img src="docs/assets/demo-five-region-navigation.gif" alt="Five-region navigation debug overlay switching between Path is clear and Move left or right" width="49%" />
  <img src="docs/assets/five-region-decision.png" alt="Five-region bounding box partitioning issuing Go right decision around bollards and pedestrians" width="49%" />
</p>

<p align="center">
  <img src="docs/assets/pinhole-distance-geometry.png" alt="Pinhole camera geometry formula Hc/Dc = Ha/Da" width="49%" />
  <img src="docs/assets/campus-distance-result.jpg" alt="Campus multi-person pinhole distance estimation output" width="49%" />
</p>

<p align="center">
  <img src="docs/assets/detection-hole-step.png" alt="Sidewalk curb step (0.56) and drainage grate hole (0.62) hazard detection" width="60%" />
</p>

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
- **Embedded Firmware:** Arduino C++ for ESP32-CAM (`OV2640`, `esp32cam`, `WebServer`) & ESP32 DevKit (`WebSocketsServer`)
- **Desktop Prototype & TTS:** OpenCV DNN (`MobileNet-SSD` baseline), `pyttsx3` offline speech synthesis, HTML5 MJPEG viewer

---

## Quickstart & Reproducibility

### 1. Flash ESP32 Firmware

1. **Camera Streamer (`firmware/esp32_cam_http/`):**
   Copy `secrets.h.example` to `secrets.h`, fill in your Wi-Fi credentials, and flash [`esp32_cam_http.ino`](firmware/esp32_cam_http/esp32_cam_http.ino) to an AI-Thinker ESP32-CAM. Note the serial-printed `/cam-hi.jpg` IP.
2. **Wearable Tilt/Panic Node (`firmware/wearable_alert/`):**
   Copy `secrets.h.example` to `secrets.h`, configure Wi-Fi, and flash [`wearable_alert.ino`](firmware/wearable_alert/wearable_alert.ino) to an ESP32 DevKit wired with the tilt switch (`GPIO 27`), panic button (`GPIO 13`), immediate LED (`GPIO 12`), and delayed LED (`GPIO 14`).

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
│   └── wearable_alert/
│       ├── wearable_alert.ino               # ESP32 DevKit tilt switch + panic button WebSocket broadcaster
│       └── secrets.h.example                # Wi-Fi credential template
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
├── docs/assets/                             # Hardware photos, extracted report figures, charts, & GIFs
├── .gitignore                               # Excludes secrets, virtualenvs, weights (.pt), datasets, raw .mp4
└── LICENSE                                  # MIT License
```

---

## License

This project is licensed under the [MIT License](LICENSE).
