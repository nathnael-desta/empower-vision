import os

# Define original and new label orders
original_labels = [
    "bik", "bike", "bollards", "bus", "car", "chair", "fire hydrant",
    "hole", "motorbike", "person", "pole", "rock", "step", "tree"
]

new_labels = [
    "person", "car", "tree", "bike", "step", "pole", "bollards",
    "hole", "motorbike", "fire hydrant", "bik", "rock", "chair", "bus"
]

# Build mapping: old_index -> new_index
label_mapping = {original_labels.index(label): new_labels.index(label) for label in original_labels}

# Folder containing label files
label_folder = "labels"

for filename in os.listdir(label_folder):
    if not filename.endswith(".txt"):
        continue

    filepath = os.path.join(label_folder, filename)
    
    new_lines = []
    with open(filepath, "r") as f:
        for line in f:
            parts = line.strip().split()
            old_class_id = int(parts[0])
            new_class_id = label_mapping[old_class_id]
            new_line = " ".join([str(new_class_id)] + parts[1:])
            new_lines.append(new_line)

    with open(filepath, "w") as f:
        f.write("\n".join(new_lines))
