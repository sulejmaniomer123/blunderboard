# 1.0.0

- Add a named local game library with search, reopen, update, save-as-copy and confirmed removal.
- Persist main lines, headers and completed Stockfish move annotations using bounded atomic storage.
- Add White/Black review summaries with move-quality counts, partial-review progress and a link to the largest evaluated loss.
- Reopen saved analysis without automatically starting a bot.
- Update the app bundle, About window and interface to 1.0.0.
- Update unsaved-change handling to recognize saved library games.
- Preserve v0.1.1 fixes and v0.1.2 sprite/board styles.

# 0.1.2

- Add selectable Black & white linework and Maple & walnut sprite sets.
- Add a photographed wooden board theme with standard light upper-left orientation.
- Keep the original Classic pieces and all existing board themes.
- Use the selected sprites in promotion choices; save piece style locally.
- Add sprite mapping and fallback regression checks.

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
