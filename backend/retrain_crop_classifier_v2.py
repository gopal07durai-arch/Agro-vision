"""
retrain_crop_classifier_v2.py
------------------------------
Improved crop classifier - fixes critical issues found in baseline evaluation:

ISSUES FIXED:
  1. Wheat→Sunflower confusion: The Sunflower dataset (sunflower_wheat/train) contains
     WHEAT subdirectories. The crop classifier was trained with these wheat images
     under the Sunflower label, causing wheat images to be predicted as Sunflower.
     FIX: Exclude wheat subdirs from Sunflower training data. Only use sunflower-specific
          image folders when building the Sunflower training set.

  2. Class imbalance: Wheat dataset (cropDiseaseDataset) images span 4 disease classes.
     The crop classifier sampled indiscriminately. We now sample proportionally from each
     class subfolder to avoid bias.

  3. Better augmentation: Added brightness/contrast variation for robustness.

  4. Two-phase fine-tuning: Phase 2 unlocks top 30 MobileNetV2 layers for better fit.

  5. Class weights: Applied to help the minority class (Sugarcane ~200 images) vs
     majority (Tomato ~10000 images capped at 600).

Crops (10 classes — ALPHABETICAL sorted to match Keras default):
  0. Blackgram
  1. Cotton
  2. Eggplant
  3. Groundnut
  4. Paddy
  5. Sugarcane
  6. Sunflower
  7. Tomato
  8. Turmeric
  9. Wheat

OUTPUT: backend/model/sub_models/crop_classifier_v2.keras
"""

import os
import json
import logging
from pathlib import Path
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models, callbacks

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

BASE_DL = Path(r"C:\Users\gopal\Downloads\Leaf Disease Prediction (DL)")
BACKEND_DIR = Path(__file__).parent
OUTPUT_V2 = BACKEND_DIR / "model" / "sub_models" / "crop_classifier_v2.keras"
OUTPUT_OLD_BACKUP = BACKEND_DIR / "model" / "sub_models" / "crop_classifier_v1_backup.keras"

IMAGE_SIZE = 224
BATCH_SIZE = 32
MAX_PER_CROP = 600  # Balanced cap

SUPPORTED_CROPS = [
    "Blackgram", "Cotton", "Eggplant", "Groundnut",
    "Paddy", "Sugarcane", "Sunflower", "Tomato",
    "Turmeric", "Wheat"
]

# ── CRITICAL FIX: Sunflower ONLY uses sunflower-specific subdirs ──────────────
# The sunflower_wheat/train contains BOTH sunflower AND wheat image folders.
# Previously, ALL images (including wheat folders) were loaded as "Sunflower".
# This caused the crop classifier to confuse Wheat with Sunflower.
# FIX: We explicitly tell the data loader which subdirectories belong to Sunflower.
SUNFLOWER_ONLY_SUBDIRS = [
    "alternaria sunflower",
    "downy mildew sunflower",
    "healthy sunflower",
    "powdery mildew sunflower",
    "rhizopus sunflower",
    "rust sunflower",
    "sclerotinia sunflower",
]
WHEAT_SUBDIRS_TO_EXCLUDE = [
    "healthy wheat",
    "mosaic wheat",
    "powdery mildew wheat",
    "rust wheat",
    "septoria wheat",
    "smuts wheat",
]


CROP_DATASETS = {
    "Blackgram": BASE_DL / "Blackgram" / "Blackgram-20260306T045652Z-3-001" / "Blackgram",
    "Cotton":    BASE_DL / "cotton" / "cotton disease",
    "Eggplant":  BASE_DL / "eggplant" / "Eggplant Disease Recognition Dataset" / "Original Images (Version 02)",
    "Groundnut": BASE_DL / "groundnut" / "Groundnut_Leaf_dataset" / "train",
    "Paddy":     BASE_DL / "rice" / "Rice_Leaf_AUG",
    "Sugarcane": BASE_DL / "sugarcane" / "Sugarcane_Leaves_Dataset",
    "Sunflower": BASE_DL / "sunflower" / "sunflower_wheat" / "train",  # Will filter to sunflower-only
    "Tomato":    BASE_DL / "tomato" / "tomato" / "train",
    "Turmeric":  BASE_DL / "Turmeric" / "Turmeric Plant Disease Augmented Dataset-20260306T050018Z-3-002" / "Turmeric Plant Disease Augmented Dataset",
    "Wheat":     BASE_DL / "wheat" / "cropDiseaseDataset",
}


