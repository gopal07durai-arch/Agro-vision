"""
diagnose_class_order.py
------------------------
Diagnoses actual class order of each disease model by testing on known images
from each class folder. This verifies whether model_loader.py has the correct
class order.

CRITICAL: If class order is wrong, we're showing the wrong disease label!
"""
import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import numpy as np
from pathlib import Path
from PIL import Image
import tensorflow as tf

BACKEND = Path(r'c:\Users\gopal\OneDrive\Desktop\trail 2\backend')
BASE_DL = Path(r'C:\Users\gopal\Downloads\Leaf Disease Prediction (DL)')
SUB_MODELS_DIR = BACKEND / 'model' / 'sub_models'


def load_image(path, size, norm):
    img = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
    arr = np.array(img, dtype=np.float32)
    if norm == "0_1":
        arr /= 255.0
    return np.expand_dims(arr, axis=0)


def diagnose_model(model_name, model_path, folder, folder_map, classes, size, norm):
    """Test each class folder to find which output index is activated."""
    print(f"\n{'='*60}")
    print(f"DIAGNOSING: {model_name}")
    print(f"{'='*60}")
    print(f"Expected class order in model_loader.py: {classes}")
    print(f"Folder map: {folder_map}")
    print()

    if not model_path.exists():
        print(f"  MODEL MISSING: {model_path}")
        return

    model = tf.keras.models.load_model(str(model_path), compile=False)

    for subdir_name, expected_class in folder_map.items():
        subdir = folder / subdir_name
        if not subdir.exists():
            print(f"  Folder MISSING: {subdir}")
            continue

        imgs = list(subdir.rglob("*.jpg")) + list(subdir.rglob("*.jpeg")) + list(subdir.rglob("*.png"))
        if not imgs:
            print(f"  No images in: {subdir}")
            continue

        # Test first 5 images
        test_imgs = imgs[:5]
        pred_counts = [0] * len(classes)

        for img_path in test_imgs:
            try:
                arr = load_image(img_path, size, norm)
                preds = model.predict(arr, verbose=0)[0]
                pred_idx = int(np.argmax(preds))
                pred_counts[pred_idx] += 1
            except Exception as e:
                print(f"    Error: {e}")

        # Find dominant prediction
        top_idx = int(np.argmax(pred_counts))
        top_class = classes[top_idx]
        correct = (top_class == expected_class)

        status = "[OK]" if correct else f"[WRONG] model predicts '{top_class}' but folder is '{expected_class}'"
        print(f"  Folder '{subdir_name}' -> Expected: '{expected_class}' | Model predicts: {dict(zip(classes, pred_counts))} => {status}")


def main():
    # ── Wheat Disease Model ────────────────────────────────────────────────────
    diagnose_model(
        "WHEAT",
        SUB_MODELS_DIR / "wheat.keras",
        BASE_DL / "wheat" / "cropDiseaseDataset",
        folder_map={
            "Wheat_Leaf_Rust": "Leaf Rust",
            "Wheat_Loose_Smut": "Loose Smut",
            "Wheat_crown_root_rot": "Crown Root Rot",
            "Wheat_healthy": "Healthy",
        },
        classes=["Leaf Rust", "Loose Smut", "Crown Root Rot", "Healthy"],
        size=224, norm="0_1",
    )

    # ── Cotton Disease Model ───────────────────────────────────────────────────
    diagnose_model(
        "COTTON",
        SUB_MODELS_DIR / "cotton.keras",
        BASE_DL / "cotton" / "cotton disease",
        folder_map={
            "Aphids": "Aphids",
            "Army worm": "Army Worm",
            "Bacterial Blight": "Bacterial Blight",
            "Healthy": "Healthy",
            "Powdery Mildew": "Powdery Mildew",
            "Target spot": "Target Spot",
        },
        classes=["Aphids", "Army Worm", "Bacterial Blight", "Healthy", "Powdery Mildew", "Target Spot"],
        size=224, norm="0_255",
    )

    # ── Paddy Disease Model ────────────────────────────────────────────────────
    diagnose_model(
        "PADDY",
        SUB_MODELS_DIR / "paddy.keras",
        BASE_DL / "rice" / "Rice_Leaf_AUG",
        folder_map={
            "Bacterial Leaf Blight": "Leaf Blight",
            "Brown Spot": "Brown Spot",
            "Healthy Rice Leaf": "Healthy",
            "Leaf Blast": "Leaf Blast",
            "Leaf scald": "Leaf Scald",
            "Sheath Blight": "Sheath Blight",
        },
        classes=["Leaf Blight", "Brown Spot", "Healthy", "Leaf Blast", "Leaf Scald", "Sheath Blight"],
        size=224, norm="0_1",
    )

    print("\n" + "="*60)
    print("DIAGNOSIS COMPLETE")
    print("="*60)


if __name__ == "__main__":
    main()
