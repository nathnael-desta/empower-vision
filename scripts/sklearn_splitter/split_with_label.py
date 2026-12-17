import os
import shutil
from sklearn.model_selection import train_test_split

# Input paths
base_dir = 'sidewalk'
images_dir = os.path.join(base_dir, 'images')
labels_dir = os.path.join(base_dir, 'labels')

# Output path
output_base = 'sidewalk_split'

# Make output folders
for split in ['train', 'val', 'test']:
    os.makedirs(os.path.join(output_base, split, 'images'), exist_ok=True)
    os.makedirs(os.path.join(output_base, split, 'labels'), exist_ok=True)

# Get all image files
image_files = [f for f in os.listdir(images_dir) if f.lower().endswith(('.jpg', '.png', '.jpeg'))]

# Ensure each image has a label
image_files = [f for f in image_files if os.path.exists(os.path.join(labels_dir, os.path.splitext(f)[0] + '.txt'))]

# Split: 80% train, 10% val, 10% test
train_files, temp_files = train_test_split(image_files, train_size=0.8, random_state=42)
val_files, test_files = train_test_split(temp_files, train_size=0.5, random_state=42)

# Function to copy image and label
def copy_files(file_list, split):
    for file in file_list:
        name, _ = os.path.splitext(file)
        image_src = os.path.join(images_dir, file)
        label_src = os.path.join(labels_dir, name + '.txt')

        image_dst = os.path.join(output_base, split, 'images', file)
        label_dst = os.path.join(output_base, split, 'labels', name + '.txt')

        shutil.copy(image_src, image_dst)
        shutil.copy(label_src, label_dst)

# Copy files
copy_files(train_files, 'train')
copy_files(val_files, 'val')
copy_files(test_files, 'test')

print("Dataset split completed.")
