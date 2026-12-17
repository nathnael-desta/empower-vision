import os
import shutil
from collections import defaultdict
import random

# --- Configuration ---
# For reproducibility of shuffling
RANDOM_SEED = 42
random.seed(RANDOM_SEED)

# Base directories for images and labels
# The script will now search recursively within these for source files.
# Output split folders (train, val, test) will be created inside these base directories,
# after the original train/val/test (if they exist and contain source files) are processed.
IMG_DIR = "images"
LBL_DIR = "labels"

# Define dataset splits and their ratios
SPLITS = ["train", "val", "test"] # These are the names of the NEW output folders
# Ratios for train, validation, and test sets. Must sum to 1.0.
SPLIT_RATIO = [0.7, 0.2, 0.1]

# Ensure split ratios sum to approximately 1.0
if abs(sum(SPLIT_RATIO) - 1.0) > 1e-9:
    print(f"‼️ Error: SPLIT_RATIO must sum to 1.0. Current sum is {sum(SPLIT_RATIO)}.")
    exit()
# --- End Configuration ---

def create_directory_if_not_exists(path):
    """Helper function to create a directory."""
    os.makedirs(path, exist_ok=True)

def get_source_label_paths(label_directory_root):
    """
    Scans the label_directory_root and its subdirectories (recursively) for .txt label files.
    It will ignore any subdirectories that match the names in SPLITS when constructing NEW output paths,
    but will read from them if they contain source .txt files.
    """
    source_paths = []
    if not os.path.isdir(label_directory_root):
        print(f"‼️ Error: Source label directory '{label_directory_root}' not found or is not a directory.")
        return None # Indicate error

    print(f"Recursively scanning for .txt files in '{label_directory_root}'...")
    for dirpath, _, filenames in os.walk(label_directory_root):
        for fname in filenames:
            if fname.endswith(".txt"):
                # Check if the file is in one of the directories that will be an output split.
                # This is to handle cases where source files are already in folders like 'labels/train'.
                # The full path will be used for reading.
                source_paths.append(os.path.join(dirpath, fname))
    
    if not source_paths:
        print(f"‼️ Error: No .txt label files found recursively in '{label_directory_root}'.")
        print("   Please ensure your .txt files are somewhere within this directory structure.")
        return [] # Indicate no files found
        
    print(f"✅ Found {len(source_paths)} label files recursively in '{label_directory_root}'.")
    return source_paths

def find_corresponding_image(label_path, image_directory_root, base_label_dir_root):
    """
    Finds the corresponding image file for a given label file,
    considering parallel subdirectory structures.
    Example: if label_path is 'labels/train/001.txt', base_label_dir_root is 'labels',
             and image_directory_root is 'images', it looks for 'images/train/001.jpg'.
    """
    label_filename = os.path.basename(label_path)
    base_name = os.path.splitext(label_filename)[0]

    # Determine the relative path of the label file from its root directory
    # e.g., if label_path = "/path/to/labels/train/001.txt" and base_label_dir_root = "/path/to/labels"
    # relative_label_dir = "train"
    relative_label_path = os.path.relpath(label_path, base_label_dir_root)
    relative_subdir = os.path.dirname(relative_label_path) # "train" or "" if in root

    for ext in [".jpg", ".jpeg", ".png"]:
        image_filename = base_name + ext
        # Construct potential image path using the same relative subdirectory
        potential_img_path = os.path.join(image_directory_root, relative_subdir, image_filename)
        if os.path.exists(potential_img_path):
            return potential_img_path
    
    # Fallback: if image is directly in image_directory_root (less likely for user's structure)
    for ext in [".jpg", ".jpeg", ".png"]:
        image_filename = base_name + ext
        potential_img_path = os.path.join(image_directory_root, image_filename)
        if os.path.exists(potential_img_path):
            print(f"   (Note: Found corresponding image {potential_img_path} for label {label_path} in root of image directory, not parallel subdir.)")
            return potential_img_path

    return None

