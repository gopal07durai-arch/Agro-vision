"""
evaluate_baseline.py
---------------------
Measures BASELINE accuracy of the current crop classifier and disease models
using held-out samples from the TRAINING dataset.

Outputs:
  - Per-crop classification accuracy
  - Confusion matrix
  - Per-class precision, recall, F1
  - Top-3 crop confusions
  - Per-crop disease model accuracy

IMPORTANT: We sample ~10% of each class as a mini-test set (not used in training selection).
           This is not a perfect held-out test set but gives a real baseline signal.
"""
import os
import sys
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import json
import numpy as np
from pathlib import Path
from PIL import Image
import tensorflow as tf
from collections import defaultdict

BACKEND = Path(r'c:\Users\gopal\OneDrive\Desktop\trail 2\backend')
BASE_DL = Path(r'C:\Users\gopal\Downloads\Leaf Disease Prediction (DL)')
SUB_MODELS_DIR = BACKEND / 'model' / 'sub_models'

CROPS = ["Blackgram", "Cotton", "Eggplant", "Groundnut", "Paddy", "Sugarcane", "Sunflower", "Tomato", "Turmeric", "Wheat"]

# Dataset folders for crop classifier evaluation
CROP_DATASETS = {
    "Blackgram": BASE_DL / "Blackgram" / "Blackgram-20260306T045652Z-3-001" / "Blackgram",
    "Cotton":    BASE_DL / "cotton" / "cotton disease",
    "Eggplant":  BASE_DL / "eggplant" / "Eggplant Disease Recognition Dataset" / "Original Images (Version 02)",
    "Groundnut": BASE_DL / "groundnut" / "Groundnut_Leaf_dataset" / "train",
    "Paddy":     BASE_DL / "rice" / "Rice_Leaf_AUG",
    "Sugarcane": BASE_DL / "sugarcane" / "Sugarcane_Leaves_Dataset",
    "Sunflower": BASE_DL / "sunflower" / "sunflower_wheat" / "train",
    "Tomato":    BASE_DL / "tomato" / "tomato" / "train",
    "Turmeric":  BASE_DL / "Turmeric" / "Turmeric Plant Disease Augmented Dataset-20260306T050018Z-3-002" / "Turmeric Plant Disease Augmented Dataset",
    "Wheat":     BASE_DL / "wheat" / "cropDiseaseDataset",
}

# Disease model configs (matching model_loader.py exactly)
DISEASE_CONFIGS = {
    "Blackgram": {
        "folder": BASE_DL / "Blackgram" / "Blackgram-20260306T045652Z-3-001" / "Blackgram",
        "size": 224, "norm": "0_255",
        "classes": ["Anthracnose", "Healthy", "Leaf Crinkle", "Powdery Mildew", "Yellow Mosaic"],
        "folder_map": {"anthracnose": "Anthracnose", "healthy": "Healthy", "leaf crinckle": "Leaf Crinkle",
                       "powdery mildew": "Powdery Mildew", "yellow mosaic": "Yellow Mosaic"},
    },
    "Cotton": {
        "folder": BASE_DL / "cotton" / "cotton disease",
        "size": 224, "norm": "0_255",
        "classes": ["Aphids", "Army Worm", "Bacterial Blight", "Healthy", "Powdery Mildew", "Target Spot"],
        "folder_map": {"Aphids": "Aphids", "Army worm": "Army Worm", "Bacterial Blight": "Bacterial Blight",
                       "Healthy": "Healthy", "Powdery Mildew": "Powdery Mildew", "Target spot": "Target Spot"},
    },
    "Paddy": {
        "folder": BASE_DL / "rice" / "Rice_Leaf_AUG",
        "size": 224, "norm": "0_1",
        "classes": ["Leaf Blight", "Brown Spot", "Healthy", "Leaf Blast", "Leaf Scald", "Sheath Blight"],
        "folder_map": {
            "Bacterial Leaf Blight": "Leaf Blight", "Brown Spot": "Brown Spot",
            "Healthy Rice Leaf": "Healthy", "Leaf Blast": "Leaf Blast",
            "Leaf scald": "Leaf Scald", "Sheath Blight": "Sheath Blight"
        },
    },
    "Groundnut": {
        "folder": BASE_DL / "groundnut" / "Groundnut_Leaf_dataset" / "train",
        "size": 150, "norm": "0_1",
        "classes": ["early_leaf_spot_1", "early_rust_1", "healthy_leaf_1", "late_leaf_spot_1", "nutrition_deficiency_1", "rust_1"],
        "folder_map": {k: k for k in ["early_leaf_spot_1", "early_rust_1", "healthy_leaf_1", "late_leaf_spot_1", "nutrition_deficiency_1", "rust_1"]},
    },
    "Sugarcane": {
        "folder": BASE_DL / "sugarcane" / "Sugarcane_Leaves_Dataset",
        "size": 224, "norm": "0_255",
        "classes": ["Healthy", "Red Rot", "Red Rust"],
        "folder_map": {"healthy": "Healthy", "RedRot": "Red Rot", "RedRust": "Red Rust"},
    },
    "Wheat": {
        "folder": BASE_DL / "wheat" / "cropDiseaseDataset",
        "size": 224, "norm": "0_1",
        "classes": ["Leaf Rust", "Loose Smut", "Crown Root Rot", "Healthy"],
        "folder_map": {"Wheat_Leaf_Rust": "Leaf Rust", "Wheat_Loose_Smut": "Loose Smut",
                       "Wheat_crown_root_rot": "Crown Root Rot", "Wheat_healthy": "Healthy"},
    },
}

