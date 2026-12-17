import os
import urllib.request

import cv2
import numpy as np

# Baseline MobileNet-SSD ESP32-CAM object classification prototype
ESP32_CAM_URL = os.getenv("ESP32_CAM_URL", "http://192.168.70.200/cam-hi.jpg")
CLASS_FILE = os.getenv("COCO_NAMES_PATH", "coco.names")
CONFIG_PATH = os.getenv("SSD_CONFIG_PATH", "ssd_mobilenet_v3_large_coco_2020_01_14.pbtxt")
WEIGHTS_PATH = os.getenv("SSD_WEIGHTS_PATH", "frozen_inference_graph.pb")

win_name = "ESP32 CAMERA"
cv2.namedWindow(win_name, cv2.WINDOW_AUTOSIZE)

with open(CLASS_FILE, "rt") as f:
    class_names = f.read().rstrip("\n").split("\n")

net = cv2.dnn_DetectionModel(WEIGHTS_PATH, CONFIG_PATH)
net.setInputSize(320, 320)
net.setInputScale(1.0 / 127.5)
net.setInputMean((127.5, 127.5, 127.5))
net.setInputSwapRB(True)

while True:
    img_response = urllib.request.urlopen(ESP32_CAM_URL, timeout=5)
    img_np = np.array(bytearray(img_response.read()), dtype=np.uint8)
    img = cv2.imdecode(img_np, -1)
    if img is None:
        continue

    img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
    class_ids, confs, bbox = net.detect(img, confThreshold=0.5)

    if len(class_ids) != 0:
        for class_id, confidence, box in zip(class_ids.flatten(), confs.flatten(), bbox):
            cv2.rectangle(img, box, color=(0, 255, 0), thickness=3)
            cv2.putText(
                img,
                class_names[class_id - 1],
                (box[0] + 10, box[1] + 30),
                cv2.FONT_HERSHEY_COMPLEX,
                1,
                (0, 255, 0),
                2,
            )

    cv2.imshow(win_name, img)
    if (cv2.waitKey(5) & 0xFF) == 27:
        break

cv2.destroyAllWindows()
