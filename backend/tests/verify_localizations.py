"""
verify_localizations.py
-----------------------
Automated test script to verify 100% localization parity across
the 4 supported languages: English (en), Tamil (ta), Hindi (hi), Malayalam (ml).
"""

import os
import re
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TRANSLATIONS_DIR = os.path.join(BASE_DIR, "src", "i18n", "translations")
TYPES_FILE = os.path.join(BASE_DIR, "src", "i18n", "types.ts")

def extract_keys_from_ts(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Extract keys inside export const en: TranslationDictionary = { ... }
    # or inside export interface TranslationDictionary { ... }
    keys = set()
    for line in content.split("\n"):
        line = line.strip()
        # Match "key_name: 'value'," or "key_name: string;"
        m = re.match(r"^([a-zA-Z0-9_]+)\s*[:]\s*", line)
        if m:
            key = m.group(1)
            if key not in ("export", "interface", "type", "const", "return"):
                keys.add(key)
    return keys

def main():
    print("=" * 60)
    print("AGROVISION AI — LOCALIZATION & KEY PARITY VERIFICATION")
    print("=" * 60)

    # 1. Check types.ts
    types_keys = extract_keys_from_ts(TYPES_FILE)
    print(f"Total keys declared in types.ts: {len(types_keys)}")

    languages = ["en", "ta", "hi", "ml"]
    lang_keys = {}

    all_matched = True
    for lang in languages:
        path = os.path.join(TRANSLATIONS_DIR, f"{lang}.ts")
        if not os.path.exists(path):
            print(f"[FAIL] Missing translation file: {path}")
            all_matched = False
            continue
        keys = extract_keys_from_ts(path)
        lang_keys[lang] = keys
        print(f"Loaded {lang}.ts: {len(keys)} keys")

    en_keys = lang_keys.get("en", set())

    # Check parity with types.ts
    missing_in_types = en_keys - types_keys
    if missing_in_types:
        print(f"[WARN] Keys in en.ts but not in types.ts: {missing_in_types}")
        all_matched = False

    for lang in ["ta", "hi", "ml"]:
        keys = lang_keys.get(lang, set())
        missing = en_keys - keys
        extra = keys - en_keys
        if missing:
            print(f"[FAIL] {lang}.ts is MISSING {len(missing)} keys: {sorted(list(missing))[:10]}")
            all_matched = False
        if extra:
            print(f"[WARN] {lang}.ts has EXTRA {len(extra)} keys: {sorted(list(extra))[:10]}")
            all_matched = False
        if not missing and not extra:
            print(f"[PASS] {lang}.ts has 100% key parity with en.ts ({len(keys)} keys)")

    # Check Telugu (te.ts) parity as one of the 22 scheduled Indian languages
    te_path = os.path.join(TRANSLATIONS_DIR, "te.ts")
    if os.path.exists(te_path):
        te_keys = extract_keys_from_ts(te_path)
        missing_te = en_keys - te_keys
        if not missing_te:
            print(f"[PASS] te.ts (Telugu) verified with 100% key parity ({len(te_keys)} keys).")
        else:
            print(f"[WARN] te.ts missing {len(missing_te)} keys.")


    if all_matched:
        print("\n>>> ALL LOCALIZATION PARITY CHECKS PASSED PERFECTLY! <<<")
        return 0
    else:
        print("\n>>> LOCALIZATION CHECKS FAILED! <<<")
        return 1

if __name__ == "__main__":
    sys.exit(main())
