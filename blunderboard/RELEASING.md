# Releasing on GitHub

1. Create a GitHub repository named `blunderboard` and add this source folder. Keep the GPL license and `Licenses/` folder. `.gitignore` excludes build products, user PGNs, engine binaries and NNUE blobs; keep them out of Git history.
2. Build or use the supplied app ZIP. The prebuilt release requires Apple Silicon and macOS 26 or later and is not notarized.
3. Create a release such as `v1.0.0`. Upload **Blunderboard v1.0.0 Mac App.zip**, **Blunderboard v1.0.0 Complete Source.zip**, and **Blunderboard v1.0.0 SHA256.txt** as release attachments. GitHub's automatic source ZIP alone does not contain the ignored NNUE network; attach the complete source package alongside the app to provide matching engine sources and its build inputs.
4. Link the app asset and complete source asset from your README. Describe local two-player mode clearly; there is no internet multiplayer. Do not call move labels official accuracy ratings.

The complete source archive includes the original app/worker, vendored python-chess, God Of Blunder source, Stockfish 19 source archive, matching NNUE network, license notices and build scripts. No user games or personal engine paths are included.

For a clean rebuild, install Xcode Command Line Tools and Python 3.12, run `sh scripts/fetch-stockfish.sh`, then `python3 scripts/build.py`. Bundled-runtime deployment minimum depends on the Python build you use; this release is macOS 26. Keep Stockfish source/network hashes pinned if you change the engine version.

Ad-hoc signing is suitable for local testing. Broader distribution may show macOS security prompts; a Developer ID signature/notarization is a separate release step.
