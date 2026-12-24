"""Optional build-time artwork compiler. Requires CairoSVG and Pillow."""

from io import BytesIO
from pathlib import Path

import cairosvg
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "resources"
OUT.mkdir(exist_ok=True)
GLYPHS = {
    "folder": "M3 7Q3 5 5 5H10L13 8H19Q21 8 21 10V17Q21 19 19 19H5Q3 19 3 17Z M3 11H21",
    "pulse": "M2 12H7L10 4L14 20L17 12H22",
    "settings": "M3 7H6 M12 7H21 M3 17H12 M18 17H21 M12 7A3 3 0 1 1 6 7A3 3 0 1 1 12 7 M18 17A3 3 0 1 1 12 17A3 3 0 1 1 18 17",
    "info": "M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12 M12 11V16 M12 8V8.2",
    "power": "M12 3V11 M7 6A8 8 0 1 0 17 6",
    "tray": "M3 14V19H21V14 M7 10L12 15L17 10 M12 15V3",
    "plus": "M5 12H19 M12 5V19",
    "check": "M4 12L10 18L20 6",
}


def render(svg, width):
    png = cairosvg.svg2png(bytestring=svg, output_width=width * 3)
    with Image.open(BytesIO(png)) as image:
        return image.resize((width, image.height // 3), Image.Resampling.LANCZOS)


logo = (ROOT / "art/logo.svg").read_bytes()
render(logo, 256).save(OUT / "icon.ico", sizes=[(n, n) for n in (16, 20, 24, 32, 40, 48, 64, 128, 256)])
for scale in (1, 2):
    dest = OUT / f"{scale}x"
    dest.mkdir(exist_ok=True)
    render(logo, 36 * scale).save(dest / "logo.png")
    render((ROOT / "art/hero.svg").read_bytes(), 280 * scale).save(dest / "hero.png")
    for key, path in GLYPHS.items():
        for variant, color in (("light", "#b8cad5"), ("white", "#ffffff"), ("green", "#107c70")):
            if variant == "white" and key in ("tray", "power", "plus"):
                continue
            if variant == "light" and key not in ("folder", "pulse", "settings", "info", "power"):
                continue
            if variant == "green" and key not in ("tray", "settings", "plus"):
                continue
            svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
            <path d="{path}" fill="none" stroke="{color}" stroke-width="1.9"
                  stroke-linecap="round" stroke-linejoin="round"/></svg>"""
            render(svg.encode(), 20 * scale).save(dest / f"{key}-{variant}.png")