def build_class_to_files_map(label_paths, image_dir_root, base_label_dir_root):
    """
    Builds a map from class ID to a list of (image_path, label_path) tuples.
    """
    class_map = defaultdict(list)
    found_image_count = 0
    skipped_labels_count = 0

    print("\nProcessing files and mapping images to labels...")
    for lbl_path in label_paths:
        # Ensure paths are absolute for robust comparison and operations, or at least normalized
        abs_lbl_path = os.path.abspath(lbl_path)
        abs_image_dir_root = os.path.abspath(image_dir_root)
        abs_base_label_dir_root = os.path.abspath(base_label_dir_root)

        img_path = find_corresponding_image(abs_lbl_path, abs_image_dir_root, abs_base_label_dir_root)
        
        if not img_path:
            print(f"⚠️ Skipping label: No corresponding image found for {abs_lbl_path} (expected parallel structure in '{abs_image_dir_root}').")
            skipped_labels_count += 1
            continue
        
        found_image_count += 1
        
        try:
            with open(abs_lbl_path, 'r') as f:
                lines = f.readlines()
            
            if not lines:
                print(f"⚠️ Skipping label: File {abs_lbl_path} is empty.")
                skipped_labels_count +=1
                continue

            class_ids_in_file = set()
            for line_num, line in enumerate(lines):
                if line.strip(): 
                    parts = line.strip().split()
                    if not parts: 
                        print(f"⚠️ Warning: Malformed or empty line {line_num+1} in {abs_lbl_path}. Skipping line.")
                        continue
                    class_ids_in_file.add(int(parts[0]))
            
            if not class_ids_in_file:
                print(f"⚠️ Skipping label: No valid class IDs found in {abs_lbl_path} after parsing.")
                skipped_labels_count += 1
                continue

            for class_id in class_ids_in_file:
                class_map[class_id].append((os.path.abspath(img_path), abs_lbl_path)) # Store absolute paths

        except ValueError as e:
            print(f"⚠️ Error parsing class ID in {abs_lbl_path}: {e}. Skipping this file.")
            skipped_labels_count += 1
            continue
        except IndexError as e:
            print(f"⚠️ Error parsing line (likely malformed) in {abs_lbl_path}: {e}. Skipping this file.")
            skipped_labels_count += 1
            continue
        except Exception as e:
            print(f"⚠️ An unexpected error occurred while processing {abs_lbl_path}: {e}. Skipping this file.")
            skipped_labels_count += 1
            continue
            
    print(f"✅ Found corresponding images for {found_image_count} labels.")
    if skipped_labels_count > 0:
        print(f"⚠️ Skipped {skipped_labels_count} labels due to missing images or errors during parsing.")
    
    if not class_map:
        print("‼️ Error: No valid image-label pairs were collected for any class.")
        print("   This could be due to all labels missing images, or errors in all label files.")
        print("   Output folders will likely be empty. Please check logs.")
    
    return class_map

def prepare_output_directories(base_dirs, splits_list_for_output):
    """
    Clears and recreates the NEW split directories (train, val, test)
    within each base directory (e.g., images/, labels/).
    These are the TARGET directories for the new split.
    """
    print("\nClearing and recreating NEW output split directories...")
    for base_dir in base_dirs:
        for split_name in splits_list_for_output: # Use the defined SPLITS for output folder names
            split_dir_path = os.path.join(base_dir, split_name) # e.g. images/train (new)
            if os.path.exists(split_dir_path):
                print(f"  Clearing existing output directory: {split_dir_path}")
                for item_name in os.listdir(split_dir_path):
                    item_path = os.path.join(split_dir_path, item_name)
                    try:
                        if os.path.isfile(item_path) or os.path.islink(item_path):
                            os.unlink(item_path)
                        elif os.path.isdir(item_path):
                            shutil.rmtree(item_path)
                    except Exception as e:
                        print(f"    Error clearing item {item_path}: {e}")
            else:
                print(f"  Creating new output directory: {split_dir_path}")
            create_directory_if_not_exists(split_dir_path)
    print("✅ NEW Output split directories prepared.")

def split_dataset(class_to_files_map, splits_list, split_ratios_list):
    """
    Splits the dataset based on class information.
    Ensures each image is assigned to only one split.
    Distributes files for each class according to specified ratios.
    """
    final_splits_data = {split_name: set() for split_name in splits_list}
    used_image_paths = set() # Tracks absolute paths of images already assigned

    print("\nSplitting dataset by class (ensuring unique image assignment)...")
    
    sorted_class_ids = sorted(class_to_files_map.keys())

    for class_id in sorted_class_ids:
        files_for_this_class = list(set(class_to_files_map[class_id])) # Pairs of (abs_img_path, abs_lbl_path)
        random.shuffle(files_for_this_class) 

        total_files_for_class = len(files_for_this_class)
        if total_files_for_class == 0:
            continue

        calculated_counts = [int(total_files_for_class * ratio) for ratio in split_ratios_list]
        remainder = total_files_for_class - sum(calculated_counts)
        
        for i in range(remainder):
            calculated_counts[i % len(splits_list)] += 1
        
        current_split_counts = {
            splits_list[0]: calculated_counts[0], 
            splits_list[1]: calculated_counts[1], 
            splits_list[2]: calculated_counts[2]  
        }

        file_pointer_for_class = 0 
        
        for split_idx, split_name in enumerate(splits_list):
            target_count_for_split = current_split_counts[split_name]
            added_to_this_split_for_class = 0
            
            while added_to_this_split_for_class < target_count_for_split and \
                  file_pointer_for_class < total_files_for_class:
                
                img_path, lbl_path = files_for_this_class[file_pointer_for_class] # These are absolute paths
                
                if img_path not in used_image_paths:
                    final_splits_data[split_name].add((img_path, lbl_path))
                    used_image_paths.add(img_path) 
                    added_to_this_split_for_class += 1
                
                file_pointer_for_class += 1 
    
    print("✅ Dataset splitting logic complete.")
    return final_splits_data

