"""Sound effect playback -- a thin wrapper around pygamine's GameAudio.play_sfx.

GameAudio.play_sfx puts every sound on one shared channel (see
pygamine/ecs/game_audio.py), so two sounds requested close together cut
each other off rather than mixing -- the most recent call wins. That's used
deliberately here: winning a level calls play("pour") for the winning move
and then play("solved") for the win jingle, and the jingle naturally takes
over rather than needing to suppress the pour sound explicitly.

Files live in assets/sounds/, named after the event they play for.
gameplay sounds (pour/clink/error/solved) are CC0 Freesound clips
(see assets/SOURCES.yaml), transcoded to Ogg Vorbis because pygbag's web build
rejects WAV; the UI sounds (click/switch) are from Kenney's CC0 UI Pack
(https://www.kenney.nl/assets/ui-pack), reused from this user's other
pygame projects (see e.g. highrise/assets/sounds/).
"""

from __future__ import annotations

from pathlib import Path

from pygamine import GameAudio

_SOUNDS_DIR = Path("assets/sounds")

_FILES = {
    "pour": "pour.ogg",
    "clink": "clink.ogg",
    "error": "error.ogg",
    "solved": "solved.ogg",
    "click": "click.ogg",
    "switch": "switch.ogg",
}


def play(name: str) -> None:
    GameAudio.play_sfx(str(_SOUNDS_DIR / _FILES[name]))
