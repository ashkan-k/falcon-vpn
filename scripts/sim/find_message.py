"""خواندن متن پیام‌های شبیه‌ساز و جست‌وجوی یک عبارت."""
import json
import sys
import urllib.request

needle = sys.argv[1] if len(sys.argv) > 1 else "فاکتور"
with urllib.request.urlopen("http://127.0.0.1:8765/api/state", timeout=15) as r:
    data = json.load(r)

for msg in data.get("messages", []):
    text = msg.get("text") or ""
    if needle in text:
        print("=" * 60)
        print(text)