MAX_PER_CLASS_CROP = 40   # For crop classifier evaluation (per crop)
MAX_PER_CLASS_DISEASE = 30 # For disease model evaluation (per class)
CROP_CLASSIFIER_NORM = "0_255"  # crops classifier uses MobileNetV2 preprocess_input internally
IMAGE_SIZE_CROP = 224


def load_image(path, size, norm):
    img = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
    arr = np.array(img, dtype=np.float32)
    if norm == "0_1":
        arr = arr / 255.0
    return np.expand_dims(arr, axis=0)


def evaluate_crop_classifier(model):
    print("\n" + "="*60)
    print("STAGE 1: CROP CLASSIFIER EVALUATION")
    print("="*60)
    
    all_true = []
    all_pred = []
    top3_matrix = defaultdict(list)  # true_crop -> list of predicted crops
    
    np.random.seed(42)
    
    for crop_idx, crop_name in enumerate(CROPS):
        folder = CROP_DATASETS.get(crop_name)
        if not folder or not folder.exists():
            print(f"  [{crop_name}] MISSING dataset folder")
            continue
        
        imgs = list(folder.rglob("*.jpg")) + list(folder.rglob("*.jpeg")) + \
               list(folder.rglob("*.png")) + list(folder.rglob("*.JPG"))
        
        if not imgs:
            print(f"  [{crop_name}] NO IMAGES FOUND")
            continue
        
        # Use last 10% as "test" samples (not from beginning = lower chance of overlap with training selection)
        n = len(imgs)
        test_imgs = imgs[int(n * 0.85):]  # last 15%
        if len(test_imgs) > MAX_PER_CLASS_CROP:
            test_imgs = test_imgs[:MAX_PER_CLASS_CROP]
        
        correct = 0
        for img_path in test_imgs:
            try:
                arr = load_image(img_path, IMAGE_SIZE_CROP, CROP_CLASSIFIER_NORM)
                preds = model.predict(arr, verbose=0)[0]
                pred_idx = int(np.argmax(preds))
                pred_crop = CROPS[pred_idx]
                
                all_true.append(crop_idx)
                all_pred.append(pred_idx)
                top3_matrix[crop_name].append(pred_crop)
                
                if pred_idx == crop_idx:
                    correct += 1
            except Exception as e:
                pass
        
        acc = (correct / len(test_imgs) * 100) if test_imgs else 0
        print(f"  [{crop_name}] {correct}/{len(test_imgs)} correct = {acc:.1f}%")
    
    # Overall metrics
    all_true = np.array(all_true)
    all_pred = np.array(all_pred)
    
    if len(all_true) == 0:
        print("No test samples found!")
        return
    
    overall_acc = np.mean(all_true == all_pred) * 100
    print(f"\nOVERALL CROP ACCURACY: {overall_acc:.2f}%")
    
    # Confusion Matrix (top errors)
    print("\n--- TOP CONFUSIONS ---")
    for crop_name, preds in top3_matrix.items():
        wrong = [p for p in preds if p != crop_name]
        if wrong:
            from collections import Counter
            counter = Counter(wrong)
            top = counter.most_common(3)
            print(f"  {crop_name} misclassified as: {top}")
    
    # Per-class metrics
    print("\n--- PER-CROP PRECISION/RECALL ---")
    from collections import Counter
    
    for crop_idx, crop_name in enumerate(CROPS):
        mask_true = (all_true == crop_idx)
        mask_pred = (all_pred == crop_idx)
        
        tp = int(np.sum(mask_true & mask_pred))
        fp = int(np.sum(~mask_true & mask_pred))
        fn = int(np.sum(mask_true & ~mask_pred))
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1        = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        
        print(f"  {crop_name}: P={precision:.3f}  R={recall:.3f}  F1={f1:.3f}  (TP={tp} FP={fp} FN={fn})")
    
    return overall_acc


