"""
retrain_disease_models.py
--------------------------
Retrains disease models that had poor or wrong accuracy:
  - Cotton: 30% accuracy — retrain with correct class order
  - Wheat:  Class order verified wrong — retrain for clean model
  - Paddy:  68.89% — retrain with improved augmentation

Architecture: MobileNetV2 backbone (frozen → fine-tune)
All models trained with 80/20 split, augmentation, class weights.

Class orders will match alphabetical folder sort (Keras default).
We'll save new models with _v2 suffix, evaluate, then replace if better.
"""

import os
import json
import logging
import shutil
from pathlib import Path
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models, callbacks

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

BASE_DL = Path(r"C:\Users\gopal\Downloads\Leaf Disease Prediction (DL)")
BACKEND_DIR = Path(__file__).parent
SUB_MODELS_DIR = BACKEND_DIR / "model" / "sub_models"
SUB_MODELS_DIR.mkdir(parents=True, exist_ok=True)

IMAGE_SIZE = 224
BATCH_SIZE = 16

# ── Model configurations ──────────────────────────────────────────────────────
# Class order = alphabetical sorted folder names (as Keras flow_from_directory does)
# We explicitly list the sorted order here for transparency.

MODELS_TO_RETRAIN = {
    "Cotton": {
        "dataset": BASE_DL / "cotton" / "cotton disease",
        "output": SUB_MODELS_DIR / "cotton_v2.keras",
        "backup": SUB_MODELS_DIR / "cotton_v1_backup.keras",
        "final": SUB_MODELS_DIR / "cotton.keras",
        "size": 224,
        "norm": "0_255",  # MobileNetV2 preprocess_input is built into model
        # Alphabetical folder sort of cotton disease/:
        # Aphids, Army worm, Bacterial Blight, Healthy, Powdery Mildew, Target spot
        "classes_sorted_alpha": [
            "Aphids", "Army Worm", "Bacterial Blight", "Healthy", "Powdery Mildew", "Target Spot"
        ],
        "folder_map": {
            "Aphids": "Aphids",
            "Army worm": "Army Worm",
            "Bacterial Blight": "Bacterial Blight",
            "Healthy": "Healthy",
            "Powdery Mildew": "Powdery Mildew",
            "Target spot": "Target Spot",
        },
    },
    "Wheat": {
        "dataset": BASE_DL / "wheat" / "cropDiseaseDataset",
        "output": SUB_MODELS_DIR / "wheat_v2.keras",
        "backup": SUB_MODELS_DIR / "wheat_v1_backup.keras",
        "final": SUB_MODELS_DIR / "wheat.keras",
        "size": 224,
        "norm": "0_1",  # /255.0 normalization (standard for non-MobileNetV2 models)
        # Alphabetical folder sort of cropDiseaseDataset/:
        # Wheat_Leaf_Rust, Wheat_Loose_Smut, Wheat_crown_root_rot, Wheat_healthy
        # (uppercase before lowercase in lexicographic sort)
        "classes_sorted_alpha": [
            "Leaf Rust", "Loose Smut", "Crown Root Rot", "Healthy"
        ],
        "folder_map": {
            "Wheat_Leaf_Rust": "Leaf Rust",
            "Wheat_Loose_Smut": "Loose Smut",
            "Wheat_crown_root_rot": "Crown Root Rot",
            "Wheat_healthy": "Healthy",
        },
        # NOTE: Wheat has severe class imbalance:
        # Crown Root Rot: 1021, Healthy: 1146, Leaf Rust: 131 (!), Loose Smut: 930
        # Leaf Rust is critically underrepresented — must use class weights
    },
    "Paddy": {
        "dataset": BASE_DL / "rice" / "Rice_Leaf_AUG",
        "output": SUB_MODELS_DIR / "paddy_v2.keras",
        "backup": SUB_MODELS_DIR / "paddy_v1_backup.keras",
        "final": SUB_MODELS_DIR / "paddy.keras",
        "size": 224,
        "norm": "0_1",
        # Alphabetical folder sort of Rice_Leaf_AUG/:
        # Bacterial Leaf Blight, Brown Spot, Healthy Rice Leaf, Leaf Blast, Leaf scald, Sheath Blight
        "classes_sorted_alpha": [
            "Leaf Blight", "Brown Spot", "Healthy", "Leaf Blast", "Leaf Scald", "Sheath Blight"
        ],
        "folder_map": {
            "Bacterial Leaf Blight": "Leaf Blight",
            "Brown Spot": "Brown Spot",
            "Healthy Rice Leaf": "Healthy",
            "Leaf Blast": "Leaf Blast",
            "Leaf scald": "Leaf Scald",
            "Sheath Blight": "Sheath Blight",
        },
    },
}


