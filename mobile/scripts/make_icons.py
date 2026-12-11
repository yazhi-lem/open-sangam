"""Regenerate the Android launcher icons and splash from the AVAI brand kit.

Run from mobile/:  python3 scripts/make_icons.py
Source: frontend/public/brand/avai/icon-maskable-512.png (Bronze mark on Ink).
The maskable icon keeps the mark inside its safe zone, so it is used whole as
the adaptive-icon foreground; the background colour is the same Ink.
"""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT.parent / "frontend/public/brand/avai/icon-maskable-512.png"
RES = ROOT / "android/app/src/main/res"
INK = (10, 10, 10, 255)

LAUNCHER = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
FOREGROUND = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}
SPLASH = {
    "drawable": (480, 320),
    "drawable-port-mdpi": (320, 480), "drawable-port-hdpi": (480, 800),
    "drawable-port-xhdpi": (720, 1280), "drawable-port-xxhdpi": (960, 1600),
    "drawable-port-xxxhdpi": (1280, 1920),
    "drawable-land-mdpi": (480, 320), "drawable-land-hdpi": (800, 480),
    "drawable-land-xhdpi": (1280, 720), "drawable-land-xxhdpi": (1600, 960),
    "drawable-land-xxxhdpi": (1920, 1280),
}


def main() -> None:
    src = Image.open(SRC).convert("RGBA")
    for dpi, size in LAUNCHER.items():
        icon = src.resize((size, size), Image.LANCZOS)
        icon.save(RES / f"mipmap-{dpi}/ic_launcher.png")
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
        round_icon = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        round_icon.paste(icon, (0, 0), mask)
        round_icon.save(RES / f"mipmap-{dpi}/ic_launcher_round.png")
    for dpi, size in FOREGROUND.items():
        src.resize((size, size), Image.LANCZOS).save(RES / f"mipmap-{dpi}/ic_launcher_foreground.png")
    for folder, (w, h) in SPLASH.items():
        splash = Image.new("RGBA", (w, h), INK)
        side = int(min(w, h) * 0.6)
        mark = src.resize((side, side), Image.LANCZOS)
        splash.paste(mark, ((w - side) // 2, (h - side) // 2))
        splash.convert("RGB").save(RES / f"{folder}/splash.png")


if __name__ == "__main__":
    main()