def evaluate_disease_model(crop_name, cfg, model):
    folder = cfg["folder"]
    folder_map = cfg["folder_map"]
    classes = cfg["classes"]
    size = cfg["size"]
    norm = cfg["norm"]
    
    if not folder.exists():
        print(f"  [{crop_name}] Dataset missing: {folder}")
        return None
    
    all_true = []
    all_pred = []
    
    np.random.seed(42)
    
    for subdir_name, class_name in folder_map.items():
        subdir = folder / subdir_name
        if not subdir.exists():
            continue
        
        imgs = list(subdir.rglob("*.jpg")) + list(subdir.rglob("*.jpeg")) + \
               list(subdir.rglob("*.png")) + list(subdir.rglob("*.JPG"))
        
        if not imgs:
            continue
        
        # Last 15% as test
        n = len(imgs)
        test_imgs = imgs[int(n * 0.85):]
        if len(test_imgs) > MAX_PER_CLASS_DISEASE:
            test_imgs = test_imgs[:MAX_PER_CLASS_DISEASE]
        
        class_idx = classes.index(class_name) if class_name in classes else -1
        if class_idx == -1:
            continue
        
        for img_path in test_imgs:
            try:
                arr = load_image(img_path, size, norm)
                preds = model.predict(arr, verbose=0)[0]
                pred_idx = int(np.argmax(preds))
                all_true.append(class_idx)
                all_pred.append(pred_idx)
            except Exception as e:
                pass
    
    if not all_true:
        return None
    
    all_true = np.array(all_true)
    all_pred = np.array(all_pred)
    acc = np.mean(all_true == all_pred) * 100
    return acc


def main():
    print("Loading crop classifier...")
    crop_cls_path = SUB_MODELS_DIR / "crop_classifier.keras"
    if not crop_cls_path.exists():
        print(f"ERROR: crop_classifier.keras missing at {crop_cls_path}")
        sys.exit(1)
    
    crop_cls_model = tf.keras.models.load_model(str(crop_cls_path), compile=False)
    print("Crop classifier loaded.")
    
    crop_acc = evaluate_crop_classifier(crop_cls_model)
    
    print("\n" + "="*60)
    print("STAGE 2: DISEASE MODEL EVALUATION")
    print("="*60)
    
    for crop_name, cfg in DISEASE_CONFIGS.items():
        model_path = SUB_MODELS_DIR / f"{crop_name.lower()}.keras"
        if not model_path.exists():
            print(f"  [{crop_name}] Model missing")
            continue
        
        print(f"\n  Loading {crop_name} disease model...")
        model = tf.keras.models.load_model(str(model_path), compile=False)
        acc = evaluate_disease_model(crop_name, cfg, model)
        
        if acc is not None:
            print(f"  [{crop_name}] Disease Accuracy: {acc:.2f}%")
        else:
            print(f"  [{crop_name}] Could not evaluate (no test data found)")
    
    print("\n" + "="*60)
    print("BASELINE EVALUATION COMPLETE")
    print("="*60)


if __name__ == "__main__":
    main()
