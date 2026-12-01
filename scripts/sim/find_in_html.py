"""جست‌وجوی متنی در فایل‌های HTML (UTF-8) و چاپ شماره خط."""
import sys
from pathlib import Path

needle = sys.argv[1]
root = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(".")
for path in root.rglob("*.html"):
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        continue
    if needle in text:
        for i, line in enumerate(text.splitlines(), 1):
            if needle in line:
                print(f"{path}:{i}: {line.strip()[:160]}")
