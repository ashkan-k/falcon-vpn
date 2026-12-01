"""برش و بزرگ‌نمایی یک ناحیه از فریم برای بررسی ارقام."""
import sys
from pathlib import Path

from PIL import Image

src = Path(sys.argv[1])
x0, y0, x1, y1 = (int(v) for v in sys.argv[2:6])
scale = int(sys.argv[6]) if len(sys.argv) > 6 else 3
img = Image.open(src).crop((x0, y0, x1, y1))
img = img.resize((img.width * scale, img.height * scale), Image.LANCZOS)
out = src.with_name(src.stem + "-crop.png")
img.save(out)
print(out)
