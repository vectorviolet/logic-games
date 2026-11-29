"""Build the game-art images: the grid mark, cover, banner and social preview.

Phase 1 produced candidates for the owner's pick (the candidate files and sheets are in git
history, commit 9019223). The owner picked icon A (the Codex icon, docs/design/icon.png, turned
into icon files by scripts/make_icon.py) and look B for the cover, banner and social preview:
a grid of four of the game's puzzles above the title, with the game's pieces scattered around.
This script builds that look. Run from the repo root:

    uv run --with pillow python scripts/make_game_art.py

It writes docs/store/cover.png, docs/design/banner.png and docs/design/social-preview.png (the
full-size masters), 1280 px wide copies of them for the devlog, and the before-and-after grid
comparison, all in docs/devlog/img/game-art/. Everything is drawn here from the
game's own palette (src/settings.py) and fonts. Pillow is not a project dependency, so
`uv run --with pillow` supplies it for this one-off script.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DESIGN = DOCS / "design"
STORE = DOCS / "store"
SHEETS = DOCS / "devlog" / "img" / "game-art"
FONTS = ROOT / "assets" / "fonts"

TITLE = "Logic Games"
# No puzzle count: it may change as puzzles are added or dropped.
TAGLINE = "LOGIC PUZZLES"

# The game's own colors (src/settings.py and the board colors sampled from its screenshots).
BG_TOP = (18, 27, 45)
BG_BOTTOM = (9, 13, 24)
TEXT = (232, 238, 244)
CARD = (32, 45, 66)
CARD_BORDER = (80, 98, 126)
RED = (224, 110, 96)
CYAN = (108, 213, 217)
YELLOW = (217, 193, 108)
PINK = (217, 108, 186)
GREEN = (110, 224, 158)
BLUE = (58, 150, 222)
ORANGE = (236, 160, 100)
PURPLE = (150, 110, 230)
SLATE = (60, 74, 96)


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    name = "Selawik-Bold.ttf" if bold else "Selawik-Light.ttf"
    return ImageFont.truetype(str(FONTS / name), size)


def gradient(size: tuple[int, int]) -> Image.Image:
    """The game's own vertical background gradient."""
    w, h = size
    column = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        column.putpixel(
            (0, y),
            tuple(round(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t) for i in range(3)),
        )
    return column.resize((w, h)).convert("RGBA")


def rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    """An antialiased rounded-rectangle mask (drawn at 4x)."""
    big = Image.new("L", (size[0] * 4, size[1] * 4), 0)
    ImageDraw.Draw(big).rounded_rectangle(
        (0, 0, size[0] * 4 - 1, size[1] * 4 - 1), radius * 4, fill=255
    )
    return big.resize(size, Image.LANCZOS)


