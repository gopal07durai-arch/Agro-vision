"""
find_correct_class_order.py
-----------------------------
Finds the ACTUAL class order of Wheat and Cotton disease models
by systematically testing all permutations on known images.
"""
import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import numpy as np
from pathlib import Path
from PIL import Image
import tensorflow as tf
from itertools import permutations

BACKEND = Path(r'c:\Users\gopal\OneDrive\Desktop\trail 2\backend')
BASE_DL = Path(r'C:\Users\gopal\Downloads\Leaf Disease Prediction (DL)')
SUB_MODELS_DIR = BACKEND / 'model' / 'sub_models'


def load_image(path, size, norm):
    img = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
    arr = np.array(img, dtype=np.float32)
    if norm == "0_1":
        arr /= 255.0
    return np.expand_dims(arr, axis=0)


def find_class_order(model, folder, size, norm, n_classes):
    """
    For each class folder, collect average softmax output.
    The index with highest activation for that folder is likely that folder's class index.
    """
    folder_avg = {}
    for subdir in sorted(folder.iterdir()):
        if not subdir.is_dir():
            continue
        imgs = list(subdir.rglob("*.jpg")) + list(subdir.rglob("*.jpeg")) + list(subdir.rglob("*.png"))
        if not imgs:
            continue
        test_imgs = imgs[:10]
        all_preds = []
        for img_path in test_imgs:
            try:
                arr = load_image(img_path, size, norm)
                preds = model.predict(arr, verbose=0)[0]
                all_preds.append(preds)
            except:
                pass
        if all_preds:
            avg = np.mean(all_preds, axis=0)
            folder_avg[subdir.name] = avg
            print(f"  Folder '{subdir.name}': avg_preds = {[f'{v:.3f}' for v in avg]}")

    print("\n  Best index per folder:")
    for folder_name, avg in folder_avg.items():
        best_idx = int(np.argmax(avg))
        best_conf = float(avg[best_idx])
        print(f"    '{folder_name}' -> index {best_idx} (conf={best_conf:.3f})")

    return folder_avg


def try_both_norms(model_path, folder, size, n_classes):
    """Try both [0,1] and [0,255] normalization to see which works better."""
    model = tf.keras.models.load_model(str(model_path), compile=False)

    for norm_mode in ["0_1", "0_255"]:
        print(f"\n--- Testing norm={norm_mode} ---")
        avg_max = []
        for subdir in sorted(folder.iterdir()):
            if not subdir.is_dir():
                continue
            imgs = list(subdir.rglob("*.jpg"))[:5]
            if not imgs:
                continue
            preds_all = []
            for img_path in imgs:
                try:
                    arr = load_image(img_path, size, norm_mode)
                    p = model.predict(arr, verbose=0)[0]
                    preds_all.append(p)
                except:
                    pass
            if preds_all:
                avg = np.mean(preds_all, axis=0)
                best = float(np.max(avg))
                avg_max.append(best)
        if avg_max:
            print(f"  Average max confidence with norm={norm_mode}: {np.mean(avg_max):.4f}")


print("="*60)
print("WHEAT DISEASE MODEL CLASS ORDER DETECTION")
print("="*60)
wheat_model = tf.keras.models.load_model(str(SUB_MODELS_DIR / "wheat.keras"), compile=False)
wheat_folder = BASE_DL / "wheat" / "cropDiseaseDataset"
print(f"\nSubdirs in wheat dataset: {[d.name for d in sorted(wheat_folder.iterdir()) if d.is_dir()]}")
print(f"\nTesting with norm=0_1:")
find_class_order(wheat_model, wheat_folder, size=224, norm="0_1", n_classes=4)

print("\n")
print("="*60)
print("COTTON DISEASE MODEL CLASS ORDER DETECTION")
print("="*60)
cotton_folder = BASE_DL / "cotton" / "cotton disease"
print(f"\nSubdirs in cotton dataset: {[d.name for d in sorted(cotton_folder.iterdir()) if d.is_dir()]}")
print(f"\nTesting norms:")
try_both_norms(SUB_MODELS_DIR / "cotton.keras", cotton_folder, size=224, n_classes=6)
cotton_model = tf.keras.models.load_model(str(SUB_MODELS_DIR / "cotton.keras"), compile=False)
print(f"\nWith norm=0_255:")
find_class_order(cotton_model, cotton_folder, size=224, norm="0_255", n_classes=6)

print("\nDone.")