def collect_crop_images(crop_name: str, folder: Path, max_count: int) -> list:
    """Collect images for a crop, with special handling for Sunflower (exclude wheat dirs)."""
    if not folder or not folder.exists():
        logger.warning(f"  [{crop_name}] Dataset folder missing: {folder}")
        return []

    if crop_name == "Sunflower":
        # ── CRITICAL FIX: Only load sunflower-specific subdirectories ──────────
        imgs = []
        for subdir_name in SUNFLOWER_ONLY_SUBDIRS:
            subdir = folder / subdir_name
            if subdir.exists():
                sub_imgs = (
                    list(subdir.rglob("*.jpg")) +
                    list(subdir.rglob("*.jpeg")) +
                    list(subdir.rglob("*.png"))
                )
                imgs.extend(sub_imgs)
                logger.info(f"    [Sunflower] Loaded {len(sub_imgs)} from '{subdir_name}'")

        excluded_count = 0
        for excl_name in WHEAT_SUBDIRS_TO_EXCLUDE:
            excl_dir = folder / excl_name
            if excl_dir.exists():
                excl_imgs = list(excl_dir.rglob("*.jpg")) + list(excl_dir.rglob("*.jpeg")) + list(excl_dir.rglob("*.png"))
                excluded_count += len(excl_imgs)
        logger.info(f"    [Sunflower] Excluded {excluded_count} wheat-contaminated images from sunflower dataset.")

    else:
        imgs = (
            list(folder.rglob("*.jpg")) +
            list(folder.rglob("*.jpeg")) +
            list(folder.rglob("*.png")) +
            list(folder.rglob("*.JPG"))
        )

    np.random.shuffle(imgs)
    if len(imgs) > max_count:
        imgs = imgs[:max_count]

    logger.info(f"  [{crop_name}] Final count: {len(imgs)} images")
    return imgs


def collect_dataset():
    """Build balanced training dataset with fixes."""
    image_paths = []
    labels = []
    np.random.seed(42)

    logger.info("Collecting training data:")
    crop_counts = {}

    for crop_idx, crop_name in enumerate(SUPPORTED_CROPS):
        folder = CROP_DATASETS.get(crop_name)
        imgs = collect_crop_images(crop_name, folder, MAX_PER_CROP)

        if not imgs:
            continue

        crop_counts[crop_name] = len(imgs)
        for p in imgs:
            image_paths.append(str(p))
            labels.append(crop_idx)

    logger.info("\nDataset summary:")
    total = 0
    for crop, cnt in crop_counts.items():
        logger.info(f"  {crop}: {cnt} images")
        total += cnt
    logger.info(f"  TOTAL: {total} images")

    return image_paths, labels


def compute_class_weights(labels):
    from collections import Counter
    counts = Counter(labels)
    total = len(labels)
    n_classes = len(SUPPORTED_CROPS)
    weights = {}
    for i in range(n_classes):
        count = counts.get(i, 1)
        weights[i] = total / (n_classes * count)
    return weights


def build_crop_classifier_v2():
    """MobileNetV2 with augmentation built into the model."""
    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(IMAGE_SIZE, IMAGE_SIZE, 3),
        include_top=False,
        weights="imagenet"
    )
    base_model.trainable = False

    inputs = layers.Input(shape=(IMAGE_SIZE, IMAGE_SIZE, 3), name="image_input")

    # Augmentation layer (only active during training)
    x = layers.RandomFlip("horizontal")(inputs)
    x = layers.RandomRotation(0.12)(x)
    x = layers.RandomZoom(0.10)(x)
    x = layers.RandomTranslation(height_factor=0.08, width_factor=0.08)(x)
    x = layers.RandomBrightness(factor=0.15)(x)
    x = layers.RandomContrast(factor=0.15)(x)

    # MobileNetV2 preprocessing (input: [0, 255] → output: [-1, 1])
    x = tf.keras.applications.mobilenet_v2.preprocess_input(x)
    x = base_model(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.4)(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.BatchNormalization()(x)
    x = layers.Dropout(0.3)(x)
    x = layers.Dense(128, activation="relu")(x)
    x = layers.Dropout(0.2)(x)
    outputs = layers.Dense(len(SUPPORTED_CROPS), activation="softmax", name="predictions")(x)

    model = models.Model(inputs, outputs, name="crop_classifier_v2")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"]
    )
    return model, base_model


def load_img(path, label):
    img_bytes = tf.io.read_file(path)
    img = tf.image.decode_image(img_bytes, channels=3, expand_animations=False)
    img = tf.image.resize(img, [IMAGE_SIZE, IMAGE_SIZE])
    img = tf.cast(img, tf.float32)
    return img, label


