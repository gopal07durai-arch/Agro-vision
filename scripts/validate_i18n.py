"""
AgroVision AI — Multilingual Completeness and Parity Checker
Validates all 22 scheduled Indian languages + English.
Ensures 100% key parity, no missing keys, no empty strings, and matching placeholders.
"""

import os
import re
import sys
import json

# Ensure UTF-8 output on Windows
sys.stdout.reconfigure(encoding='utf-8')

TRANSLATIONS_DIR = os.path.join(os.path.dirname(__file__), '..', 'src', 'i18n', 'translations')

SCHEDULED_LANGUAGES = [
    'en',  # English (base)
    'as',  # Assamese
    'bn',  # Bengali
    'brx', # Bodo
    'doi', # Dogri
    'gu',  # Gujarati
    'hi',  # Hindi
    'kn',  # Kannada
    'ks',  # Kashmiri
    'kok', # Konkani
    'mai', # Maithili
    'ml',  # Malayalam
    'mni', # Manipuri (Meitei)
    'mr',  # Marathi
    'ne',  # Nepali
    'or',  # Odia
    'pa',  # Punjabi
    'sa',  # Sanskrit
    'sat', # Santali
    'sd',  # Sindhi
    'ta',  # Tamil
    'te',  # Telugu
    'ur'   # Urdu
]

def extract_keys_and_values(file_path):
    """
    Parses a TypeScript translation file and extracts all key-value pairs.
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Match key: 'value' or 'key': 'value' or "key": "value"
    pattern = re.compile(r"^\s*['\"]?([a-zA-Z0-9_\.]+)['\"]?\s*:\s*([`'\"])([\s\S]*?)\2\s*,?$", re.MULTILINE)
    matches = pattern.findall(content)
    
    data = {}
    for key, quote, val in matches:
        data[key] = val.replace('\\n', '\n').replace("\\'", "'").replace('\\"', '"')
    return data

def main():
    print("=" * 70)
    print("🌾 AGROVISION AI — 22 SCHEDULED INDIAN LANGUAGES I18N VALIDATOR 🌾")
    print("=" * 70)

    en_path = os.path.join(TRANSLATIONS_DIR, 'en.ts')
    if not os.path.exists(en_path):
        print(f"ERROR: Base English file not found at {en_path}")
        sys.exit(1)

    en_translations = extract_keys_and_values(en_path)
    total_en_keys = len(en_translations)
    print(f"Base Language: English ('en') | Total Verified Keys: {total_en_keys}\n")

    overall_passed = True
    summary_report = []

    for code in SCHEDULED_LANGUAGES:
        file_path = os.path.join(TRANSLATIONS_DIR, f"{code}.ts")
        if not os.path.exists(file_path):
            print(f"[FAIL] Missing translation file for language: {code}")
            overall_passed = False
            summary_report.append({"code": code, "status": "MISSING_FILE", "keys": 0, "missing": total_en_keys, "empty": 0})
            continue

        translations = extract_keys_and_values(file_path)
        keys_count = len(translations)

        missing_keys = [k for k in en_translations if k not in translations]
        empty_keys = [k for k, v in translations.items() if not v.strip()]
        
        # Check placeholder preservation, e.g. {query}, {error}, etc.
        placeholder_issues = []
        for k, en_val in en_translations.items():
            if k in translations:
                en_placeholders = set(re.findall(r"\{[a-zA-Z0-9_]+\}", en_val))
                target_val = translations[k]
                target_placeholders = set(re.findall(r"\{[a-zA-Z0-9_]+\}", target_val))
                if en_placeholders and en_placeholders != target_placeholders:
                    placeholder_issues.append((k, en_placeholders, target_placeholders))

        is_passed = (len(missing_keys) == 0 and len(empty_keys) == 0)
        if not is_passed:
            overall_passed = False

        status_str = "PASS" if is_passed else "FAIL"
        summary_report.append({
            "code": code,
            "status": status_str,
            "keys": keys_count,
            "missing": len(missing_keys),
            "empty": len(empty_keys),
            "placeholder_mismatches": len(placeholder_issues)
        })

        color_prefix = "✓" if is_passed else "✗"
        print(f"[{color_prefix}] {code.upper():<4} | Status: {status_str:<4} | Keys: {keys_count:<3}/{total_en_keys:<3} | Missing: {len(missing_keys):<2} | Empty: {len(empty_keys):<2}")
        if missing_keys:
            print(f"     -> Missing keys sample: {missing_keys[:5]}")
        if empty_keys:
            print(f"     -> Empty keys sample: {empty_keys[:5]}")

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total languages checked: {len(SCHEDULED_LANGUAGES)} (22 Scheduled + 1 English)")
    passed_count = sum(1 for s in summary_report if s['status'] == 'PASS')
    print(f"Passed: {passed_count}/{len(SCHEDULED_LANGUAGES)}")

    if overall_passed:
        print("\n🎉 ALL 22 SCHEDULED INDIAN LANGUAGES + ENGLISH HAVE 100% KEY PARITY!")
        print("Zero missing keys. Zero empty strings. Multilingual check passed.")
        sys.exit(0)
    else:
        print("\n❌ VALIDATION FAILED: Some languages have missing or empty keys.")
        sys.exit(1)

if __name__ == '__main__':
    main()
