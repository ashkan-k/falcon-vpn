"""استخراج فریم از ویدیو با ffmpeg همراه imageio-ffmpeg.

usage: python scripts/sim/grab_frames.py task-02-dashboard.webm 0.35 0.7
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[2]
VIDEOS = ROOT / "docs" / "videos"
OUT = ROOT / "scripts" / "sim" / "frames"

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()


def duration(path: Path) -> float:
    out = subprocess.run(
        [ffmpeg, "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="ignore"
    ).stderr
    for line in out.splitlines():
        if "Duration:" in line:
            stamp = line.split("Duration:")[1].split(",")[0].strip()
            try:
                h, m, s = stamp.split(":")
                return int(h) * 3600 + int(m) * 60 + float(s)
            except ValueError:
                break
    # وبم‌های MediaRecorder معمولاً Duration ندارند؛ با دیکد کامل محاسبه می‌کنیم
    out = subprocess.run(
        [ffmpeg, "-i", str(path), "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    ).stderr
    last = 0.0
    for line in out.splitlines():
        if "time=" in line:
            stamp = line.split("time=")[1].split(" ")[0].strip()
            try:
                h, m, s = stamp.split(":")
                last = int(h) * 3600 + int(m) * 60 + float(s)
            except ValueError:
                continue
    if os.environ.get("GRAB_DEBUG"):
        print("[probe]", ffmpeg, len(out), out.splitlines()[-1][:120] if out.splitlines() else "")
    return last


def grab(name: str, ratios: list[float]) -> None:
    path = VIDEOS / name
    total = duration(path)
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"{name}: {total:.1f}s")
    for ratio in ratios:
        t = total * ratio
        target = OUT / f"{path.stem}-{int(ratio * 100):03d}.png"
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-ss",
                f"{t:.2f}",
                "-i",
                str(path),
                "-frames:v",
                "1",
                "-q:v",
                "2",
                str(target),
            ],
            capture_output=True,
        )
        print("  ", target.name, target.stat().st_size if target.exists() else "FAILED")


if __name__ == "__main__":
    grab(sys.argv[1], [float(x) for x in sys.argv[2:]] or [0.5])