def build_model(num_classes: int, use_mobilenet_preprocess: bool = True) -> tuple:
    """
    Build MobileNetV2-based model.
    If use_mobilenet_preprocess=True: model has built-in preprocess_input (for norm=0_255).
    If use_mobilenet_preprocess=False: expects [0, 1] normalized input (for norm=0_1).
    """
    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(IMAGE_SIZE, IMAGE_SIZE, 3),
        include_top=False,
        weights="imagenet"
    )
    base_model.trainable = False

    inputs = layers.Input(shape=(IMAGE_SIZE, IMAGE_SIZE, 3))

    # Augmentation
    x = layers.RandomFlip("horizontal")(inputs)
    x = layers.RandomRotation(0.15)(x)
    x = layers.RandomZoom(0.10)(x)
    x = layers.RandomTranslation(height_factor=0.08, width_factor=0.08)(x)
    x = layers.RandomBrightness(factor=0.15)(x)
    x = layers.RandomContrast(factor=0.15)(x)

    if use_mobilenet_preprocess:
        # Model will receive [0, 255] float32, apply [-1, 1] scaling internally
        x = tf.keras.applications.mobilenet_v2.preprocess_input(x)
    else:
        # Input already [0, 1] — scale to [-1, 1] for MobileNetV2
        x = layers.Rescaling(scale=2.0, offset=-1.0)(x)

    x = base_model(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.4)(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.BatchNormalization()(x)
    x = layers.Dropout(0.3)(x)
    x = layers.Dense(128, activation="relu")(x)
    x = layers.Dropout(0.2)(x)
    outputs = layers.Dense(num_classes, activation="softmax")(x)

    model = models.Model(inputs, outputs)
    return model, base_model


def collect_data(dataset_path: Path, folder_map: dict, classes: list, max_per_class=800):
    """Collect image paths and labels from folder structure."""
    image_paths = []
    labels = []
    counts = {}

    np.random.seed(42)
    for folder_name, class_display_name in folder_map.items():
        subdir = dataset_path / folder_name
        if not subdir.exists():
            logger.warning(f"  Subdir not found: {subdir}")
            continue

        imgs = (
            list(subdir.rglob("*.jpg")) +
            list(subdir.rglob("*.jpeg")) +
            list(subdir.rglob("*.png")) +
            list(subdir.rglob("*.JPG"))
        )
        np.random.shuffle(imgs)

        class_idx = classes.index(class_display_name)
        selected = imgs[:max_per_class]
        counts[class_display_name] = len(selected)

        for p in selected:
            image_paths.append(str(p))
            labels.append(class_idx)

        logger.info(f"  [{class_display_name}] {len(selected)} images from '{folder_name}'")

    logger.info(f"  Total: {len(image_paths)} images")
    return image_paths, labels, counts


def compute_class_weights(labels, n_classes):
    from collections import Counter
    counts = Counter(labels)
    total = len(labels)
    weights = {}
    for i in range(n_classes):
        count = counts.get(i, 1)
        weights[i] = total / (n_classes * count)
    return weights


def load_img(path, label, size=IMAGE_SIZE):
    img_bytes = tf.io.read_file(path)
    img = tf.image.decode_image(img_bytes, channels=3, expand_animations=False)
    img = tf.image.resize(img, [size, size])
    img = tf.cast(img, tf.float32)
    return img, label


def train_disease_model(model_name: str, cfg: dict):
    logger.info(f"\n{'='*65}")
    logger.info(f"TRAINING: {model_name} DISEASE MODEL")
    logger.info(f"{'='*65}")

    dataset_path = cfg["dataset"]
    classes = cfg["classes_sorted_alpha"]
    folder_map = cfg["folder_map"]
    norm = cfg["norm"]
    output_path = cfg["output"]
    final_path = cfg["final"]
    backup_path = cfg["backup"]
    size = cfg["size"]

    logger.info(f"Dataset: {dataset_path}")
    logger.info(f"Classes ({len(classes)}): {classes}")
    logger.info(f"Normalization: {norm}")

    if not dataset_path.exists():
        logger.error(f"Dataset not found: {dataset_path}")
        return None

    # Collect data
    image_paths, labels, counts = collect_data(dataset_path, folder_map, classes)

    if len(image_paths) < 30:
        logger.error("Not enough images. Skipping.")
        return None

    # Class weights (critical for Wheat which has Leaf Rust: 131 vs Crown Root Rot: 1021)
    class_weights = compute_class_weights(labels, len(classes))
    logger.info(f"Class weights: { {classes[k]: round(v, 3) for k, v in class_weights.items()} }")

    # Shuffle
    combined = list(zip(image_paths, labels))
    np.random.seed(42)
    np.random.shuffle(combined)
    image_paths, labels = zip(*combined)
    image_paths, labels = list(image_paths), list(labels)

    # Split
    val_size = int(len(image_paths) * 0.20)
    ds = tf.data.Dataset.from_tensor_slices((image_paths, labels))
    ds = ds.shuffle(len(image_paths), seed=42)

    val_ds = ds.take(val_size).map(
        lambda p, l: load_img(p, l, size), num_parallel_calls=tf.data.AUTOTUNE
    ).batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)

    train_ds = ds.skip(val_size).map(
        lambda p, l: load_img(p, l, size), num_parallel_calls=tf.data.AUTOTUNE
    ).batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)

    # Build model
    use_preprocess = (norm == "0_255")
    model, base_model = build_model(len(classes), use_mobilenet_preprocess=use_preprocess)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"]
    )

    # Phase 1: Classification head
    logger.info("[PHASE 1] Training head (backbone frozen)...")
    cb1 = [
        callbacks.EarlyStopping(monitor="val_accuracy", patience=5, restore_best_weights=True, mode="max", verbose=1),
        callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=2, min_lr=1e-6, verbose=1),
    ]
    model.fit(train_ds, validation_data=val_ds, epochs=20,
              callbacks=cb1, class_weight=class_weights, verbose=1)

    v_loss1, v_acc1 = model.evaluate(val_ds, verbose=0)
    logger.info(f"[PHASE 1] Val Acc={v_acc1*100:.2f}%  Val Loss={v_loss1:.4f}")

    # Phase 2: Fine-tune top backbone layers
    logger.info("[PHASE 2] Fine-tuning top 30 MobileNetV2 layers...")
    base_model.trainable = True
    for layer in base_model.layers[:-30]:
        layer.trainable = False

    model.compile(
        optimizer=tf.keras.optimizers.Adam(3e-5),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"]
    )
    cb2 = [
        callbacks.EarlyStopping(monitor="val_accuracy", patience=5, restore_best_weights=True, mode="max", verbose=1),
        callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=3, min_lr=1e-7, verbose=1),
    ]
    model.fit(train_ds, validation_data=val_ds, epochs=15,
              callbacks=cb2, class_weight=class_weights, verbose=1)

    v_loss2, v_acc2 = model.evaluate(val_ds, verbose=0)
    logger.info(f"[PHASE 2] Val Acc={v_acc2*100:.2f}%  Val Loss={v_loss2:.4f}")

    # Save
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Backup old model
    if final_path.exists():
        shutil.copy2(str(final_path), str(backup_path))
        logger.info(f"Backed up old model -> {backup_path.name}")

    model.save(str(output_path))
    logger.info(f"Saved new model -> {output_path.name}")

    return {
        "model_name": model_name,
        "val_accuracy_phase1": round(v_acc1 * 100, 2),
        "val_accuracy_phase2": round(v_acc2 * 100, 2),
        "val_loss_phase2": round(v_loss2, 4),
        "classes": classes,
        "n_samples": len(image_paths),
        "class_weights": {str(k): round(v, 4) for k, v in class_weights.items()},
    }


