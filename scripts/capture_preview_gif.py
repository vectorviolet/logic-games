"""Records docs/preview.gif, the README's animated preview: Tower of Hanoi's first level
(3 disks) solved in its 7 optimal moves with real mouse events, at 1920x1080.

Needs Pillow, which the project does not depend on, so run it with `--with`:

    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy uv run --with pillow python scripts/capture_preview_gif.py [OUT.gif]

Like capture_screenshots.py it never touches the real saves/ folder.
"""

from __future__ import annotations

import os
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

import capture_screenshots as shots  # noqa: E402 (also puts src/ on sys.path)

audio, progress = shots.audio, shots.progress

#: a frame of the clip is taken every this many 60 fps game frames
STRIDE = 3
FRAME_MS = round(1000 / 60 * STRIDE)
#: game frames the board is left to settle (the first and last frame, between moves)
PAUSE = 24


def hanoi_moves(
    disks: int, source: int = 0, spare: int = 1, target: int = 2
) -> Iterator[tuple[int, int]]:
    """The optimal solution as (from peg, to peg) pairs."""
    if disks == 0:
        return
    yield from hanoi_moves(disks - 1, source, target, spare)
    yield source, target
    yield from hanoi_moves(disks - 1, spare, source, target)


def record(session: shots.Session) -> list[Image.Image]:
    shots._start(session, "hanoi")
    board = session.puzzle
    clip: list[Image.Image] = []
    tick = 0

    def step(frames: int) -> None:
        nonlocal tick
        for _ in range(frames):
            board.update(1 / 60, session.pos)
            if tick % STRIDE == 0:
                frame = session.shot()
                clip.append(
                    Image.frombytes(
                        "RGB", frame.get_size(), pygame.image.tobytes(frame, "RGB")
                    )
                )
            tick += 1

    def glide(target: tuple[float, float], frames: int) -> None:
        """Moves the mouse to `target` in a straight line over `frames` frames."""
        start = pygame.Vector2(session.pos)
        for i in range(1, frames + 1):
            session.pos = tuple(start.lerp(target, i / frames))
            step(1)

    session.pos = (shots.settings.VIRTUAL_W / 2, 40)
    step(PAUSE)
    for source, destination in hanoi_moves(len(board.pegs[0])):
        grab = tuple(board._disk_center(source, len(board.pegs[source]) - 1))
        glide(grab, 6)
        session.press(grab)
        drop = board._peg_hit_rect(destination).center
        glide(drop, 14)
        session.release(drop)
        step(10)
    assert board.solved
    step(PAUSE * 2)
    return clip


def palette_frames(frames: list[Image.Image], count: int = 8) -> list[Image.Image]:
    """Frames spread over the clip, so colors that only appear later are in the palette."""
    last = len(frames) - 1
    return [frames[round(i * last / (count - 1))] for i in range(count)]


def save_gif(frames: list[Image.Image], path: Path) -> None:
    """One 256-color palette for the whole clip."""
    samples = palette_frames(frames)
    width, height = samples[0].size
    sheet = Image.new("RGB", (width, height * len(samples)))
    for i, sample in enumerate(samples):
        sheet.paste(sample, (0, i * height))
    palette = sheet.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    indexed = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    path.parent.mkdir(parents=True, exist_ok=True)
    indexed[0].save(
        path,
        save_all=True,
        append_images=indexed[1:],
        duration=FRAME_MS,
        loop=0,
        optimize=True,
        disposal=1,
    )
    print(f"Saved {path} ({path.stat().st_size / 1e6:.2f} MB, {len(frames)} frames)")


def main(path: Path) -> None:
    pygame.init()
    pygame.display.set_mode((shots.settings.VIRTUAL_W, shots.settings.VIRTUAL_H))
    real_play, real_directory = audio.play, progress._DEFAULT_DIRECTORY
    audio.play = lambda *args, **kwargs: None  # type: ignore[assignment]
    try:
        with tempfile.TemporaryDirectory() as tmp:
            progress._DEFAULT_DIRECTORY = tmp
            save_gif(record(shots.Session(Path(tmp))), path)
    finally:
        audio.play, progress._DEFAULT_DIRECTORY = real_play, real_directory


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("docs/preview.gif"))
