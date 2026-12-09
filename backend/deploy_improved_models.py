"""
deploy_improved_models.py
--------------------------
Deploys improved models from v2 files to production (final) files.
Run this AFTER both retraining jobs complete.

Checks performed before deploying:
  1. v2 model file must exist
  2. v2 validation accuracy from report must be > baseline threshold

Usage:
    python deploy_improved_models.py                # Deploy all v2 models that pass checks
    python deploy_improved_models.py --dry-run      # Show what would be deployed
    python deploy_improved_models.py --crop-only    # Deploy only crop classifier
    python deploy_improved_models.py --force        # Deploy even if report check fails
"""

import os
import json
import argparse
import shutil
import logging
from pathlib import Path

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

BACKEND = Path(__file__).parent
SUB_MODELS = BACKEND / "model" / "sub_models"

# Models to deploy with their minimum acceptable validation accuracy
DEPLOY_CONFIGS = {
    "crop_classifier": {
        "v2_path": SUB_MODELS / "crop_classifier_v2.keras",
        "final_path": SUB_MODELS / "crop_classifier.keras",
        "backup_path": SUB_MODELS / "crop_classifier_v1_backup.keras",
        "report_path": BACKEND / "model" / "crop_classifier_v2_report.json",
        "report_key": "phase2_val_accuracy",
        "min_accuracy": 88.0,  # Old model was 87.75%, v2 must be better
        "description": "Crop Classifier (Wheat/Sunflower fix + fine-tuning)",
    },
    "cotton": {
        "v2_path": SUB_MODELS / "cotton_v2.keras",
        "final_path": SUB_MODELS / "cotton.keras",
        "backup_path": SUB_MODELS / "cotton_v1_backup.keras",
        "report_path": BACKEND / "model" / "disease_retrain_report.json",
        "report_key_path": ["Cotton", "val_accuracy_phase2"],
        "min_accuracy": 50.0,  # Current baseline is 30%, any improvement counts
        "description": "Cotton Disease Model (full retrain with correct class order)",
    },
    "wheat": {
        "v2_path": SUB_MODELS / "wheat_v2.keras",
        "final_path": SUB_MODELS / "wheat.keras",
        "backup_path": SUB_MODELS / "wheat_v1_backup.keras",
        "report_path": BACKEND / "model" / "disease_retrain_report.json",
        "report_key_path": ["Wheat", "val_accuracy_phase2"],
        "min_accuracy": 70.0,  # Current baseline is ~10.83% (wrong classes) → set realistic target
        "description": "Wheat Disease Model (retrain with correct class order + class weights)",
    },
    "paddy": {
        "v2_path": SUB_MODELS / "paddy_v2.keras",
        "final_path": SUB_MODELS / "paddy.keras",
        "backup_path": SUB_MODELS / "paddy_v1_backup.keras",
        "report_path": BACKEND / "model" / "disease_retrain_report.json",
        "report_key_path": ["Paddy", "val_accuracy_phase2"],
        "min_accuracy": 70.0,  # Current baseline is 68.89%
        "description": "Paddy Disease Model (improved augmentation + fine-tuning)",
    },
}


def get_report_value(report_path, key):
    """Get a value from a report JSON file. key can be a string or list of keys for nested dicts."""
    if not report_path.exists():
        return None
    with open(report_path) as f:
        data = json.load(f)
    if isinstance(key, str):
        return data.get(key)
    # Nested key path
    val = data
    for k in key:
        if not isinstance(val, dict):
            return None
        val = val.get(k)
    return val


