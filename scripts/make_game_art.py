"""Build the game-art candidates: icon, cover, banner and social preview.

Phase 1 of the art card: every look is a candidate for the owner to pick from, written to
docs/design/candidates/ and shown side by side on sheets in docs/devlog/img/game-art/. Run from
the repo root:

    uv run --with pillow python scripts/make_game_art.py

The code-built icon and the floating pieces are drawn here from the game's own palette. The
"boards" looks crop the real gameplay screenshots in docs/. The Codex icons are generated
separately (their raw outputs are docs/design/candidates/icon-codex-*-raw.png); this script only
squares and rounds them (the raw files are not committed). Pillow is not a project dependency,
so `uv run --with pillow` supplies it for this one-off script.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUT = DOCS / "design" / "candidates"
SHEETS = DOCS / "devlog" / "img" / "game-art"
FONTS = ROOT / "assets" / "fonts"

TITLE = "Logic Games"
TAGLINE = "FIVE LOGIC PUZZLES"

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

# Crops of the real screenshots in docs/ (1920x1080), board only, no HUD text.
SHOTS = {
    "traffic": ("traffic_jam_hard_level.png", (590, 180, 1350, 910)),
    "code": ("code_breaker_drag.png", (640, 150, 1280, 930)),
    "box": ("box_pusher_push.png", (640, 180, 1280, 720)),
    "hanoi": ("hanoi_static.png", (330, 150, 1590, 850)),
    "jugs": ("generated_level.png", (420, 300, 1500, 900)),
}
SHOT_ORDER = ("jugs", "hanoi", "traffic", "code", "box")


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


# -- icon ------------------------------------------------------------------------------------


def icon_tile(size: int = 1024) -> Image.Image:
    """The dark rounded-square tile every icon candidate sits on."""
    tile = gradient((size, size))
    tile.putalpha(rounded_mask((size, size), round(size * 0.22)))
    return tile


def icon_code() -> Image.Image:
    """Candidate C: a 2x2 quilt of the game's own pieces, one per puzzle family."""
    size = 1024
    img = icon_tile(size)
    pad, gap = 64, 28
    cell = (size - 2 * pad - gap) // 2
    cards = []
    for ix in range(2):
        for iy in range(2):
            x, y = pad + ix * (cell + gap), pad + iy * (cell + gap)
            card = Image.new("RGBA", (cell, cell), CARD + (255,))
            card.putalpha(rounded_mask((cell, cell), 56))
            cards.append((card, x, y))
    # 1: Traffic Jam, a red car heading for the green exit.
    # 2: Tower of Hanoi, three disks.   3: Code Breaker pegs.   4: Box Pusher crate + player.
    for card, x, y in cards:
        img.alpha_composite(card, (x, y))
    cx = [pad + cell // 2, pad + cell + gap + cell // 2]
    # Top-left: red car on a lane, with a green exit nub.
    car = bar(round(cell * 0.8), round(cell * 0.36), RED)
    img.alpha_composite(car, (cx[0] - car.width // 2 - 12, cx[0] - car.height // 2))
    exit_nub = Image.new("RGBA", (26, round(cell * 0.36)), GREEN + (255,))
    img.alpha_composite(exit_nub, (pad + cell - 26, cx[0] - exit_nub.height // 2))
    # Bottom-left: three disks (peg sprite).
    stack = disk_stack(round(cell * 0.78), (CYAN, YELLOW, ORANGE))
    img.alpha_composite(
        stack, (cx[0] - stack.width // 2, cx[1] - stack.height // 2 + 4)
    )
    # Top-right: 2x2 code pegs.
    peg_d = round(cell * 0.27)
    for k, color in enumerate((RED, YELLOW, CYAN, PINK)):
        px = cx[1] + (k % 2 - 0.5) * peg_d * 1.45 - peg_d / 2
        py = cx[0] + (k // 2 - 0.5) * peg_d * 1.45 - peg_d / 2
        dot = Image.new("RGBA", (peg_d, peg_d), (0, 0, 0, 0))
        ImageDraw.Draw(dot).ellipse((0, 0, peg_d - 1, peg_d - 1), fill=color)
        img.alpha_composite(dot, (round(px), round(py)))
    # Bottom-right: crate next to the player.
    unit = round(cell * 0.36)
    crate = box_piece(unit)
    img.alpha_composite(crate, (cx[1] - unit - 6, cx[1] - unit // 2))
    img.alpha_composite(player_piece(unit), (cx[1] + 6, cx[1] - unit // 2))
    return img


def icon_from_codex(path: Path) -> Image.Image:
    """Square, resize and round a Codex icon; keeps its own art, only trims the corners."""
    img = Image.open(path).convert("RGBA")
    side = min(img.size)
    left, top = (img.width - side) // 2, (img.height - side) // 2
    img = img.crop((left, top, left + side, top + side)).resize(
        (1024, 1024), Image.LANCZOS
    )
    alpha = ImageChops.multiply(img.getchannel("A"), rounded_mask((1024, 1024), 226))
    img.putalpha(alpha)
    return img


# -- cover, banner, social preview -----------------------------------------------------------


def shot_card(key: str, size: tuple[int, int]) -> Image.Image:
    """One real screenshot's board, fitted into a rounded card with the game's border."""
    name, box = SHOTS[key]
    src = Image.open(DOCS / name).convert("RGB").crop(box)
    w, h = size
    inner = (w - 24, h - 24)
    scale = min(inner[0] / src.width, inner[1] / src.height)
    src = src.resize(
        (round(src.width * scale), round(src.height * scale)), Image.LANCZOS
    )
    face = Image.new("RGBA", size, (13, 19, 32, 255))
    face.alpha_composite(
        src.convert("RGBA"), ((w - src.width) // 2, (h - src.height) // 2)
    )
    src = face
    radius = max(8, round(min(w, h) * 0.07))
    border = Image.new("RGBA", size, CARD_BORDER + (255,))
    border.paste(src.crop((2, 2, w - 2, h - 2)), (2, 2))
    border.putalpha(rounded_mask(size, radius))
    return border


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


def boards_look(size: tuple[int, int], kind: str) -> Image.Image:
    """Look 1: the title over a row (or two) of real gameplay boards."""
    w, h = size
    img = gradient(size)
    if kind == "cover":
        draw_title(img, 96, (w // 2, 96))
        card_w, card_h, gap = 184, 140, 14
        rows = [SHOT_ORDER[:3], SHOT_ORDER[3:]]
        y0 = 205
        for r, keys in enumerate(rows):
            total = len(keys) * card_w + (len(keys) - 1) * gap
            for c, key in enumerate(keys):
                card = shot_card(key, (card_w, card_h))
                cx = (w - total) / 2 + c * (card_w + gap) + card_w / 2
                paste_with_shadow(
                    img, card, (cx, y0 + r * (card_h + gap) + card_h / 2), 8, 140, 5
                )
    elif kind == "banner":
        draw_title(img, 120, (90, h // 2 - 30), anchor="lm")
        card_w, card_h, gap = 190, 220, 14
        total = 5 * card_w + 4 * gap
        for c, key in enumerate(SHOT_ORDER):
            card = shot_card(key, (card_w, card_h))
            cx = w - 60 - total + c * (card_w + gap) + card_w / 2
            paste_with_shadow(img, card, (cx, h / 2), 12, 150, 8)
    else:
        draw_title(img, 140, (w // 2, 140))
        card_w, card_h, gap = 224, 210, 16
        total = 5 * card_w + 4 * gap
        for c, key in enumerate(SHOT_ORDER):
            card = shot_card(key, (card_w, card_h))
            cx = (w - total) / 2 + c * (card_w + gap) + card_w / 2
            paste_with_shadow(img, card, (cx, 470), 12, 150, 8)
    return img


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


def pieces_look(size: tuple[int, int], kind: str, icon: Image.Image) -> Image.Image:
    """Look 2: the icon and the title, with the game's own pieces floating around them."""
    w, h = size
    img = gradient(size)
    if kind == "cover":
        floating_pieces(img, (-20, -40, w + 20, 100), 3, 0.42, 7)
        floating_pieces(img, (-20, 405, w + 20, h + 50), 5, 0.42, 8)
        mark = icon.resize((140, 140), Image.LANCZOS)
        paste_with_shadow(img, mark, (w // 2, 175), 10, 150, 6)
        draw_title(img, 80, (w // 2, 300))
    elif kind == "banner":
        floating_pieces(img, (1280, -40, w + 40, h + 40), 7, 0.7, 6)
        mark = icon.resize((250, 250), Image.LANCZOS)
        paste_with_shadow(img, mark, (190, h // 2), 12, 150, 8)
        draw_title(img, 150, (350, h // 2 - 30), anchor="lm")
    else:
        floating_pieces(img, (-20, -40, w + 20, 100), 11, 0.5, 8)
        floating_pieces(img, (-20, 540, w + 20, h + 50), 13, 0.5, 9)
        mark = icon.resize((200, 200), Image.LANCZOS)
        paste_with_shadow(img, mark, (w // 2, 235), 12, 150, 8)
        draw_title(img, 110, (w // 2, 385))
    return img


# -- comparison sheets ----------------------------------------------------------------------


def label(img: Image.Image, text: str, xy: tuple[int, int], size: int = 34) -> None:
    ImageDraw.Draw(img).text(xy, text, font=font(size), fill=TEXT, anchor="la")


def icon_sheet(icons: list[tuple[str, Image.Image]], path: Path) -> None:
    """Each icon at 256, 64 and 32 px (and a 16 px dot), on dark and light backgrounds."""
    col_w, row_h = 360, 640
    sheet = Image.new("RGBA", (col_w * len(icons) + 40, row_h + 40), (24, 30, 44, 255))
    for n, (name, icon) in enumerate(icons):
        x = 40 + n * col_w
        label(sheet, name, (x, 20))
        sheet.alpha_composite(icon.resize((256, 256), Image.LANCZOS), (x, 80))
        light = Image.new("RGBA", (col_w - 20, 150), (236, 238, 242, 255))
        sheet.alpha_composite(light, (x, 360))
        dark = Image.new("RGBA", (col_w - 20, 100), (14, 18, 28, 255))
        sheet.alpha_composite(dark, (x, 520))
        for px, ys in ((0, 64), (90, 32), (150, 16)):
            small = icon.resize((ys, ys), Image.LANCZOS)
            sheet.alpha_composite(
                small, (x + 10 + px, 380 + (64 - ys) // 2 + (0 if ys == 64 else 0))
            )
            sheet.alpha_composite(small, (x + 10 + px, 540 + (64 - ys) // 2))
    sheet.convert("RGB").save(path, optimize=True)


def look_sheet(title: str, looks: list[Image.Image], path: Path, width: int) -> None:
    """Looks stacked vertically at `width` px wide, each labeled A, B, ..."""
    scaled = [
        i.resize((width, round(i.height * width / i.width)), Image.LANCZOS)
        for i in looks
    ]
    gap = 70
    sheet = Image.new(
        "RGBA",
        (width + 80, sum(i.height for i in scaled) + gap * len(scaled) + 80),
        (24, 30, 44, 255),
    )
    label(sheet, title, (40, 10), 36)
    y = 70
    for n, img in enumerate(scaled):
        label(sheet, f"{chr(65 + n)}", (40, y), 34)
        sheet.alpha_composite(img, (40, y + 44))
        y += img.height + gap
    sheet.convert("RGB").save(path, optimize=True)


def look_sheet_wide(
    title: str, looks: list[Image.Image], path: Path, width: int
) -> None:
    """Looks side by side (for the narrow cover), each labeled A, B."""
    scaled = [
        i.resize((width, round(i.height * width / i.width)), Image.LANCZOS)
        for i in looks
    ]
    sheet = Image.new(
        "RGBA",
        (len(scaled) * (width + 40) + 40, scaled[0].height + 130),
        (24, 30, 44, 255),
    )
    label(sheet, title, (40, 10), 36)
    for n, img in enumerate(scaled):
        x = 40 + n * (width + 40)
        label(sheet, chr(65 + n), (x, 60), 34)
        sheet.alpha_composite(img, (x, 110))
    sheet.convert("RGB").save(path, optimize=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    SHEETS.mkdir(parents=True, exist_ok=True)
    icons: list[tuple[str, Image.Image]] = []
    for letter, key in (("A", "a"), ("B", "b")):
        raw = OUT / f"icon-codex-{key}-raw.png"
        if raw.exists():
            icon = icon_from_codex(raw)
            icon.save(OUT / f"icon-{key}.png", optimize=True)
            icons.append((f"{letter} (Codex)", icon))
    code = icon_code()
    code.save(OUT / "icon-c.png", optimize=True)
    icons.append(("C (code-built)", code))
    icon_sheet(icons, SHEETS / "icon-candidates.png")

    sizes = {"cover": (630, 500), "banner": (1920, 600), "social-preview": (1280, 640)}
    for kind, size in sizes.items():
        base = kind if kind != "social-preview" else "social"
        a = boards_look(size, base)
        b = pieces_look(size, base, code)
        a.convert("RGB").save(OUT / f"{kind}-a.png", optimize=True)
        b.convert("RGB").save(OUT / f"{kind}-b.png", optimize=True)
        if kind == "cover":
            look_sheet_wide(
                "Cover 630x500", [a, b], SHEETS / "cover-candidates.png", 630
            )
        else:
            look_sheet(
                f"{kind.title()} {size[0]}x{size[1]}",
                [a, b],
                SHEETS / f"{kind}-candidates.png",
                1280,
            )


if __name__ == "__main__":
    main()
