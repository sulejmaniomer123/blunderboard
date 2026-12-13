# Blunderboard v0.1.1 — Game-over fixes and new tools

## Fixed

- Checkmating a bot now immediately shows a clear win/loss result window.
- Results remain visible instead of being replaced by automatic-analysis messages.
- Bot replies arriving after history navigation can no longer alter an earlier position.
- Finished games no longer show a turn indicator; mate labels and review progress reset correctly.
- Resignation and draw claims apply only to the latest live position.

## Added

- Rematch, Review game and Export PGN actions after a game ends.
- Takebacks, including reopening a checkmated game.
- Last-game recovery with a Restore game button.
- Copy FEN and custom FEN position setup.
- Resume bot after stopping a search or browsing the game history.

## Requirements

Apple Silicon Mac with macOS 26 or later. Python, Stockfish 19 and God Of Blunder 1234 are included. Multiplayer remains local to one Mac; no online service or game clocks are included.

Extract the Mac App ZIP and open Blunderboard.app. Keep the complete source ZIP and checksums alongside the app in the GitHub release. The app remains ad-hoc signed and is not notarized.

Export games before replacing v0.1.0; that version did not save recovery data. v0.1.1 keeps one local recovery slot, so export PGNs for permanent storage.