def copy_files_to_split_dirs(final_splits_data, img_base_dir_root, lbl_base_dir_root):
    """
    Copies the image and label files to their respective NEW split directories.
    Source paths are absolute, target directories are relative to roots.
    """
    print("\nCopying files into NEW output split directories...")
    total_copied_files = 0
    for split_name, file_pairs in final_splits_data.items(): # split_name is 'train', 'val', or 'test'
        if not file_pairs:
            print(f"  No files to copy for NEW '{split_name}' split.")
            continue
        
        # These are the NEW output directories, e.g., images/train, labels/train
        img_split_target_dir = os.path.join(img_base_dir_root, split_name)
        lbl_split_target_dir = os.path.join(lbl_base_dir_root, split_name)

        create_directory_if_not_exists(img_split_target_dir)
        create_directory_if_not_exists(lbl_split_target_dir)

        copied_for_this_split = 0
        for img_path_src, lbl_path_src in file_pairs: # These are absolute source paths
            try:
                if not os.path.exists(img_path_src):
                    print(f"‼️ Warning: Source image file missing, cannot copy: {img_path_src}")
                    continue
                if not os.path.exists(lbl_path_src):
                    print(f"‼️ Warning: Source label file missing, cannot copy: {lbl_path_src}")
                    continue

                # Target filename is just the base name of the source file
                shutil.copy2(img_path_src, os.path.join(img_split_target_dir, os.path.basename(img_path_src)))
                shutil.copy2(lbl_path_src, os.path.join(lbl_split_target_dir, os.path.basename(lbl_path_src)))
                total_copied_files += 2 
                copied_for_this_split +=1
            except FileNotFoundError as e: 
                print(f"‼️ Error copying file (FileNotFound): {e}.")
            except Exception as e:
                print(f"‼️ An unexpected error occurred during copy of {img_path_src} or {lbl_path_src}: {e}")
        print(f"  Copied {copied_for_this_split} image-label pairs to NEW '{split_name}' output directories.")

    if total_copied_files == 0 and any(len(s) > 0 for s in final_splits_data.values()):
         print("‼️ Warning: `final_splits_data` had entries, but no files were copied. Check copy logic and paths.")
    elif total_copied_files == 0:
        print("No files were processed or assigned to splits for copying. NEW Output directories might be empty.")
    else:
        print(f"✅ Successfully copied {total_copied_files // 2} image-label pairs in total to NEW output directories.")


def main():
    """
    Main function to orchestrate the dataset splitting process.
    """
    print("Starting dataset splitting process...")
    # Use absolute paths for root directories for clarity and robustness
    abs_img_dir = os.path.abspath(IMG_DIR)
    abs_lbl_dir = os.path.abspath(LBL_DIR)
    print(f"Image root directory (source scan & target splits): {abs_img_dir}")
    print(f"Label root directory (source scan & target splits): {abs_lbl_dir}")
    print(f"IMPORTANT: The script will read files recursively from these roots.")
    print(f"           NEW output splits ('{'/'.join(SPLITS)}') will be created/cleared within these roots.")


    source_label_files = get_source_label_paths(abs_lbl_dir)
    if source_label_files is None: 
        print("Exiting due to label directory error.")
        return
    if not source_label_files: 
        print("Exiting as no source label files were found.")
        return

    # Pass absolute root paths for consistent path handling
    class_file_map = build_class_to_files_map(source_label_files, abs_img_dir, abs_lbl_dir)
    if not class_file_map:
        print("Exiting as no class-to-file map could be built (e.g., all labels skipped).")
        return

    # Prepare the NEW output directories (e.g., images/train, labels/train etc. as defined in SPLITS)
    prepare_output_directories([abs_img_dir, abs_lbl_dir], SPLITS)
    
    final_split_assignments = split_dataset(class_file_map, SPLITS, SPLIT_RATIO)

    copy_files_to_split_dirs(final_split_assignments, abs_img_dir, abs_lbl_dir)

    print("\n--- Dataset Split Summary (in NEW output directories) ---")
    for split_name in SPLITS:
        # Paths to the NEWLY CREATED split directories
        new_img_split_path = os.path.join(abs_img_dir, split_name)
        new_lbl_split_path = os.path.join(abs_lbl_dir, split_name)
        
        num_img_in_split = 0
        if os.path.exists(new_img_split_path):
            num_img_in_split = len(os.listdir(new_img_split_path))
        
        num_lbl_in_split = 0
        if os.path.exists(new_lbl_split_path):
            num_lbl_in_split = len(os.listdir(new_lbl_split_path))
            
        print(f"NEW Split '{split_name}': {num_img_in_split} images, {num_lbl_in_split} labels.")
        if num_img_in_split != num_lbl_in_split:
            print(f"  ⚠️ Warning: Mismatch in image and label count for NEW '{split_name}' split!")
    
    print("\n✅ Done! Dataset splitting process complete.")

if __name__ == "__main__":
    main()
