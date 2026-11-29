#!/bin/sh
# Reruns the non-crypto rows of Table 10 against pinned copies of both repos
# (see run-crypto-bench.sh for how the copies are made). Needs Go 1.27.4,
# Node 26.13.1, GNU gzip, and Docker with a ProVerif 2.05 image (PROVERIF_IMAGE,
# default nullbin-proverif:2.05: ocaml/opam + `opam install proverif.2.05`).
#
#   docker build -f verification/proverif.Dockerfile -t nullbin-proverif:2.05 .
#   verification/run-other-measurements.sh SERVER_COPY CLI_COPY
# Full ProVerif stdout/stderr is saved under results/proverif/.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
server="$1"
cli="$2"
out="$here/results"
image="${PROVERIF_IMAGE:-nullbin-proverif:2.05}"
mkdir -p "$out/proverif"
export GOTOOLCHAIN=go1.27.4
bin="$(mktemp -d)"
trap 'rm -rf "$bin"' EXIT

# Binaries (stripped, linux/amd64) and gzip -9 sizes of the frontend.
{
  build() {
    (cd "$1" && CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -trimpath -buildvcs=false \
      -ldflags="-s -w -buildid=" $3 -o "$bin/$2" "$4")
    echo "$2 $(wc -c <"$bin/$2") B"
  }
  build "$server" nullbin-api "-tags=api" ./cmd/nullbin
  build "$server" nullbin-combined "" ./cmd/nullbin
  build "$cli" nullbin-cli "" ./cmd/nullbin-cli
  for f in app.js app.css index.html; do
    p="$server/internal/assets/dist/$f"
    echo "$f $(wc -c <"$p") B, gzip -9 $(gzip -9 -c "$p" | wc -c) B"
  done
} >"$out/artifacts.txt"

# ProVerif wall time per model, including container start-up.
mount="$(cd "$server" && pwd -W 2>/dev/null || pwd)"
: >"$out/proverif.txt"
for m in outsider member password split; do
  lib="-lib proverif/room"
  [ "$m" = split ] && lib=""
  start=$(date +%s.%N)
  if ! MSYS_NO_PATHCONV=1 docker run --rm -v "$mount/proverif:/w/proverif:ro" -w /w "$image" \
    $lib "proverif/$m.pv" >"$out/proverif/$m.log" 2>&1; then
    cat "$out/proverif/$m.log"
    exit 1
  fi
  end=$(date +%s.%N)
  echo "$m $(grep -c '^RESULT' "$out/proverif/$m.log") queries $(awk "BEGIN { printf \"%.1f\", $end - $start }") s" >>"$out/proverif.txt"
done

# Go fuzzers: 20 s each from the seed corpus, 16 workers, cache cleared first.
: >"$out/fuzz.txt"
fuzz() {
  (cd "$1" && go clean -fuzzcache &&
    go test -run='^$' -fuzz="^$2\$" -fuzztime=20s -parallel=16 "$3" 2>&1) |
    grep -E 'fuzz: elapsed' | tail -1 | sed "s/^/$2 /" >>"$out/fuzz.txt"
}
fuzz "$server" FuzzHandler ./internal/server
fuzz "$server" FuzzClientIP ./internal/server
fuzz "$server" FuzzParseChunkIndex ./internal/server
fuzz "$server" FuzzValidID ./internal/storage
fuzz "$cli" FuzzParseLink ./link
fuzz "$cli" FuzzParsePrefix ./format
fuzz "$cli" FuzzDecodeBlob ./format
fuzz "$cli" FuzzSanitizeFilename ./format

# Null Chat malicious-server fuzzer, 100 rooms.
(cd "$server" && NB_ROOM_FUZZ_ROUNDS=100 NB_ROOM_FUZZ_STATS=1 \
  node --test web/test/room-fuzz.test.ts) >"$out/room-fuzz.txt" 2>&1
echo "done: $out"
