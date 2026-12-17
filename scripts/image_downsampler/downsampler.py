import cv2
import numpy as np
import os

# Paths
# input_folder = 'dataset/original'
# output_folder = 'dataset/degraded'
input_test_folder = 'images/test'
input_train_folder = 'images/train'
input_val_folder = 'images/val'
output_test_folder = 'downsampled/test'
output_train_folder = 'downsampled/train'
output_val_folder = 'downsampled/val'


os.makedirs(output_test_folder, exist_ok=True)
os.makedirs(output_train_folder, exist_ok=True)
os.makedirs(output_val_folder, exist_ok=True)

# Simulate ESP32-CAM quality
def degrade_image(img, target_res=(800, 600), jpeg_quality=80, blur_kernel=(3, 3), noise_std=10):
    h, w = img.shape[:2]

    # Step 1: Downscale to ESP32 resolution
    img_small = cv2.resize(img, target_res, interpolation=cv2.INTER_LINEAR)

    # Step 2: JPEG compression
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), jpeg_quality]
    _, encimg = cv2.imencode('.jpg', img_small, encode_param)
    img_compressed = cv2.imdecode(encimg, 1)

    # Step 3: Add Gaussian Blur (mimic optics blur)
    img_blurred = cv2.GaussianBlur(img_compressed, blur_kernel, 0)

    # Step 4: Add Gaussian Noise
    noise = np.random.normal(0, noise_std, img_blurred.shape).astype(np.int16)
    img_noisy = np.clip(img_blurred.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    # Step 5: Upscale back to original size
    img_final = cv2.resize(img_noisy, (w, h), interpolation=cv2.INTER_LINEAR)

    return img_final

# Process all images
input_folders = [input_test_folder, input_train_folder, input_val_folder]
output_folders = [output_test_folder, output_train_folder, output_val_folder]
for input_folder, output_folder in zip(input_folders, output_folders):
    for filename in os.listdir(input_folder):
        if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
            input_path = os.path.join(input_folder, filename)
            output_path = os.path.join(output_folder, filename)

            img = cv2.imread(input_path)
            degraded = degrade_image(img)
            cv2.imwrite(output_path, degraded)
            print(f"Saved: {output_path}")
