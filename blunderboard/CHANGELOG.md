# 0.1.1

- Fix missing game-over announcement after checkmating a bot; add win/loss/draw window and persistent result summary.
- Add Rematch, Review game and Export PGN actions to the result window.
- Fix analysis status overwriting game-over messages and stale bot replies after history navigation.
- Add Take back, including reopening a finished game and taking back a human/bot turn.
- Add local last-game recovery and a Restore game control.
- Add Copy FEN and validated FEN position setup.
- Add Resume bot after Stop or history browsing.
- Fix terminal turn indicators, mate display and stale review progress.
- Restrict resignation/draw claims to the latest live position.
- Add backend, state-helper and complete front-end move-flow regression checks.

# 0.1.0

- Standalone Apple Silicon Mac app with bundled Python runtime.
- Click-to-play standard chess, promotion selection, legal move hints, three board themes and board flip.
- Built-in Stockfish 19 and original God Of Blunder 1234.
- External executable UCI engine loading and handshake checks.
- Local two-player games, resignation and claimable draws.
- PGN file/text import, collections, navigation, comments and annotated PGN export.
- Automatic current-position/latest-move analysis and full main-line Stockfish review.
- Move-quality labels, White-relative evaluation bar, best lines and forced-mate explanations.
- Local-only operation, no account/server, GPL source and required third-party notices.
