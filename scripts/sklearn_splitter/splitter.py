import os
import shutil
from sklearn.model_selection import train_test_split




# Set paths
source_dir = 'stroke_2'
output_dir = 'stroke_2_split'
categories = ['Normal', 'Bleeding', 'Ischemia']

# Set split ratio
train_ratio = 0.8

# Create target folders
for category in categories:
    os.makedirs(os.path.join(output_dir, 'Training', category), exist_ok=True)
    os.makedirs(os.path.join(output_dir, 'Testing', category), exist_ok=True)

# Split and move files
for category in categories:
    files = os.listdir(os.path.join(source_dir, category))
    train_files, test_files = train_test_split(files, train_size=train_ratio, random_state=42)

    for file in train_files:
        shutil.copy(
            os.path.join(source_dir, category, file),
            os.path.join(output_dir, 'Training', category, file)
        )
    
    for file in test_files:
        shutil.copy(
            os.path.join(source_dir, category, file),
            os.path.join(output_dir, 'Testing', category, file)
        )

print("Dataset split completed.")
