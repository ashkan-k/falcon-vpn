import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import imageio_ffmpeg

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
path = Path("docs/videos/task-06-guide-page.webm")
r = subprocess.run([ffmpeg, "-i", str(path), "-f", "null", "-"], capture_output=True, text=True,
                   encoding="utf-8", errors="ignore")
print("rc", r.returncode, "errlen", len(r.stderr))
lines = [ln for ln in r.stderr.splitlines() if "time=" in ln]
print("time lines", len(lines))
for ln in lines[-3:]:
    print(repr(ln[-120:]))
