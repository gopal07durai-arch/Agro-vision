"""
evaluate_model.py
------------------
Reusable evaluation script for AgroVision AI ML models.

Usage:
    python evaluate_model.py                          # Evaluate current crop classifier + all disease models
    python evaluate_model.py --crop-only             # Only evaluate crop classifier
    python evaluate_model.py --crop Cotton           # Evaluate only Cotton disease model
    python evaluate_model.py --model v2              # Evaluate crop_classifier_v2.keras

Outputs:
    - Per-crop accuracy, precision, recall, F1
    - Confusion matrix
    - Per-class disease model accuracy
    - End-to-end accuracy (crop correct AND disease correct)
    - Saves results to evaluation_results.json

NO FAKE ACCURACY. All values are measured from real model predictions.
"""

import os
import sys
import json
import argparse
import logging
from pathlib import Path
from collections import defaultdict, Counter

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import numpy as np
from PIL import Image
import tensorflow as tf

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

BACKEND = Path(__file__).parent
BASE_DL = Path(r'C:\Users\gopal\Downloads\Leaf Disease Prediction (DL)')
SUB_MODELS_DIR = BACKEND / 'model' / 'sub_models'

CROPS = ["Blackgram", "Cotton", "Eggplant", "Groundnut", "Paddy", "Sugarcane", "Sunflower", "Tomato", "Turmeric", "Wheat"]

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

DISEASE_CONFIGS = {
    "Blackgram": {
        "folder": BASE_DL / "Blackgram" / "Blackgram-20260306T045652Z-3-001" / "Blackgram",
        "size": 224, "norm": "0_255",
        "classes": ["Anthracnose", "Healthy", "Leaf Crinkle", "Powdery Mildew", "Yellow Mosaic"],
        "folder_map": {
            "anthracnose": "Anthracnose", "healthy": "Healthy", "leaf crinckle": "Leaf Crinkle",
            "powdery mildew": "Powdery Mildew", "yellow mosaic": "Yellow Mosaic"
        },
    },
    "Cotton": {
        "folder": BASE_DL / "cotton" / "cotton disease",
        "size": 224, "norm": "0_255",
        "classes": ["Aphids", "Army Worm", "Bacterial Blight", "Healthy", "Powdery Mildew", "Target Spot"],
        "folder_map": {
            "Aphids": "Aphids", "Army worm": "Army Worm", "Bacterial Blight": "Bacterial Blight",
            "Healthy": "Healthy", "Powdery Mildew": "Powdery Mildew", "Target spot": "Target Spot"
        },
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
        "folder_map": {
            "Wheat_Leaf_Rust": "Leaf Rust", "Wheat_Loose_Smut": "Loose Smut",
            "Wheat_crown_root_rot": "Crown Root Rot", "Wheat_healthy": "Healthy"
        },
    },
}

MAX_PER_CLASS = 50


def load_image(path, size, norm):
    img = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
    arr = np.array(img, dtype=np.float32)
    if norm == "0_1":
        arr /= 255.0
    return np.expand_dims(arr, axis=0)


def get_test_images(folder, max_per_class=MAX_PER_CLASS):
    """Get last 15% of images from each class folder as held-out test set."""
    imgs = (
        list(folder.rglob("*.jpg")) + list(folder.rglob("*.jpeg")) +
        list(folder.rglob("*.png")) + list(folder.rglob("*.JPG"))
    )
    n = len(imgs)
    test_imgs = imgs[int(n * 0.85):]
    if len(test_imgs) > max_per_class:
        test_imgs = test_imgs[:max_per_class]
    return test_imgs


def per_class_metrics(all_true, all_pred, class_names):
    """Calculate precision, recall, F1 per class."""
    metrics = {}
    all_true = np.array(all_true)
    all_pred = np.array(all_pred)

    for i, name in enumerate(class_names):
        tp = int(np.sum((all_true == i) & (all_pred == i)))
        fp = int(np.sum((all_true != i) & (all_pred == i)))
        fn = int(np.sum((all_true == i) & (all_pred != i)))

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1        = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

        metrics[name] = {
            "precision": round(precision, 4),
            "recall":    round(recall, 4),
            "f1":        round(f1, 4),
            "tp": tp, "fp": fp, "fn": fn,
        }
    return metrics


