# 0002. Saves in the user data folder (packaged build only)
<!-- index | refs: #3, PR #12 -->

- **Status:** Proposed
- **Date:** 2026-11-28
- **Issues / PRs:** [#3](https://github.com/vectorviolet/logic-games/issues/3)

## Context

The game kept its progress in `saves/save.json`, relative to the working directory. A packaged
build changes into its bundle folder on start (`pygamine.resource_root()`), so the save lived
inside the game folder: an installer into `Program Files` can't write there without admin rights,
an uninstall or an update deletes it with the folder, and a portable zip moved elsewhere loses it.
The tests redirect `progress._DEFAULT_DIRECTORY` to a temporary folder, and every worktree has its
own `saves/`.

## Decision

- **Packaged build** (`sys._MEIPASS` is set, as `resource_root()` tests; PyInstaller): saves go to
  pygamine's `packaged_data_dir("logic-games", "saves")`, which is
  `%APPDATA%\VectorViolet\logic-games\saves` on Windows,
  `~/Library/Application Support/VectorViolet/logic-games/saves` on macOS and
  `$XDG_DATA_HOME` (default `~/.local/share`)`/VectorViolet/logic-games/saves` on Linux.
- **Running from source:** unchanged, the cwd-relative `saves/` (`progress._DEFAULT_DIRECTORY`,
  which the tests patch).
- **Browser:** localStorage (see [0001](0001-web-build.md)).
- One function decides, `progress.default_store()`, and `Progress` is the only place that builds
  the game's `SaveStore`. `packaged_data_dir` returns `None` for source runs and the web build,
  which means "use the default".
- **No migration** of 0.1.0 saves from inside the old game folder (the owner's decision, as for
  Highrise). The installer's update step deletes the old `_internal` folder, so an installer run
  over an unzipped 0.1.0 folder drops those saves.

## Consequences

An uninstall or update never touches progress, and it stays after an uninstall. Tests and
play-tests from source never touch the real saves folder.

## Alternatives considered

- Migrating the old saves on first start: more code for a game with one release; declined.
- A user data folder for source runs too: worktrees would share one save and tests would need a
  second redirect.
