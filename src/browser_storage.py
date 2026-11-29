"""The game-specific part of the browser build (pygbag).

The browser helpers every game shares (`is_web`, fullscreen, focus) are the
engine's `pygamine.web`. What stays here is what only this game needs: whether
the browser lets the page keep its save. A test replaces pygbag's
`platform.window` with a fake; on desktop nothing here is ever called.
"""

from __future__ import annotations

from typing import Any


def _window() -> Any:
    """pygbag's `platform.window`: the browser's JavaScript `window`."""
    import platform

    # pygbag's platform module adds `window`; the standard library's has none.
    return platform.window  # type: ignore[attr-defined]


def storage_available() -> bool:
    """True when the browser lets the page keep data in localStorage. In a blocked
    (private or sandboxed) frame pygamine's SaveStore quietly falls back to memory, so
    nothing it saves survives a reload; this is the one probe that tells."""
    try:
        storage = _window().localStorage
        storage.setItem("logic-games-probe", "1")
        storage.removeItem("logic-games-probe")
    except Exception:  # JS errors surface as arbitrary exception types
        return False
    return True