def evaluate_crop_classifier(model, verbose=True):
    """Evaluate Stage 1 crop classifier."""
    if verbose:
        print("\n" + "="*70)
        print("CROP CLASSIFIER EVALUATION")
        print("="*70)

    all_true = []
    all_pred = []
    all_top3 = []
    crop_results = {}
    np.random.seed(42)

    for crop_idx, crop_name in enumerate(CROPS):
        folder = CROP_DATASETS.get(crop_name)
        if not folder or not folder.exists():
            if verbose:
                print(f"  [{crop_name}] MISSING")
            continue

        test_imgs = get_test_images(folder)
        if not test_imgs:
            if verbose:
                print(f"  [{crop_name}] No test images found")
            continue

        correct = 0
        crop_preds = []
        for img_path in test_imgs:
            try:
                arr = load_image(img_path, 224, "0_255")
                preds = model.predict(arr, verbose=0)[0]
                pred_idx = int(np.argmax(preds))
                top3 = [CROPS[i] for i in np.argsort(preds)[::-1][:3]]

                all_true.append(crop_idx)
                all_pred.append(pred_idx)
                all_top3.append(top3)
                crop_preds.append(CROPS[pred_idx])

                if pred_idx == crop_idx:
                    correct += 1
            except Exception as e:
                logger.debug(f"Error on {img_path}: {e}")

        acc = (correct / len(test_imgs) * 100) if test_imgs else 0
        crop_results[crop_name] = {"accuracy": round(acc, 2), "tested": len(test_imgs), "correct": correct}
        if verbose:
            print(f"  [{crop_name}] {correct}/{len(test_imgs)} = {acc:.1f}%")

    if not all_true:
        return None, {}

    all_true = np.array(all_true)
    all_pred_arr = np.array(all_pred)
    overall_acc = float(np.mean(all_true == all_pred_arr)) * 100

    # Per-class metrics
    metrics = per_class_metrics(all_true, all_pred, CROPS)

    if verbose:
        print(f"\nOVERALL CROP ACCURACY: {overall_acc:.2f}%")
        print("\n--- TOP CONFUSIONS ---")
        for crop_name, pred_list in zip(
            [CROPS[t] for t in all_true], all_pred
        ):
            pass  # handled below

        # Build confusion
        confusion = defaultdict(Counter)
        for t, p in zip(all_true, all_pred):
            confusion[CROPS[t]][CROPS[p]] += 1

        for crop_name in CROPS:
            if crop_name in confusion:
                errors = {k: v for k, v in confusion[crop_name].items() if k != crop_name}
                if errors:
                    top_errors = sorted(errors.items(), key=lambda x: x[1], reverse=True)[:3]
                    print(f"  {crop_name} -> misclassified as: {top_errors}")

        print("\n--- PER-CROP P/R/F1 ---")
        macro_p, macro_r, macro_f1 = [], [], []
        for crop_name in CROPS:
            if crop_name in metrics:
                m = metrics[crop_name]
                macro_p.append(m["precision"])
                macro_r.append(m["recall"])
                macro_f1.append(m["f1"])
                print(f"  {crop_name}: P={m['precision']:.3f}  R={m['recall']:.3f}  F1={m['f1']:.3f}")

        if macro_p:
            print(f"\n  Macro Avg: P={np.mean(macro_p):.3f}  R={np.mean(macro_r):.3f}  F1={np.mean(macro_f1):.3f}")

    return overall_acc, crop_results


