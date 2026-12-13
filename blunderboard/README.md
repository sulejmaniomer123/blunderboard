# Blunderboard

A local Mac chess GUI with a playable board, UCI engine opponents, PGN collections and Stockfish move review. Version 1.0.0. GPL-3.0-or-later.

## Requirements and play

The bundled app targets **Apple Silicon and macOS 26 or later**. Its Python runtime, python-chess, Stockfish 19 and God Of Blunder 1234 are bundled: no Python, Homebrew, terminal commands or account needed to play. This is an ad-hoc signed development build, not notarized.

Choose **Person · same Mac**, **Stockfish 19**, **God Of Blunder 1234**, or add an executable UCI engine. Choose your side, then **Start game**. Click a piece and its destination; legal moves are highlighted. Promotions offer queen/rook/bishop/knight. Castling uses the king's destination. En passant, checkmate, stalemate and automatic draws follow standard chess rules. Claim draw becomes available for claimable draws. You can flip the board and play either colour. Games have no clocks in this release; bot time is a search limit, not a game time control. There is no online multiplayer.

**God Of Blunder 1234** is the original deliberately weak UCI engine from the earlier project, not merely a random-move placeholder. Stockfish is the strong built-in bot and always supplies analysis, regardless of the opponent. Bot strength varies with search time; all searches use one thread and up to 64 MB hash per engine. A maximum of two engine jobs run concurrently.

## New in v1.0.0

**Save game** opens a named save dialog. Games are stored in the local **Library**, including the complete main line, headers and completed analysis. Re-saving updates the current library entry; **Save as new copy** keeps a separate entry. **Library** lets you search by game name/player, reopen games and remove entries after confirmation. Saved games open in review mode; they do not immediately start an engine. You can play a new continuation and save it back or as a copy.

The library is limited to 200 games and 32 MiB. It is stored at `~/Library/Application Support/dev.blunderboard.mac/Library.json` with owner-only file permissions. Writes use a temporary file, synchronization and atomic replacement. Invalid/corrupt libraries are left unchanged. Keep exported PGNs or a separate copy of Library.json as a backup; the library does not sync to GitHub or the cloud.

After **Review game**, a summary shows White/Black counts for Best, Excellent, Good, Forced, Inaccuracy, Mistake and Blunder. **Summary** can reopen it, including for a partially reviewed game. The largest evaluated loss links to that position; mate swings are labelled separately. These are counts of completed Stockfish searches, not an official accuracy rating. Save the game after review to retain those labels in the library.

The app, About window and bundle version now identify as 1.0.0. This is a versioned public-release build, not a claim that every possible OS, engine or website scenario has been tested. The Mac build remains ad-hoc signed and not notarized.

## New in v0.1.2

Choose **Piece style** under Play your way: Classic (the original vector pieces), Black & white linework, or Maple & walnut. Both new styles use the supplied transparent 6×2 sprite sheets directly, with centered per-piece display regions. The promotion chooser uses the selected style. Your choice is saved locally.

**Board style → Wooden board** uses the supplied board photograph. Its displayed background is rotated to put a light square at the upper-left, and the outer photo frame is cropped by the board display area. Legal-move hints, selected squares, last moves, coordinates and check highlighting remain separate overlays. The original Forest, Slate and Walnut themes remain available.

The supplied artwork has its own provenance; see `Licenses/USER_ARTWORK.md`. App code remains GPL licensed; this does not assign a license to artwork from an unspecified source.

## New in v0.1.1

- Checkmate now opens a clear game-over window showing who won, the reason and result, with Rematch, Review game and Export PGN actions. Resignations, stalemates and other draws use the same result flow. A persistent result remains in the game panel.
- **Take back** removes one half-move in local/review mode. Against a bot it returns to your previous turn, removing the bot's reply when needed. Taking back after checkmate reopens play.
- **Restore game** restores the latest local recovery slot after reopening. A new slot is written after moves, imports, results and takebacks. It does not transfer games from v0.1.0, which had no recovery data.
- **Copy FEN** copies the displayed board position. **Set FEN** validates a standard-chess position and starts against your chosen opponent. Custom-position rematches retain the starting FEN.
- Browsing history pauses an in-flight bot; stale replies cannot alter the viewed position. Return to the latest move and press **Resume bot** to continue after browsing or Stop.
- Terminal results are not overwritten by automatic-analysis status messages. Mate evaluations use clearer side-specific wording. New games/imports reset review progress.

