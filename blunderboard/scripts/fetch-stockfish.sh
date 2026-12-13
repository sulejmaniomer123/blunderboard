#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
mkdir -p "$ROOT/third_party"
curl -fL https://github.com/official-stockfish/Stockfish/archive/refs/tags/sf_19.tar.gz -o "$ROOT/third_party/stockfish-19-source.tar.gz"
curl -fL https://tests.stockfishchess.org/api/nn/nn-1a298aa575a0.nnue -o "$ROOT/third_party/nn-1a298aa575a0.nnue"
(cd "$ROOT/third_party" && printf '%s\n' '519b653d0d1ffb96531d982ccbe5c6a19425e8388e0e3c2f70f34b424ab32d76  stockfish-19-source.tar.gz' '1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2  nn-1a298aa575a0.nnue' | shasum -a 256 -c -)
mkdir -p "$ROOT/.build-stockfish"
tar -xzf "$ROOT/third_party/stockfish-19-source.tar.gz" -C "$ROOT/.build-stockfish"
cp "$ROOT/third_party/nn-1a298aa575a0.nnue" "$ROOT/.build-stockfish/Stockfish-sf_19/src/"
make -C "$ROOT/.build-stockfish/Stockfish-sf_19/src" -j2 build ARCH=apple-silicon
cp "$ROOT/.build-stockfish/Stockfish-sf_19/src/stockfish" "$ROOT/engines/stockfish"
