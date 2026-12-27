# Session logs and a Settings page with Logs
<!-- index | refs: #48, PR #49 -->

**Date:** 2026-12-27 · **Area:** Tooling, UI · **Issue:** [#48](https://github.com/vectorviolet/logic-games/issues/48) · **PR:** [#49](https://github.com/vectorviolet/logic-games/pull/49)

## Context

The installed game has no console, so a crash on a friend's computer left nothing to look at.
pygamine 2.1.0 added session log files and a crash report
([ADR 0015](../../src/pygamine/docs/decisions/0015-session-logs-and-crash-report.md)). The owner
asked for a logs folder button in the settings. Logic Games had no settings page.

## Options

Where the button goes without a settings page: on the hub next to Credits, on the Credits page, or
on a new, minimal Settings page.

## Decision

A small **Settings** button in the hub's bottom-left corner opens a page with **Logs** and **Back**,
the same as in The Hunted. Claude Code decided this as the lead of the change; it is up to the
owner's review. The crash notice pygamine shows on the next start says "Logs: Settings > Logs",
which is then the real path, in Turkish too. Credits and the language toggle stay where they were,
and the Settings page has the language toggle like every other screen. Where there is no logs folder
to open (the browser build), the button doesn't show.

The desktop entry point starts the log and runs through `logs.run_guarded()`; the browser one only
starts the log. The game logs levels started and solved, closed puzzles, saves and language
changes (the language itself is not saved).

## Rejected alternatives

- A Logs button directly on the hub or the Credits page: one screen less, but the engine's notice
  points to Settings, and neither place is where one looks for logs.

## Result

| Hub | Settings |
|---|---|
| ![Hub with the Settings button](img/session-logs/hub-en.png) | ![Settings page](img/session-logs/settings-en.png) |
| ![Hub in Turkish](img/session-logs/hub-tr.png) | ![Settings page in Turkish](img/session-logs/settings-tr.png) |

## Revisit if

- The game gets real settings: they belong on this page.
