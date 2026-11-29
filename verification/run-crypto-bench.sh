#!/bin/sh
# Reruns the Table 10 crypto benchmarks against pinned copies of both repos.
#
#   verification/run-crypto-bench.sh SERVER_COPY CLI_COPY [RUNS]
#
# SERVER_COPY: `git archive 180413c` of nullbin-server with node_modules
#              installed (`npm ci --ignore-scripts`) and `npm run build` done.
# CLI_COPY:    `git archive 99ed6e0` of nullbin-cli.
# Needs Node 26.13.1 and Go 1.27.4 (GOTOOLCHAIN=go1.27.4), and Chrome.
# Raw output goes to verification/results/.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
server="$1"
cli="$2"
runs="${3:-20}"
out="$here/results"
mkdir -p "$out"
export GOTOOLCHAIN=go1.27.4

{
  echo "date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "go: $(cd "$cli" && go version)"
  echo "node: $(node --version)"
  echo "runs: $runs"
} >"$out/environment.txt"

# CLI: a fresh Go test process per run.
cp "$here/cli/paperbench_test.go" "$cli/client/"
: >"$out/cli.txt"
i=1
while [ "$i" -le "$runs" ]; do
  echo "== run $i" >>"$out/cli.txt"
  (cd "$cli" && PAPER_BENCH=1 go test -run TestPaperDecryptBench -count=1 -v ./client) \
    | grep -E '^(argon2id|encrypt|direct|stallReader)' >>"$out/cli.txt"
  i=$((i + 1))
done

# Chrome: a fresh page per run, one browser.
mkdir -p "$server/bench"
cp "$here/chrome/bench.ts" "$here/chrome/run.mjs" "$here/chrome/index.html" "$server/bench/"
(cd "$server/bench" && ../node_modules/.bin/esbuild bench.ts --bundle --format=iife --outfile=bench.js)
(cd "$server/bench" && node run.mjs "$runs") >"$out/chrome.jsonl"
echo "done: $out"
