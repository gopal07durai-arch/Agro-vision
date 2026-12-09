import os
import re

src_dir = 'src'
jsx_text_pattern = re.compile(r'>\s*([A-Za-z][A-Za-z0-9\s,\.\?\!\'\-]{2,})\s*<')
placeholder_pattern = re.compile(r'placeholder=["\']([^"\']+)["\']')
title_pattern = re.compile(r'title=["\']([^"\']+)["\']')
aria_pattern = re.compile(r'aria-label=["\']([^"\']+)["\']')

found = []
for root, dirs, files in os.walk(src_dir):
    if 'translations' in root:
        continue
    for f in files:
        if f.endswith('.tsx') or f.endswith('.ts'):
            path = os.path.join(root, f)
            with open(path, 'r', encoding='utf-8') as fp:
                lines = fp.readlines()
            for line_no, line in enumerate(lines, 1):
                clean_line = line.strip()
                if clean_line.startswith('//') or clean_line.startswith('/*') or clean_line.startswith('*') or clean_line.startswith('import '):
                    continue
                for m in jsx_text_pattern.finditer(line):
                    txt = m.group(1).strip()
                    if not txt.startswith('{') and len(txt) > 2 and not txt.startswith('http'):
                        found.append((path, line_no, 'JSX Text', txt))
                for m in placeholder_pattern.finditer(line):
                    txt = m.group(1).strip()
                    if not txt.startswith('{') and len(txt) > 2:
                        found.append((path, line_no, 'placeholder', txt))
                for m in title_pattern.finditer(line):
                    txt = m.group(1).strip()
                    if not txt.startswith('{') and len(txt) > 2:
                        found.append((path, line_no, 'title', txt))
                for m in aria_pattern.finditer(line):
                    txt = m.group(1).strip()
                    if not txt.startswith('{') and len(txt) > 2:
                        found.append((path, line_no, 'aria-label', txt))

for p, l, t, s in found:
    print(f"{p}:{l} [{t}] {s}")
print(f"Total potential hardcoded strings found: {len(found)}")