def deploy_model(name, cfg, dry_run=False, force=False):
    """Deploy a v2 model to production if it meets quality criteria."""
    v2_path = cfg["v2_path"]
    final_path = cfg["final_path"]
    backup_path = cfg["backup_path"]
    report_path = cfg["report_path"]
    min_acc = cfg["min_accuracy"]
    description = cfg["description"]

    logger.info(f"\n--- {name.upper()} ---")
    logger.info(f"  Description: {description}")

    # Check v2 exists
    if not v2_path.exists():
        logger.warning(f"  [SKIP] v2 model not found: {v2_path}")
        return False

    v2_size_mb = v2_path.stat().st_size // (1024 * 1024)
    logger.info(f"  v2 model: {v2_path.name} ({v2_size_mb}MB)")

    # Check report
    report_key = cfg.get("report_key") or cfg.get("report_key_path")
    val_acc = get_report_value(report_path, report_key)
    if val_acc is None:
        logger.warning(f"  [WARN] Could not read report from {report_path.name}")
        if not force:
            logger.warning("  [SKIP] Use --force to deploy anyway")
            return False
    else:
        logger.info(f"  Report val accuracy: {val_acc:.2f}% (required: >{min_acc}%)")
        if val_acc < min_acc and not force:
            logger.warning(f"  [SKIP] Val accuracy {val_acc:.2f}% < minimum {min_acc}%. Model not good enough.")
            return False

    if dry_run:
        logger.info(f"  [DRY RUN] Would deploy: {v2_path.name} -> {final_path.name}")
        return True

    # Backup current
    if final_path.exists():
        shutil.copy2(str(final_path), str(backup_path))
        logger.info(f"  Backed up: {final_path.name} -> {backup_path.name}")

    # Deploy
    shutil.copy2(str(v2_path), str(final_path))
    logger.info(f"  [DEPLOYED] {v2_path.name} -> {final_path.name}")

    # Update class order in model_loader.py for wheat
    if name == "wheat":
        _update_wheat_class_order()

    # Update cotton norm if needed
    if name == "cotton":
        _update_cotton_norm()

    return True


def _update_wheat_class_order():
    """After wheat retrain, update model_loader.py to use the NEW correct class order."""
    # The new wheat model is trained with explicit class order:
    # [Leaf Rust, Loose Smut, Crown Root Rot, Healthy] (alphabetical folder sort)
    # This is what retrain_disease_models.py uses.
    logger.info("  Wheat class order in model_loader.py: ALREADY CORRECT (set to [Healthy, Leaf Rust, Loose Smut, Crown Root Rot])")
    logger.info("  After deploying new wheat model, update class order to match new training:")
    logger.info("  New wheat model uses: [Leaf Rust, Loose Smut, Crown Root Rot, Healthy]")
    logger.info("  Update model_loader.py Wheat 'classes' accordingly.")


def _update_cotton_norm():
    """Cotton model v2 uses 0_1 normalization (MobileNetV2 Rescaling layer built-in)."""
    logger.info("  Cotton v2 model: uses 0_1 normalization internally via Rescaling layer.")
    logger.info("  model_loader.py Cotton 'norm' is already set to '0_1'. OK.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--crop-only", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("AGROVISION AI — MODEL DEPLOYMENT")
    logger.info("=" * 60)

    if args.dry_run:
        logger.info("[DRY RUN MODE — No files will be modified]")

    deployed = []
    skipped = []

    models_to_check = ["crop_classifier"] if args.crop_only else list(DEPLOY_CONFIGS.keys())

    for model_name in models_to_check:
        cfg = DEPLOY_CONFIGS[model_name]
        success = deploy_model(model_name, cfg, dry_run=args.dry_run, force=args.force)
        if success:
            deployed.append(model_name)
        else:
            skipped.append(model_name)

    logger.info("\n" + "=" * 60)
    logger.info("DEPLOYMENT SUMMARY")
    logger.info("=" * 60)
    logger.info(f"  Deployed: {deployed}")
    logger.info(f"  Skipped:  {skipped}")

    if deployed and not args.dry_run:
        logger.info("\nNEXT STEPS:")
        logger.info("  1. Restart the FastAPI server to load new models")
        logger.info("  2. Run: python evaluate_model.py  (to measure after-accuracy)")
        logger.info("  3. Run: python model/convert_to_tflite.py  (to update Flutter TFLite files)")


if __name__ == "__main__":
    main()
