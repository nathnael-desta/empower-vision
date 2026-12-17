old_classes = [
  "dog", "person", "cat", "tv", "car", "meatballs", "marinara sauce", "tomato soup", "chicken noodle soup",
  "french onion soup", "chicken breast", "ribs", "pulled pork", "hamburger", "cavity", "tree", "bike", "step",
  "stick", "pole", "bollards", "hole", "motorbike", "fire hydrant", "bik", "rock", "personw", "tre", "step\\", "ste"
]

# Classes you want to keep
keep_indices = [1, 4, 15, 16, 17, 19, 20, 21, 22, 23, 24, 25]

# Build mapping from old -> new index
class_map = {old_idx: new_idx for new_idx, old_idx in enumerate(keep_indices)}


import os

def process_labels(label_dir, output_dir):
    os.makedirs(output_dir, exist_ok=True)

    for fname in os.listdir(label_dir):
        if not fname.endswith('.txt'):
            continue

        with open(os.path.join(label_dir, fname), 'r') as f:
            lines = f.readlines()

        new_lines = []
        for line in lines:
            parts = line.strip().split()
            class_id = int(parts[0])
            if class_id in class_map:
                parts[0] = str(class_map[class_id])  # remap class
                new_lines.append(' '.join(parts))

        # Save updated label file
        with open(os.path.join(output_dir, fname), 'w') as f:
            f.write('\n'.join(new_lines))


process_labels('labels/train', 'labels_cleaned/train')
process_labels('labels/val', 'labels_cleaned/val')
process_labels('labels/test', 'labels_cleaned/test')  # if you have test labels