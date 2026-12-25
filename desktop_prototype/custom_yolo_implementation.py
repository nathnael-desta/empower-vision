import os
import time
import urllib.request
from collections import deque

import cv2
import numpy as np
import pyttsx3
from ultralytics import YOLO

YOLO_MODEL_PATH = os.getenv("YOLO_MODEL_PATH", "weights/yolov11nmod.pt")
ESP32_CAM_URL = os.getenv("ESP32_CAM_URL", "http://192.168.16.200/cam-hi.jpg")
FOCAL_LENGTH = float(os.getenv("FOCAL_LENGTH", "800"))
CALIBRATION_FACTOR = float(os.getenv("CALIBRATION_FACTOR", "0.9"))
DISTANCE_THRESHOLD = float(os.getenv("DISTANCE_THRESHOLD", "5.0"))

model = YOLO(YOLO_MODEL_PATH)

average_sizes = {
    "person": 1.7,
    "car": 1.5,
    "bicycle": 1.0,
    "motorcycle": 1.0,
    "bus": 3.0,
    "truck": 3.0,
    "dog": 0.5,
    "cat": 0.3,
    "tree": 2.5,
    "bench": 0.5,
    "fire hydrant": 0.9,
    "pole": 2.0,
    "sign": 1.2,
    "traffic light": 3.0,
    "potted plant": 0.5,
    "luggage": 0.5,
    "wheelchair": 0.6,
    "chair": 0.8,
    "bike": 1.15,
    "motorbike": 1.2,
    "bollards": 0.9,
    "step": 0.25,
    "rock": 0.2,
}

win_name = "ESP32 CAMERA"
cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
cv2.resizeWindow(win_name, 800, 600)

frame_width = 800
frame_height = 600
NUM_REGIONS = 5
region_width = frame_width // NUM_REGIONS

fps_window = deque(maxlen=15)
prev_time = time.time()

engine = pyttsx3.init()
engine.setProperty("rate", 150)

previous_decision = None

while True:
    img_response = urllib.request.urlopen(ESP32_CAM_URL, timeout=5)
    img_np = np.array(bytearray(img_response.read()), dtype=np.uint8)
    frame = cv2.imdecode(img_np, -1)
    if frame is None:
        continue

    # Ultralytics YOLO expects OpenCV BGR ndarray directly
    results = model(frame)

    region_obstacles = [[] for _ in range(NUM_REGIONS)]

    for *xyxy, conf, cls in results[0].boxes.data:
        x1, y1, x2, y2 = map(int, xyxy)
        height = max(1, y2 - y1)

        cls_name = model.names[int(cls)]
        object_size = average_sizes.get(cls_name)
        start_region = max(0, x1 // region_width)
        end_region = min(NUM_REGIONS - 1, x2 // region_width)

        if object_size is not None:
            calibrated_height = height * CALIBRATION_FACTOR
            distance = (FOCAL_LENGTH * object_size) / calibrated_height

            for region_index in range(start_region, end_region + 1):
                region_obstacles[region_index].append(distance)

            label = f"{cls_name}: {distance:.2f}m"
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, label, (x1, y1 + 20), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 3)
        else:
            if (frame_height / 1.5) <= height:
                for region_index in range(start_region, end_region + 1):
                    region_obstacles[region_index].append(2)

            label = f"{cls_name}"
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, label, (x1, y1 + 20), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 3)
            print(f"Size for {cls_name} not known, cannot calculate distance.")

    for i in range(1, NUM_REGIONS):
        x_pos = i * region_width
        cv2.line(frame, (x_pos, 0), (x_pos, frame_height), (255, 255, 0), 2)

    min_distances = [min(region, default=float("inf")) for region in region_obstacles]

    for i, region_distances in enumerate(min_distances):
        print(f"Region {i + 1}: Minimum distance = {region_distances:.2f} meters")

    if min_distances[2] < DISTANCE_THRESHOLD:
        if all(dist < DISTANCE_THRESHOLD for dist in min_distances):
            decision = "Obstacle ahead, stop!"
        elif min_distances[0] < DISTANCE_THRESHOLD or min_distances[1] < DISTANCE_THRESHOLD:
            decision = "Go right!"
        elif min_distances[3] < DISTANCE_THRESHOLD or min_distances[4] < DISTANCE_THRESHOLD:
            decision = "Go left!"
        else:
            decision = "Move left or right!"
    else:
        decision = "Path is clear!"

    if decision != previous_decision:
        print(f"[SPEAKING]: {decision}")
        engine.say(decision)
        engine.runAndWait()
        previous_decision = decision

    cv2.putText(frame, decision, (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)

    curr_time = time.time()
    fps = 1 / max(1e-6, curr_time - prev_time)
    prev_time = curr_time

    fps_window.append(fps)
    avg_fps = sum(fps_window) / len(fps_window)
    cv2.putText(frame, f"Avg FPS: {avg_fps:.2f}", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)

    cv2.imshow(win_name, frame)

    if (cv2.waitKey(1) & 0xFF) == 27:
        break

cv2.destroyAllWindows()
