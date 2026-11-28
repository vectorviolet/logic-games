# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project aims to
follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Renamed the three puzzles whose names are trademarks: Rush Hour is now Traffic Jam, Mastermind is
  now Code Breaker and Sokoban is now Box Pusher (Turkish: Trafik Sıkışıklığı, Şifre Kırıcı, Kutu
  İtici). Mechanics and levels are unchanged. Saves from 0.1.0 carry over: best moves, unlocked
  levels and seen tutorials migrate to the new names on first load.

## [0.1.0] – 2026-10-24

Initial release. A bundle of five logic puzzles behind one hub: Water Jug Puzzle, Tower of Hanoi,
Rush Hour, Mastermind and Sokoban. They share one arcade shell: solving a level unlocks the next
with a persisted best-move count, levels keep generating, English and Türkçe switchable on any
screen, a one-time tutorial per game, sound and game-feel effects, and the shared startup splash
used by the sibling games. Ships with the bundled Selawik font (SIL OFL), CI (test suite and a
headless smoke test through the real `run()`) and cross-platform release builds.
