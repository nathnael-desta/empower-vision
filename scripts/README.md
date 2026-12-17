# Dataset & Preprocessing Scripts

Utilities used to curate, clean, balance, and simulate ESP32-CAM image degradation on the custom sidewalk hazard dataset.

| Script | Purpose |
| --- | --- |
| `image_dataset_cleaner/cleaner.py` | Remaps the noisy 30-class Jan 2025 taxonomy (which included COCO/food artifacts and typos like `bik`, `tre`, `ste`) down to 12 sidewalk hazard classes. |
| `label-order-changer/changeLable.py` | Re-indexes YOLO label files between alphabetical and canonical class orderings across 14 classes. |
| `image_downsampler/downsampler.py` | Simulates ESP32-CAM OV2640 optics (`800x600`, JPEG quality `80`, `3x3` Gaussian blur, Gaussian sensor noise) for domain-matched training. |
| `dataset_even_shuffler/shuffler.py` | Class-stratified recursive train/val/test splitter (`0.7 / 0.2 / 0.1`) ensuring unique image assignment across splits. |
| `sklearn_splitter/split_with_label.py` | `scikit-learn` `80/10/10` train/val/test splitter verifying paired image and YOLO `.txt` label files. |
| `sklearn_splitter/splitter.py` | General `scikit-learn` `80/20` classification directory splitter template. |
| `sklearn_splitter/sidewalk/sidewalk dataset (jan 25).yaml` | YOLO dataset YAML for the 13-class cleaned sidewalk hazard schema. |