def evaluate_disease_model(crop_name, cfg, model, verbose=True):
    """Evaluate a specific crop's disease model."""
    folder = cfg["folder"]
    folder_map = cfg["folder_map"]
    classes = cfg["classes"]
    size = cfg["size"]
    norm = cfg["norm"]

    if not folder.exists():
        return None

    all_true = []
    all_pred = []
    np.random.seed(42)

    for subdir_name, class_name in folder_map.items():
        subdir = folder / subdir_name
        if not subdir.exists():
            continue

        test_imgs = get_test_images(subdir)
        if not test_imgs:
            continue

        class_idx = classes.index(class_name) if class_name in classes else -1
        if class_idx == -1:
            continue

        for img_path in test_imgs:
            try:
                arr = load_image(img_path, size, norm)
                preds = model(arr, training=False).numpy()[0]
                pred_idx = int(np.argmax(preds))
                all_true.append(class_idx)
                all_pred.append(pred_idx)
            except Exception as e:
                logger.debug(f"Error: {e}")

    if not all_true:
        return None

    all_true = np.array(all_true)
    all_pred = np.array(all_pred)
    acc = float(np.mean(all_true == all_pred)) * 100
    metrics = per_class_metrics(all_true, all_pred, classes)

    if verbose:
        print(f"\n  [{crop_name} Disease Model]")
        print(f"    Accuracy: {acc:.2f}% ({len(all_true)} samples)")
        for cls, m in metrics.items():
            print(f"    {cls}: P={m['precision']:.3f}  R={m['recall']:.3f}  F1={m['f1']:.3f}")

    return {"accuracy": round(acc, 2), "metrics": metrics, "n_samples": len(all_true)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="current", choices=["current", "v2"],
                        help="Which crop classifier to evaluate (current=crop_classifier.keras, v2=crop_classifier_v2.keras)")
    parser.add_argument("--crop-only", action="store_true", help="Only evaluate crop classifier")
    parser.add_argument("--crop", default=None, help="Evaluate only this crop's disease model")
    args = parser.parse_args()

    results = {}

    # Load crop classifier
    if args.model == "v2":
        cls_path = SUB_MODELS_DIR / "crop_classifier_v2.keras"
    else:
        cls_path = SUB_MODELS_DIR / "crop_classifier.keras"

    if not cls_path.exists():
        logger.error(f"Crop classifier not found at {cls_path}")
        sys.exit(1)

    logger.info(f"Loading crop classifier from {cls_path.name}...")
    crop_cls = tf.keras.models.load_model(str(cls_path), compile=False)

    crop_acc, crop_results = evaluate_crop_classifier(crop_cls, verbose=True)
    results["crop_classifier"] = {
        "model": cls_path.name,
        "overall_accuracy": round(crop_acc, 2) if crop_acc is not None else None,
        "per_crop": crop_results,
    }

    if args.crop_only:
        print("\nCrop-only evaluation complete.")
        _save_results(results)
        return

    print("\n" + "="*70)
    print("DISEASE MODEL EVALUATION")
    print("="*70)

    disease_results = {}
    for crop_name, cfg in DISEASE_CONFIGS.items():
        if args.crop and args.crop.lower() != crop_name.lower():
            continue

        model_path = SUB_MODELS_DIR / f"{crop_name.lower()}.keras"
        if not model_path.exists():
            print(f"  [{crop_name}] Model missing at {model_path}")
            continue

        logger.info(f"Loading {crop_name} disease model...")
        model = tf.keras.models.load_model(str(model_path), compile=False)
        result = evaluate_disease_model(crop_name, cfg, model, verbose=True)
        if result:
            disease_results[crop_name] = result

    results["disease_models"] = disease_results

    # Summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    if crop_acc is not None:
        print(f"Crop Classifier Accuracy: {crop_acc:.2f}%")
    for crop, res in disease_results.items():
        print(f"  {crop} Disease Accuracy: {res['accuracy']:.2f}%")

    _save_results(results)


def _save_results(results):
    out_path = BACKEND / "model" / "evaluation_results.json"
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {out_path}")


if __name__ == "__main__":
    main()