def shadow(image: Image.Image, blur: int, alpha: int) -> Image.Image:
    """A blurred black shadow of an RGBA image's shape, padded by `blur * 3` each side."""
    pad = blur * 3
    layer = Image.new(
        "RGBA", (image.width + 2 * pad, image.height + 2 * pad), (0, 0, 0, 0)
    )
    mask = Image.new("L", layer.size, 0)
    mask.paste(image.getchannel("A").point(lambda v: v * alpha // 255), (pad, pad))
    layer.putalpha(mask.filter(ImageFilter.GaussianBlur(blur)))
    return layer


def paste_with_shadow(
    canvas: Image.Image,
    image: Image.Image,
    center: tuple[float, float],
    blur: int = 12,
    alpha: int = 150,
    drop: int = 8,
) -> None:
    """Alpha-composite `image` (and a soft shadow under it) centered on `center`."""
    sh = shadow(image, blur, alpha)
    canvas.alpha_composite(
        sh, (round(center[0] - sh.width / 2), round(center[1] - sh.height / 2 + drop))
    )
    canvas.alpha_composite(
        image, (round(center[0] - image.width / 2), round(center[1] - image.height / 2))
    )


# -- pieces drawn from the game's own shapes ------------------------------------------------


def _ss(size: tuple[int, int], draw_fn, scale: int = 4) -> Image.Image:
    """Draw on a transparent canvas at `scale`x and shrink it for smooth edges."""
    layer = Image.new("RGBA", (size[0] * scale, size[1] * scale), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer), scale)
    return layer.resize(size, Image.LANCZOS)


def bar(w: int, h: int, color: tuple[int, int, int]) -> Image.Image:
    """A Traffic Jam vehicle: a rounded bar with a light rim."""

    def draw(d: ImageDraw.ImageDraw, s: int) -> None:
        r = round(min(w, h) * 0.22) * s
        rim = tuple(min(255, c + 45) for c in color)
        d.rounded_rectangle((0, 0, w * s - 1, h * s - 1), r, fill=rim)
        i = max(2, round(min(w, h) * 0.05)) * s
        d.rounded_rectangle((i, i, w * s - 1 - i, h * s - 1 - i), r, fill=color)

    return _ss((w, h), draw)


def disk_stack(w: int, colors: tuple[tuple[int, int, int], ...]) -> Image.Image:
    """A Tower of Hanoi peg with disks, widest at the bottom."""
    n = len(colors)
    dh = round(w * 0.17)
    h = round(w * 0.2) + n * dh + dh
    peg_w = max(4, round(w * 0.07))

    def draw(d: ImageDraw.ImageDraw, s: int) -> None:
        d.rounded_rectangle(
            (w // 2 * s - peg_w * s // 2, 0, w // 2 * s + peg_w * s // 2, h * s),
            peg_w * s // 2,
            fill=(90, 108, 134),
        )
        d.rounded_rectangle(
            (0, (h - round(dh * 0.5)) * s, w * s - 1, h * s - 1),
            dh * s // 4,
            fill=(90, 108, 134),
        )
        for k, color in enumerate(colors):
            dw = round(w * (0.46 + 0.5 * (k + 1) / n))
            y1 = h - round(dh * 0.5) - (n - k) * dh
            d.rounded_rectangle(
                ((w - dw) // 2 * s, y1 * s, ((w + dw) // 2) * s, (y1 + dh - 3) * s),
                dh * s // 3,
                fill=color,
            )

    return _ss((w, h), draw)


def pegs(d_size: int) -> Image.Image:
    """A Code Breaker guess row: four colored pegs."""
    gap = round(d_size * 0.28)
    w = 4 * d_size + 3 * gap
    colors = (RED, YELLOW, CYAN, PINK)

    def draw(d: ImageDraw.ImageDraw, s: int) -> None:
        for k, color in enumerate(colors):
            x = k * (d_size + gap) * s
            d.ellipse((x, 0, x + d_size * s - 1, d_size * s - 1), fill=color)

    return _ss((w, d_size), draw)


def box_piece(size: int) -> Image.Image:
    """A Box Pusher crate on its target: orange rounded square and a green ring."""

    def draw(d: ImageDraw.ImageDraw, s: int) -> None:
        d.rounded_rectangle(
            (0, 0, size * s - 1, size * s - 1), size * s // 5, fill=(255, 215, 170)
        )
        i = round(size * 0.06) * s
        d.rounded_rectangle(
            (i, i, size * s - 1 - i, size * s - 1 - i),
            size * s // 6,
            fill=(214, 150, 92),
        )

    return _ss((size, size), draw)


def player_piece(size: int) -> Image.Image:
    def draw(d: ImageDraw.ImageDraw, s: int) -> None:
        d.ellipse((0, 0, size * s - 1, size * s - 1), fill=(150, 205, 245))
        i = round(size * 0.07) * s
        d.ellipse((i, i, size * s - 1 - i, size * s - 1 - i), fill=BLUE)

    return _ss((size, size), draw)


def jug_piece(w: int, h: int, fill_frac: float) -> Image.Image:
    """A Water Jug jug: outlined glass, filled with water."""

    def draw(d: ImageDraw.ImageDraw, s: int) -> None:
        r = round(w * 0.18) * s
        d.rounded_rectangle((0, 0, w * s - 1, h * s - 1), r, fill=(205, 218, 232))
        t = max(3, round(w * 0.06)) * s
        d.rounded_rectangle((t, t, w * s - 1 - t, h * s - 1 - t), r, fill=(14, 20, 34))
        top = round((1 - fill_frac) * h) * s
        d.rounded_rectangle((t, top, w * s - 1 - t, h * s - 1 - t), r, fill=BLUE)
        d.rectangle((t, top, w * s - 1 - t, top + 5 * s), fill=(150, 214, 250))
        # Square off the water's top corners.
        d.rectangle((t, top, w * s - 1 - t, top + r), fill=BLUE)
        d.rectangle((t, top, w * s - 1 - t, top + 5 * s), fill=(150, 214, 250))

    return _ss((w, h), draw)


# -- the grid mark: four puzzles on a dark tile --------------------------------------------


def icon_tile(size: int = 1024) -> Image.Image:
    """The dark rounded-square tile the grid sits on."""
    tile = gradient((size, size))
    tile.putalpha(rounded_mask((size, size), round(size * 0.22)))
    return tile


def _circle(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, **kw) -> None:
    d.ellipse((cx - r, cy - r, cx + r, cy + r), **kw)


def traffic_card(cell: int) -> Image.Image:
    """Traffic Jam: a 3x3 lane, the red car (two cells) behind a cyan blocker, green exit."""
    s = 4
    big = cell * s
    layer = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    unit = round(cell * 0.235) * s
    gap = round(cell * 0.03) * s
    ox = round(cell * 0.075) * s
    oy = (big - (3 * unit + 2 * gap)) // 2

    def block(c: int, r: int, cw: int, ch: int, color: tuple[int, int, int]) -> None:
        x0, y0 = ox + c * (unit + gap), oy + r * (unit + gap)
        d.rounded_rectangle(
            (x0, y0, x0 + cw * unit + (cw - 1) * gap, y0 + ch * unit + (ch - 1) * gap),
            round(unit * 0.28),
            fill=color,
        )

    for r in range(3):
        for c in range(3):
            block(c, r, 1, 1, SLATE)
    block(0, 1, 2, 1, RED)
    block(2, 0, 1, 2, CYAN)
    block(0, 2, 1, 1, YELLOW)
    # The green exit mark on the right edge of the car's row.
    ex = ox + 3 * unit + 2 * gap + gap
    ey = oy + unit + gap
    d.polygon(
        [
            (ex, ey + unit * 0.1),
            (ex + unit * 0.42, ey + unit / 2),
            (ex, ey + unit * 0.9),
        ],
        fill=GREEN,
    )
    return layer.resize((cell, cell), Image.LANCZOS)


def code_card(cell: int) -> Image.Image:
    """Code Breaker: a row of three big pegs over a row of black-and-white feedback pins."""
    s = 4
    big = cell * s
    layer = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    r = cell * 0.12 * s
    xs = [cell * f * s for f in (0.24, 0.5, 0.76)]
    for x, color in zip(xs, (RED, YELLOW, CYAN)):
        _circle(d, x, cell * 0.34 * s, r, fill=color)
    # Feedback pins: two white, one empty ring, under the pegs.
    pin = cell * 0.075 * s
    for x, full in zip(xs, (True, True, False)):
        cy = cell * 0.7 * s
        if full:
            _circle(d, x, cy, pin, fill=TEXT)
        else:
            _circle(d, x, cy, pin, outline=TEXT, width=round(cell * 0.025 * s))
    return layer.resize((cell, cell), Image.LANCZOS)


def hanoi_card(cell: int) -> Image.Image:
    """Tower of Hanoi: the three disks on their peg (unchanged from the first grid)."""
    stack = disk_stack(round(cell * 0.78), (CYAN, YELLOW, ORANGE))
    layer = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    layer.alpha_composite(
        stack, ((cell - stack.width) // 2, (cell - stack.height) // 2 + 4)
    )
    return layer


def jug_card(cell: int) -> Image.Image:
    """Water Jug: a jug tilted a little, with a little water (its surface stays level)."""
    s = 4
    big = cell * s
    w, h = round(cell * 0.46) * s, round(cell * 0.64) * s
    radius = round(w * 0.09)
    rim = max(3, round(w * 0.07))

    def shape(inset: int) -> Image.Image:
        # A cup that narrows toward the base; blurring and thresholding rounds the corners.
        x0, y0 = (big - w) // 2 + inset, (big - h) // 2 + inset
        x1, y1 = x0 + w - 2 * inset, y0 + h - 2 * inset
        taper = round(w * 0.14)
        mask = Image.new("L", (big, big), 0)
        ImageDraw.Draw(mask).polygon(
            [(x0, y0), (x1, y0), (x1 - taper, y1), (x0 + taper, y1)], fill=255
        )
        mask = mask.filter(ImageFilter.GaussianBlur(radius)).point(
            lambda v: 255 if v > 150 else 0
        )
        return mask.rotate(16, Image.BICUBIC, center=(big / 2, big / 2))

    outer, inner = shape(0), shape(rim)
    surface_y = round(big * 0.55)
    below = Image.new("L", (big, big), 0)
    ImageDraw.Draw(below).rectangle((0, surface_y, big, big), fill=255)
    foam = Image.new("L", (big, big), 0)
    ImageDraw.Draw(foam).rectangle((0, surface_y, big, surface_y + 5 * s), fill=255)
    layer = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    layer.paste((205, 218, 232, 255), mask=outer)
    layer.paste((14, 20, 34, 255), mask=inner)
    layer.paste(BLUE + (255,), mask=ImageChops.multiply(inner, below))
    layer.paste((150, 214, 250, 255), mask=ImageChops.multiply(inner, foam))
    return layer.resize((cell, cell), Image.LANCZOS)


def mark_grid() -> Image.Image:
    """The 2x2 grid mark: Traffic Jam, Code Breaker, Tower of Hanoi and Water Jug."""
    size = 1024
    img = icon_tile(size)
    pad, gap = 64, 28
    cell = (size - 2 * pad - gap) // 2
    for n, make in enumerate((traffic_card, code_card, hanoi_card, jug_card)):
        x = pad + (n % 2) * (cell + gap)
        y = pad + (n // 2) * (cell + gap)
        face = Image.new("RGBA", (cell, cell), CARD + (255,))
        face.putalpha(rounded_mask((cell, cell), 56))
        img.alpha_composite(face, (x, y))
        img.alpha_composite(make(cell), (x, y))
    return img


# -- cover, banner, social preview -----------------------------------------------------------


def draw_title(
    img: Image.Image,
    size: int,
    pos: tuple[int, int],
    anchor: str = "mm",
    tagline: bool = True,
) -> None:
    """The title in the game's own font, with the tagline below it."""
    d = ImageDraw.Draw(img)
    f = font(size)
    box = d.textbbox(pos, TITLE, font=f, anchor=anchor)
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).text(
        (pos[0], pos[1] + size // 14), TITLE, font=f, anchor=anchor, fill=(0, 0, 0, 200)
    )
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(size // 18)))
    d = ImageDraw.Draw(img)
    d.text(pos, TITLE, font=f, anchor=anchor, fill=TEXT)
    if tagline:
        tf = font(max(14, round(size * 0.2)), bold=False)
        spaced = " ".join(TAGLINE)
        ty = box[3] + round(size * 0.28)
        tx = (box[0] + box[2]) // 2 if anchor[0] == "m" else box[0]
        d.text(
            (tx, ty),
            spaced,
            font=tf,
            anchor="mm" if anchor[0] == "m" else "lm",
            fill=(140, 156, 176),
        )


def floating_pieces(
    img: Image.Image,
    area: tuple[int, int, int, int],
    seed: int,
    scale: float,
    count: int,
) -> None:
    """Scatter the game's pieces, tilted, inside `area`; pieces may be clipped by the edge."""
    rng = random.Random(seed)
    makers = [
        lambda s: bar(round(250 * s), round(110 * s), RED),
        lambda s: bar(round(250 * s), round(110 * s), CYAN),
        lambda s: bar(round(340 * s), round(110 * s), YELLOW),
        lambda s: bar(round(250 * s), round(110 * s), PINK),
        lambda s: disk_stack(round(190 * s), (CYAN, YELLOW, ORANGE)),
        lambda s: pegs(round(60 * s)),
        lambda s: box_piece(round(120 * s)),
        lambda s: player_piece(round(100 * s)),
        lambda s: jug_piece(round(120 * s), round(190 * s), 0.6),
        lambda s: bar(round(250 * s), round(110 * s), GREEN),
    ]
    x0, y0, x1, y1 = area
    cols = max(2, round(math.sqrt(count * (x1 - x0) / (y1 - y0))))
    rows = math.ceil(count / cols)
    order = list(range(count))
    rng.shuffle(order)
    for n, k in enumerate(order):
        cx = x0 + ((n % cols) + 0.5 + rng.uniform(-0.25, 0.25)) * (x1 - x0) / cols
        cy = y0 + ((n // cols) + 0.5 + rng.uniform(-0.25, 0.25)) * (y1 - y0) / rows
        sprite = makers[k % len(makers)](scale * rng.uniform(0.85, 1.15))
        sprite = sprite.rotate(
            rng.choice((-1, 1)) * rng.uniform(6, 24), Image.BICUBIC, expand=True
        )
        sprite.putalpha(sprite.getchannel("A").point(lambda v: v * 235 // 255))
        paste_with_shadow(img, sprite, (cx, cy), 10, 120, 7)


def look(size: tuple[int, int], kind: str, mark: Image.Image) -> Image.Image:
    """The grid mark and the title, with the game's own pieces floating around them."""
    w, h = size
    img = gradient(size)
    if kind == "cover":
        floating_pieces(img, (-20, -40, w + 20, 100), 3, 0.42, 7)
        floating_pieces(img, (-20, 405, w + 20, h + 50), 5, 0.42, 8)
        small = mark.resize((140, 140), Image.LANCZOS)
        paste_with_shadow(img, small, (w // 2, 175), 10, 150, 6)
        draw_title(img, 80, (w // 2, 300))
    elif kind == "banner":
        floating_pieces(img, (1280, -40, w + 40, h + 40), 7, 0.7, 6)
        small = mark.resize((250, 250), Image.LANCZOS)
        paste_with_shadow(img, small, (190, h // 2), 12, 150, 8)
        draw_title(img, 150, (350, h // 2 - 30), anchor="lm")
    else:
        floating_pieces(img, (-20, -40, w + 20, 100), 11, 0.5, 8)
        floating_pieces(img, (-20, 540, w + 20, h + 50), 13, 0.5, 9)
        small = mark.resize((200, 200), Image.LANCZOS)
        paste_with_shadow(img, small, (w // 2, 235), 12, 150, 8)
        draw_title(img, 110, (w // 2, 385))
    return img


# -- comparison sheet ------------------------------------------------------------------------


def label(img: Image.Image, text: str, xy: tuple[int, int], size: int = 34) -> None:
    ImageDraw.Draw(img).text(xy, text, font=font(size), fill=TEXT, anchor="la")


def grid_sheet(old: Image.Image, new: Image.Image, path: Path) -> None:
    """The first grid and the new one: big, then at 64, 32 and 16 px on dark and light."""
    col = 560
    sheet = Image.new("RGBA", (2 * col + 40, 720), (24, 30, 44, 255))
    for n, (name, mark) in enumerate(
        (("Before (with Box Pusher)", old), ("After (with Water Jug)", new))
    ):
        x = 40 + n * col
        label(sheet, name, (x, 16), 30)
        sheet.alpha_composite(mark.resize((420, 420), Image.LANCZOS), (x, 70))
        sheet.alpha_composite(
            Image.new("RGBA", (200, 90), (236, 238, 242, 255)), (x + 300, 515)
        )
        for px, size in ((0, 64), (80, 32), (130, 16), (310, 64), (390, 32)):
            small = mark.resize((size, size), Image.LANCZOS)
            sheet.alpha_composite(small, (x + px, 528 + (64 - size) // 2))
    sheet.convert("RGB").save(path, optimize=True)


def main() -> None:
    DESIGN.mkdir(parents=True, exist_ok=True)
    STORE.mkdir(parents=True, exist_ok=True)
    SHEETS.mkdir(parents=True, exist_ok=True)
    mark = mark_grid()
    mark.save(SHEETS / "grid-v2.png", optimize=True)
    old = Image.open(SHEETS / "grid-v1.png").convert("RGBA")
    grid_sheet(old, mark, SHEETS / "grid-comparison.png")
    targets = {
        "cover": (STORE / "cover.png", (630, 500)),
        "banner": (DESIGN / "banner.png", (1920, 600)),
        "social": (DESIGN / "social-preview.png", (1280, 640)),
    }
    for kind, (path, size) in targets.items():
        image = look(size, kind, mark).convert("RGB")
        image.save(path, optimize=True)
        # The devlog keeps its images at most 1280 px wide.
        if image.width > 1280:
            image = image.resize(
                (1280, round(image.height * 1280 / image.width)), Image.LANCZOS
            )
        image.save(SHEETS / f"final-{path.name}", optimize=True)


if __name__ == "__main__":
    main()
