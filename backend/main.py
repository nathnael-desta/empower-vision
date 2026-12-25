import asyncio
import os
import urllib.request

import cv2
import numpy as np
from dotenv import load_dotenv
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from twilio.rest import Client
from ultralytics import YOLO

load_dotenv()

app = FastAPI(title="Empower Vision API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

ESP32_CAM_URL = os.getenv("ESP32_CAM_URL", "http://192.168.13.200/cam-hi.jpg")
YOLO_MODEL_PATH = os.getenv("YOLO_MODEL_PATH", "weights/bestv11.pt")
FOCAL_LENGTH = float(os.getenv("FOCAL_LENGTH", "800"))
CALIBRATION_FACTOR = float(os.getenv("CALIBRATION_FACTOR", "0.7"))
DISTANCE_THRESHOLD = float(os.getenv("DISTANCE_THRESHOLD", "5.0"))

FRAME_WIDTH = int(os.getenv("FRAME_WIDTH", "800"))
FRAME_HEIGHT = int(os.getenv("FRAME_HEIGHT", "600"))
NUM_REGIONS = 5
REGION_WIDTH = FRAME_WIDTH // NUM_REGIONS

# Approximate physical heights (meters) for monocular pinhole distance estimation
AVERAGE_SIZES = {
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

_model = None


def get_model() -> YOLO:
    """Lazy-load the YOLO model so the server can start and report config errors cleanly."""
    global _model
    if _model is None:
        _model = YOLO(YOLO_MODEL_PATH)
    return _model


@app.get("/health")
def health_check():
    return {"status": "ok", "model_path": YOLO_MODEL_PATH, "cam_url": ESP32_CAM_URL}


@app.websocket("/ws/predict")
async def websocket_predict(websocket: WebSocket):
    await websocket.accept()
    model = get_model()
    try:
        while True:
            img_response = urllib.request.urlopen(ESP32_CAM_URL, timeout=5)
            img_np = np.array(bytearray(img_response.read()), dtype=np.uint8)
            frame = cv2.imdecode(img_np, cv2.IMREAD_COLOR)
            if frame is None:
                await asyncio.sleep(0.1)
                continue

            # Ultralytics YOLO expects OpenCV BGR ndarray directly
            results = model(frame)

            region_obstacles = [[] for _ in range(NUM_REGIONS)]
            region_labels = [[] for _ in range(NUM_REGIONS)]

            for *xyxy, conf, cls in results[0].boxes.data:
                x1, y1, x2, y2 = map(int, xyxy)
                height = max(1, y2 - y1)
                cls_name = model.names[int(cls)]
                object_size = AVERAGE_SIZES.get(cls_name)

                start_region = max(0, x1 // REGION_WIDTH)
                end_region = min(NUM_REGIONS - 1, x2 // REGION_WIDTH)

                if object_size is not None:
                    calibrated_height = height * CALIBRATION_FACTOR
                    distance = (FOCAL_LENGTH * object_size) / calibrated_height
                    for region_index in range(start_region, end_region + 1):
                        region_obstacles[region_index].append(distance)
                        region_labels[region_index].append(cls_name)
                elif (FRAME_HEIGHT / 1.5) <= height:
                    for region_index in range(start_region, end_region + 1):
                        region_obstacles[region_index].append(2.0)
                        region_labels[region_index].append(cls_name)

            min_distances = [min(region, default=float("inf")) for region in region_obstacles]
            closest_labels = [
                region_labels[i][region_obstacles[i].index(min_distances[i])]
                if region_obstacles[i]
                else None
                for i in range(NUM_REGIONS)
            ]

            if min_distances[2] < DISTANCE_THRESHOLD:
                if all(dist < DISTANCE_THRESHOLD for dist in min_distances):
                    decision = "Obstacle ahead, stop!"
                    detected_object = closest_labels[2]
                elif min_distances[0] < DISTANCE_THRESHOLD or min_distances[1] < DISTANCE_THRESHOLD:
                    decision = "Go right!"
                    detected_object = closest_labels[0] or closest_labels[1]
                elif min_distances[3] < DISTANCE_THRESHOLD or min_distances[4] < DISTANCE_THRESHOLD:
                    decision = "Go left!"
                    detected_object = closest_labels[3] or closest_labels[4]
                else:
                    decision = "Move left or right!"
                    detected_object = closest_labels[2]
            else:
                decision = "Path is clear!"
                detected_object = ""

            await websocket.send_json({"speaking": decision, "object": detected_object or ""})
            await asyncio.sleep(0.1)
    except WebSocketDisconnect:
        print("WebSocket disconnected")


@app.post("/emergency")
async def emergency_alert(request: Request):
    """Trigger a Twilio SMS and voice call alert with the caller-supplied location."""
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_FROM_NUMBER")
    to_number = os.getenv("EMERGENCY_TO_NUMBER")

    if not all([account_sid, auth_token, from_number, to_number]):
        return JSONResponse(
            status_code=500,
            content={
                "message": (
                    "Twilio configuration incomplete. Set TWILIO_ACCOUNT_SID, "
                    "TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER, and EMERGENCY_TO_NUMBER."
                )
            },
        )

    data = await request.json()
    location = data.get("location", "Unknown location")
    client = Client(account_sid, auth_token)

    try:
        call = client.calls.create(
            twiml=(
                "<Response><Say>This is an emergency alert. A visually impaired person "
                "needs help. Please go to the location provided in the SMS immediately."
                "</Say></Response>"
            ),
            to=to_number,
            from_=from_number,
        )

        message_body = (
            "Emergency Alert: A visually impaired person needs immediate assistance. "
            f"Please go to {location} to help."
        )
        message = client.messages.create(
            body=message_body,
            to=to_number,
            from_=from_number,
        )

        return JSONResponse(
            status_code=200,
            content={
                "message": "Emergency alert sent successfully!",
                "call_sid": call.sid,
                "message_sid": message.sid,
            },
        )
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content={"message": f"Failed to send emergency alert: {exc}"},
        )