## PGN and review

Open a PGN file or paste PGN text. Collections of up to 100 games are selectable. The review works on main lines. PGN comments are displayed; variations are not displayed or preserved in exported games. Import is limited to 8 MB, 3,000 half-moves per game and 10,000 main-line positions per collection. Invalid games are rejected with an explanation. PGN headers and loaded results are preserved. Playing a continuation replaces later moves after confirmation.

Navigate by clicking moves, using the transport buttons, or left/right arrows. **Analyse position** shows White-relative evaluation, search depth and the best line. Automatic analysis on navigation can be disabled. It also classifies the latest move when its label is not already available. **Review game** classifies every main-line move and fills a progress indicator; **Stop** cancels further review. A current search may finish before cancellation, bounded by its selected time and engine timeout.

Move labels compare adjacent White-relative Stockfish evaluations from the mover's perspective:

- Best: the move matches the pre-move principal variation.
- Forced: only one legal move exists.
- Excellent: less than 20 centipawns lost; Good: 20–49.
- Inaccuracy: 50–119; Mistake: 120–249; Blunder: 250 or more.

These are approximate search-dependent labels, not Chess.com's or Lichess's accuracy formula. Separate searches can disagree; deeper review can change a label. Mate scores are saturated at 100,000 centipawns for comparison and displayed as mate when available. No automatic “brilliant” claims are made. Export PGN includes completed move classifications and evaluation comments. Untouched source variations/NAGs are not retained.

The latest played or imported game is saved locally for **Restore game** after reopening. Recovery keeps the moves, headers and play setup, but not completed analysis labels. It is a single recovery slot, not a game library; **Save game** to keep a named entry in your library or **Export PGN** for a separate file. Engine paths and theme are saved locally. No games are uploaded. The web UI has a restrictive local content policy, no remote dependencies and no local HTTP server. The native bridge accepts local main-frame messages only.

## Other engines

**Add engine** opens a file picker and checks the UCI handshake. Select a trusted executable built for your Mac (not a source file/ZIP/Windows EXE). Third-party engines run with your user permissions. The engine's executable must carry any runtime or evaluation-network dependencies it needs. A failed engine reports an error; it cannot submit an illegal move to the board. Only standard chess is supported. No arbitrary UCI-options editor yet.

## Build

Install Apple's Command Line Tools and a Python 3.12 framework. The current packaging script uses Homebrew's Python framework at `/opt/homebrew/opt/python@3.12/Frameworks/Python.framework/Versions/3.12`; override `BB_PYTHON_FRAMEWORK` if needed. Put an Apple Silicon Stockfish binary at `engines/stockfish`. The release uses unmodified Homebrew Stockfish 19. Use `sh scripts/fetch-stockfish.sh` to download verified Stockfish 19 source and its NNUE network and compile the bundled engine. `python3 scripts/build.py` copies and relocates a minimal Python runtime, verifies its linked libraries, builds the Swift host and signs the app ad hoc. `python3 -m unittest discover -s Tests -v` runs the backend integration tests.

The UI is HTML/CSS/JavaScript in a native WKWebView; Swift hosts the window, file dialogs and JSON-line transport. The original Python worker uses bundled python-chess for legal moves/PGN and UCI transport. There is no listening network port.

## Distribution

This project is GPL-3.0-or-later. Keep LICENSE, third-party notices and matching sources with releases. `Licenses/` contains Python, python-chess, Stockfish and God Of Blunder notices. The source distribution includes vendored python-chess and God Of Blunder source, the Stockfish 19 source archive, its corresponding NNUE network, Homebrew build recipe and provenance. Python is distributed under its separate PSF license. Do not upload user games, caches or local engine paths to GitHub.