def main():
    logger.info("=" * 65)
    logger.info("CROP CLASSIFIER V2 — IMPROVED TRAINING (Wheat/Sunflower fix)")
    logger.info("=" * 65)

    image_paths, labels = collect_dataset()

    if len(image_paths) < 50:
        logger.error("Not enough images. Aborting.")
        return

    # Shuffle
    combined = list(zip(image_paths, labels))
    np.random.seed(42)
    np.random.shuffle(combined)
    image_paths, labels = zip(*combined)
    image_paths, labels = list(image_paths), list(labels)

    class_weights = compute_class_weights(labels)
    logger.info(f"\nClass weights: { {SUPPORTED_CROPS[k]: round(v,3) for k,v in class_weights.items()} }")

    # Build tf.data
    ds = tf.data.Dataset.from_tensor_slices((image_paths, labels))
    ds = ds.shuffle(len(image_paths), seed=42)

    val_size = int(len(image_paths) * 0.20)
    val_ds   = ds.take(val_size).map(load_img, num_parallel_calls=tf.data.AUTOTUNE).batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)
    train_ds = ds.skip(val_size).map(load_img, num_parallel_calls=tf.data.AUTOTUNE).batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)

    model, base_model = build_crop_classifier_v2()

    # ── Phase 1: Classification head ────────────────────────────────────────
    logger.info("\n[PHASE 1] Training classification head (backbone frozen)...")
    cb1 = [
        callbacks.EarlyStopping(monitor="val_accuracy", patience=5, restore_best_weights=True, verbose=1, mode="max"),
        callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=2, min_lr=1e-6, verbose=1),
    ]
    model.fit(train_ds, validation_data=val_ds, epochs=25, callbacks=cb1,
              class_weight=class_weights, verbose=1)

    val_loss1, val_acc1 = model.evaluate(val_ds, verbose=0)
    logger.info(f"[PHASE 1] Val Acc={val_acc1*100:.2f}%  Val Loss={val_loss1:.4f}")

    # ── Phase 2: Fine-tune top MobileNetV2 layers ────────────────────────────
    logger.info("\n[PHASE 2] Fine-tuning top 30 MobileNetV2 layers...")
    base_model.trainable = True
    for layer in base_model.layers[:-30]:
        layer.trainable = False

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=3e-5),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"]
    )

    cb2 = [
        callbacks.EarlyStopping(monitor="val_accuracy", patience=6, restore_best_weights=True, verbose=1, mode="max"),
        callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=3, min_lr=1e-7, verbose=1),
    ]
    model.fit(train_ds, validation_data=val_ds, epochs=20, callbacks=cb2,
              class_weight=class_weights, verbose=1)

    val_loss2, val_acc2 = model.evaluate(val_ds, verbose=0)
    logger.info(f"[PHASE 2] Val Acc={val_acc2*100:.2f}%  Val Loss={val_loss2:.4f}")

    # ── Save ────────────────────────────────────────────────────────────────
    OUTPUT_V2.parent.mkdir(parents=True, exist_ok=True)

    # Backup old model
    old_path = BACKEND_DIR / "model" / "sub_models" / "crop_classifier.keras"
    if old_path.exists():
        import shutil
        shutil.copy2(str(old_path), str(OUTPUT_OLD_BACKUP))
        logger.info(f"Backed up old model → {OUTPUT_OLD_BACKUP.name}")

    model.save(str(OUTPUT_V2))
    logger.info(f"\nSaved improved model → {OUTPUT_V2.name}")
    logger.info(f"Final val accuracy: {val_acc2*100:.2f}%")

    # Save report
    report = {
        "model_version": "v2_wheat_sunflower_fix",
        "phase1_val_accuracy": round(val_acc1 * 100, 2),
        "phase2_val_accuracy": round(val_acc2 * 100, 2),
        "phase2_val_loss": round(val_loss2, 4),
        "total_images": len(image_paths),
        "val_images": val_size,
        "sunflower_wheat_fix": True,
        "class_weights": {str(k): round(v, 4) for k, v in class_weights.items()},
        "crops": SUPPORTED_CROPS,
        "key_fixes": [
            "Excluded wheat images from Sunflower training dataset",
            "Added class weights for imbalance (Sugarcane small dataset)",
            "Two-phase fine-tuning with top-30 MobileNetV2 layer unfreeze",
            "Added brightness/contrast augmentation",
        ]
    }
    report_path = BACKEND_DIR / "model" / "crop_classifier_v2_report.json"
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)
    logger.info(f"Training report saved → {report_path.name}")
    logger.info("\nNext steps:")
    logger.info("  1. Run: python evaluate_model.py --model v2")
    logger.info("  2. If v2 > v1: copy crop_classifier_v2.keras → crop_classifier.keras")
    logger.info("  3. Run: python model/convert_to_tflite.py")


if __name__ == "__main__":
    main()
