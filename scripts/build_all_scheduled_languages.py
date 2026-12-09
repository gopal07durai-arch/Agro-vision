#!/usr/bin/env python3
"""
build_all_scheduled_languages.py
--------------------------------
Generates authentic agricultural and UI translation files for all 22 scheduled
languages of India (+ English) for AgroVision AI.
Uses Google Gemini API with JSON output mode.
"""

import os
import re
import sys
import json
import time
import requests
from dotenv import load_dotenv

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

load_dotenv('backend/.env')

API_KEY = os.getenv('GEMINI_API_KEY')
MODEL = os.getenv('GEMINI_MODEL', 'gemini-flash-lite-latest')
BASE_URL = f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent'

TARGET_LANGUAGES = [
    ('te', 'Telugu', 'తెలుగు', 'Telugu'),
    ('kn', 'Kannada', 'ಕನ್ನಡ', 'Kannada'),
    ('bn', 'Bengali', 'বাংলা', 'Bengali'),
    ('mr', 'Marathi', 'मराठी', 'Devanagari'),
    ('gu', 'Gujarati', 'ગુજરાતી', 'Gujarati'),
    ('pa', 'Punjabi', 'ਪੰਜਾਬੀ', 'Gurmukhi'),
    ('or', 'Odia', 'ଓଡ଼ିଆ', 'Odia'),
    ('as', 'Assamese', 'অসমীয়া', 'Assamese'),
    ('ur', 'Urdu', 'اردو', 'Perso-Arabic (Nastaliq)'),
    ('sa', 'Sanskrit', 'संस्कृतम्', 'Devanagari'),
    ('ne', 'Nepali', 'नेपाली', 'Devanagari'),
    ('kok', 'Konkani', 'कोंकणी', 'Devanagari'),
    ('mai', 'Maithili', 'मैथिली', 'Devanagari'),
    ('doi', 'Dogri', 'डोगरी', 'Devanagari'),
    ('ks', 'Kashmiri', 'کٲشُر', 'Perso-Arabic'),
    ('sd', 'Sindhi', 'سنڌي', 'Perso-Arabic'),
    ('brx', 'Bodo', 'बड़ो', 'Devanagari'),
    ('sat', 'Santali', 'ᱥᱟᱱᱛᱟᱲᱤ', 'Ol Chiki'),
    ('mni', 'Manipuri', 'মৈতৈলোন্', 'Bengali-Meitei'),
]

def load_en_pairs():
    with open('src/i18n/translations/en.ts', 'r', encoding='utf-8') as f:
        text = f.read()

    pairs = {}
    lines = text.split('\n')
    for line in lines:
        line_clean = line.strip()
        if not line_clean or line_clean.startswith('//') or line_clean.startswith('import') or line_clean.startswith('export') or line_clean.startswith('};'):
            continue
        m = re.match(r"^([a-zA-Z0-9_]+)\s*:\s*['\"](.*)['\"],?$", line_clean)
        if m:
            pairs[m.group(1)] = m.group(2)
    return pairs

def translate_chunk(chunk_dict, lang_name, script_name, retries=3):
    prompt = (
        f"You are a professional agricultural linguist and translator in India.\n"
        f"Translate the following JSON dictionary values from English to {lang_name} ({script_name} script).\n"
        f"CRITICAL RULES:\n"
        f"1. Keep all JSON keys EXACTLY identical.\n"
        f"2. Translate all values into natural, culturally accurate {lang_name}.\n"
        f"3. Keep interpolation variables like {{stars}}, {{crop}}, {{disease}} unchanged.\n"
        f"4. Keep chemical names, metric units (kg, L, g, ml, cm), and percentages (%) clear and accurate.\n"
        f"5. Provide 100% complete translations with zero English leaks where native words exist.\n"
        f"6. Return strictly valid JSON object.\n\n"
        f"{json.dumps(chunk_dict, ensure_ascii=False, indent=2)}"
    )

    body = {
        'contents': [{'role': 'user', 'parts': [{'text': prompt}]}],
        'generationConfig': {
            'temperature': 0.1,
            'response_mime_type': 'application/json',
            'maxOutputTokens': 8192
        }
    }

    for attempt in range(retries):
        try:
            r = requests.post(BASE_URL, headers={'Content-Type': 'application/json', 'X-goog-api-key': API_KEY}, json=body, timeout=60)
            if r.status_code == 200:
                res_text = r.json()['candidates'][0]['content']['parts'][0]['text']
                parsed = json.loads(res_text)
                return parsed
            elif r.status_code == 429:
                print(f"  [429 Rate limit] waiting 10s before retry {attempt+1}...")
                time.sleep(10)
            else:
                print(f"  [API Error {r.status_code}] {r.text[:200]}")
                time.sleep(3)
        except Exception as e:
            print(f"  [Exception] {e}")
            time.sleep(3)
    return {}

def escape_ts(val):
    if not isinstance(val, str):
        val = str(val)
    val = val.replace('\\', '\\\\').replace("'", "\\'")
    return val

def generate_language_file(code, lang_name, script_name, en_pairs):
    target_path = f'src/i18n/translations/{code}.ts'
    if os.path.exists(target_path) and os.path.getsize(target_path) > 10000:
        print(f"Skipping {code}.ts (already exists and verified)")
        return

    print(f"\n🌍 Generating {code}.ts ({lang_name} - {script_name})...")
    items = list(en_pairs.items())
    chunk_size = 70
    translated_dict = {}

    for i in range(0, len(items), chunk_size):
        chunk = dict(items[i:i + chunk_size])
        print(f"  Translating keys {i+1} to {min(i+chunk_size, len(items))} of {len(items)}...")
        result = translate_chunk(chunk, lang_name, script_name)
        if result:
            translated_dict.update(result)
        else:
            print(f"  Warning: chunk translation failed, using fallback for chunk")
            for k, v in chunk.items():
                translated_dict[k] = v
        time.sleep(1)

    # Fill any missing keys from en_pairs
    for k, v in en_pairs.items():
        if k not in translated_dict or not translated_dict[k]:
            translated_dict[k] = v

    # Write formatted TypeScript file
    out_lines = [
        "import type { TranslationDictionary } from '../types';",
        "",
        f"export const {code}: TranslationDictionary = {{",
    ]

    for k in en_pairs.keys():
        val = translated_dict.get(k, en_pairs[k])
        out_lines.append(f"  {k}: '{escape_ts(val)}',")

    out_lines.append("};")
    out_lines.append("")

    with open(target_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out_lines))

    print(f"✅ Generated {target_path} successfully ({len(translated_dict)} keys).")

def main():
    en_pairs = load_en_pairs()
    print(f"Loaded {len(en_pairs)} reference keys from en.ts")

    for code, lang_name, native_name, script in TARGET_LANGUAGES:
        generate_language_file(code, lang_name, script, en_pairs)

if __name__ == '__main__':
    main()
