"""Draws the PNG images the emails use (logo mark and icon tiles) into web/public/email/.

Email clients block SVG, so the brand images are PNGs served from the web app at /email/...
Run: python3 scripts/email/make_assets.py   (needs Pillow). The PNGs are committed.
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / "web" / "public" / "email"
BLACK, CREAM, LIME, ORANGE = "#141414", "#fdf9f0", "#c7ff69", "#ff6d38"
S = 8  # supersampling


def canvas(size: int) -> tuple[Image.Image, ImageDraw.ImageDraw, float]:
    img = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img), size * S / 40  # unit = 1/40 of the tile, like logo.tsx


def logo(size: int = 176) -> Image.Image:
    img, d, u = canvas(size)
    d.rounded_rectangle([0, 0, 40 * u, 40 * u], radius=11 * u, fill=CREAM)
    for x0, y0, x1 in ((10, 10, 30), (10, 17.5, 22), (10, 25, 30)):
        d.rounded_rectangle([x0 * u, y0 * u, x1 * u, (y0 + 5) * u], radius=2.5 * u, fill=BLACK)
    d.ellipse([(27.5 - 3.5) * u, (20 - 3.5) * u, (27.5 + 3.5) * u, (20 + 3.5) * u],
              fill=LIME, outline=BLACK, width=int(1.6 * u))
    return img.resize((size, size), Image.LANCZOS)


def tile(glyph, size: int = 112) -> Image.Image:
    img, d, u = canvas(size)
    d.rounded_rectangle([0, 0, 40 * u, 40 * u], radius=12 * u, fill=LIME)
    glyph(d, u)
    return img.resize((size, size), Image.LANCZOS)


def line(d, u, pts, w=2.6):
    d.line([(x * u, y * u) for x, y in pts], fill=BLACK, width=int(w * u), joint="curve")
    for x, y in (pts[0], pts[-1]):
        r = w / 2 * u
        d.ellipse([x * u - r, y * u - r, x * u + r, y * u + r], fill=BLACK)


def box(d, u, x0, y0, x1, y1, r=3, fill=None, w=2.6):
    d.rounded_rectangle([x0 * u, y0 * u, x1 * u, y1 * u], radius=r * u, fill=fill,
                        outline=BLACK, width=int(w * u))


def circle(d, u, cx, cy, r, fill=None, w=2.6):
    d.ellipse([(cx - r) * u, (cy - r) * u, (cx + r) * u, (cy + r) * u], fill=fill,
              outline=BLACK, width=int(w * u) if fill is None or fill != BLACK else 0)


def g_mail(d, u):
    box(d, u, 9, 12, 31, 28, 3)
    line(d, u, [(10, 14), (20, 22), (30, 14)])


def g_spark(d, u):
    d.polygon([(x * u, y * u) for x, y in
               [(20, 8), (23.5, 16.5), (32, 20), (23.5, 23.5), (20, 32), (16.5, 23.5), (8, 20), (16.5, 16.5)]],
              fill=BLACK)


def g_key(d, u):
    circle(d, u, 14, 20, 5)
    line(d, u, [(19, 20), (31, 20)])
    line(d, u, [(26, 20), (26, 25)])
    line(d, u, [(30, 20), (30, 24)])


def g_shield(d, u):
    d.polygon([(x * u, y * u) for x, y in [(20, 8), (30, 12), (30, 21), (20, 32), (10, 21), (10, 12)]],
              outline=BLACK, width=int(2.6 * u))
    line(d, u, [(15.5, 20), (19, 24), (25, 16)])


def g_lock(d, u):
    box(d, u, 11, 19, 29, 31, 3, fill=BLACK)
    d.arc([14 * u, 8 * u, 26 * u, 24 * u], 180, 360, fill=BLACK, width=int(2.6 * u))
    line(d, u, [(14, 16), (14, 19)])
    line(d, u, [(26, 16), (26, 19)])


def g_family(d, u):
    circle(d, u, 14, 14, 4, fill=BLACK)
    circle(d, u, 26, 17, 3.2, fill=BLACK)
    d.pieslice([8 * u, 21 * u, 20 * u, 37 * u], 180, 360, fill=BLACK)
    d.pieslice([21 * u, 23 * u, 31 * u, 37 * u], 180, 360, fill=BLACK)


def g_check(d, u):
    circle(d, u, 20, 20, 11)
    line(d, u, [(14.5, 20.5), (18.5, 24.5), (26, 16)], 3)


def g_ticket(d, u):
    box(d, u, 8, 13, 32, 27, 3)
    line(d, u, [(24, 14), (24, 26)], 2)
    circle(d, u, 15, 20, 2.2, fill=BLACK)


def g_receipt(d, u):
    box(d, u, 12, 8, 28, 32, 2)
    for y in (14, 19, 24):
        line(d, u, [(16, y), (24, y)], 2)


def g_clock(d, u):
    circle(d, u, 20, 20, 11)
    line(d, u, [(20, 13), (20, 20), (25, 23)])


def g_chart(d, u):
    for x, h in ((11, 8), (18, 14), (25, 20)):
        d.rounded_rectangle([x * u, (31 - h) * u, (x + 5) * u, 31 * u], radius=1.5 * u, fill=BLACK)


def g_chat(d, u):
    box(d, u, 8, 10, 32, 26, 5)
    d.polygon([(x * u, y * u) for x, y in [(14, 25), (14, 32), (21, 25)]], fill=BLACK)


def g_download(d, u):
    line(d, u, [(20, 9), (20, 24)])
    line(d, u, [(14, 18), (20, 24), (26, 18)])
    line(d, u, [(10, 31), (30, 31)])


GLYPHS = {"mail": g_mail, "spark": g_spark, "key": g_key, "shield": g_shield, "lock": g_lock,
          "family": g_family, "check": g_check, "ticket": g_ticket, "receipt": g_receipt,
          "clock": g_clock, "chart": g_chart, "chat": g_chat, "download": g_download}

if __name__ == "__main__":
    (OUT / "icons").mkdir(parents=True, exist_ok=True)
    logo().save(OUT / "logo-mark.png", optimize=True)
    for name, fn in GLYPHS.items():
        tile(fn).save(OUT / "icons" / f"{name}.png", optimize=True)
    print("wrote", 1 + len(GLYPHS), "images to", OUT)
