"""بررسی لینک‌های نسبی مارک‌داون‌های docs/falcon."""
import re
from pathlib import Path

root = Path("docs/falcon")
pattern = re.compile(r"\]\((<)?([^)<>\s]+)(>)?\)")
bad = 0
for md in sorted(root.glob("*.md")):
    text = md.read_text(encoding="utf-8")
    for m in pattern.finditer(text):
        target = m.group(2)
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        resolved = (md.parent / target).resolve()
        if not resolved.exists():
            bad += 1
            print(f"MISSING {md.name}: {target}")
print("broken:", bad)

for video in sorted(Path("docs/videos").glob("task-0*.webm")):
    print(f"{video.name:<32} {video.stat().st_size/1024/1024:.2f} MB  {video.stat().st_mtime}")