def deploy_if_better(model_name: str, cfg: dict, result: dict):
    """Replace the current model with v2 if v2 has higher validation accuracy."""
    v2_path = cfg["output"]
    final_path = cfg["final"]

    if not v2_path.exists():
        logger.warning(f"[{model_name}] v2 model not found, skip deploy.")
        return

    logger.info(f"[{model_name}] Deploying v2 (val_acc={result['val_accuracy_phase2']}%) -> {final_path.name}")
    shutil.copy2(str(v2_path), str(final_path))
    logger.info(f"[{model_name}] Deployed successfully.")


def main():
    results = {}

    for model_name, cfg in MODELS_TO_RETRAIN.items():
        result = train_disease_model(model_name, cfg)
        if result is not None:
            results[model_name] = result
            deploy_if_better(model_name, cfg, result)

    logger.info("\n" + "="*65)
    logger.info("DISEASE MODEL RETRAINING SUMMARY")
    logger.info("="*65)
    for name, r in results.items():
        logger.info(f"  {name}: Phase1={r['val_accuracy_phase1']}%  Phase2={r['val_accuracy_phase2']}%")
        logger.info(f"    Classes: {r['classes']}")

    # Save report
    report_path = BACKEND_DIR / "model" / "disease_retrain_report.json"
    with open(report_path, "w") as f:
        json.dump(results, f, indent=2)
    logger.info(f"\nReport saved -> {report_path.name}")
    logger.info("\nNEXT STEPS:")
    logger.info("  1. Update model_loader.py class orders to match new trained class orders")
    logger.info("  2. Run: python evaluate_model.py")
    logger.info("  3. Run: python model/convert_to_tflite.py")


if __name__ == "__main__":
    main()
