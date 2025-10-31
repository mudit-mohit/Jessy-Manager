import os
import shutil

# paths
root = "/Users/appdev/Downloads/jessy-manager/datasets/CHV"
images_dir = os.path.join(root, "images")
labels_dir = os.path.join(root, "annotations")
split_dir = os.path.join(root, "data split")

out_root = os.path.join(root, "yolov5_format")
os.makedirs(out_root, exist_ok=True)

# target subfolders
for split in ["train", "valid", "test"]:
    os.makedirs(os.path.join(out_root, "images", split), exist_ok=True)
    os.makedirs(os.path.join(out_root, "labels", split), exist_ok=True)

# First, let's see what image files actually exist in the images directory
print("Available image extensions in images directory:")
image_files = os.listdir(images_dir)
extensions = set(os.path.splitext(f)[1].lower() for f in image_files if os.path.isfile(os.path.join(images_dir, f)))
print(f"Found extensions: {extensions}")

# process each split
for split in ["train", "valid", "test"]:
    split_file = os.path.join(split_dir, f"{split}.txt")
    
    if not os.path.exists(split_file):
        print(f"Warning: Split file not found: {split_file}")
        continue
        
    print(f"\nProcessing {split} split...")
    
    with open(split_file, "r") as f:
        lines = f.read().splitlines()

    copied_count = 0
    missing_count = 0
    missing_files = []
    
    for line in lines:
        img_name = line.strip()
        
        # EXTRACT JUST THE FILENAME FROM THE PATH
        # Split files contain paths like "CHV_dataset/images/ppe_1305.jpg"
        # We need to extract just "ppe_1305.jpg"
        if "/" in img_name:
            # Extract just the filename from the path
            img_name = os.path.basename(img_name)
        
        # Handle different possible image extensions
        possible_extensions = [".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"]
        img_file = None
        
        # Try exact match first
        exact_path = os.path.join(images_dir, img_name)
        if os.path.exists(exact_path):
            img_file = exact_path
        else:
            # Try different extensions
            base_name = os.path.splitext(img_name)[0]  # Remove any extension from the split file
            for ext in possible_extensions:
                potential_img = os.path.join(images_dir, base_name + ext)
                if os.path.exists(potential_img):
                    img_file = potential_img
                    break
        
        if img_file is None:
            # Try case-insensitive search as last resort
            base_name_lower = os.path.splitext(img_name)[0].lower()
            for actual_file in image_files:
                if os.path.splitext(actual_file)[0].lower() == base_name_lower:
                    img_file = os.path.join(images_dir, actual_file)
                    break
        
        # Corresponding label file (always .txt)
        if img_file:
            base_name = os.path.splitext(os.path.basename(img_file))[0]
            label_file = os.path.join(labels_dir, base_name + ".txt")
        else:
            base_name = os.path.splitext(img_name)[0]
            label_file = os.path.join(labels_dir, base_name + ".txt")

        if img_file and os.path.exists(img_file) and os.path.exists(label_file):
            # Copy files
            shutil.copy(img_file, os.path.join(out_root, "images", split, os.path.basename(img_file)))
            shutil.copy(label_file, os.path.join(out_root, "labels", split, os.path.basename(label_file)))
            copied_count += 1
        else:
            missing_info = {
                'split_file_entry': line.strip(),  # Original line from split file
                'extracted_filename': img_name,    # Extracted filename
                'image_found': bool(img_file and os.path.exists(img_file)),
                'label_found': os.path.exists(label_file) if label_file else False,
                'image_path': img_file,
                'label_path': label_file
            }
            missing_files.append(missing_info)
            missing_count += 1
    
    print(f"{split}: {copied_count} files copied, {missing_count} missing")
    
    # Print details of missing files for debugging
    if missing_files:
        print(f"Missing files details for {split}:")
        for i, missing in enumerate(missing_files[:5]):  # Show first 5 missing files
            print(f"  {i+1}. Original: '{missing['split_file_entry']}'")
            print(f"     Extracted: '{missing['extracted_filename']}'")
            print(f"     Image found: {missing['image_found']} ({missing['image_path']})")
            print(f"     Label found: {missing['label_found']} ({missing['label_path']})")
        if len(missing_files) > 5:
            print(f"  ... and {len(missing_files) - 5} more missing files")

print("\nDataset conversion completed!")

# Verify the output structure
print("\nOutput structure:")
for split in ["train", "valid", "test"]:
    img_path = os.path.join(out_root, "images", split)
    label_path = os.path.join(out_root, "labels", split)
    
    if os.path.exists(img_path):
        img_count = len([f for f in os.listdir(img_path) if os.path.isfile(os.path.join(img_path, f))])
    else:
        img_count = 0
        
    if os.path.exists(label_path):
        label_count = len([f for f in os.listdir(label_path) if os.path.isfile(os.path.join(label_path, f))])
    else:
        label_count = 0
        
    print(f"{split}: {img_count} images, {label_count} labels")

# Additional verification - check if images and labels match
print("\nVerifying image-label matches:")
for split in ["train", "valid", "test"]:
    img_path = os.path.join(out_root, "images", split)
    label_path = os.path.join(out_root, "labels", split)
    
    if os.path.exists(img_path) and os.path.exists(label_path):
        image_files = set(os.path.splitext(f)[0] for f in os.listdir(img_path) if f.lower().endswith(('.jpg', '.jpeg', '.png')))
        label_files = set(os.path.splitext(f)[0] for f in os.listdir(label_path) if f.endswith('.txt'))
        
        missing_labels = image_files - label_files
        missing_images = label_files - image_files
        
        if missing_labels:
            print(f"{split}: {len(missing_labels)} images missing labels")
        if missing_images:
            print(f"{split}: {len(missing_images)} labels missing images")
        if not missing_labels and not missing_images:
            print(f"{split}: All images have corresponding labels ✓")