# Verification log for `paper.tex`

This file records how each class of claim in the paper was checked, so a
reviewer can repeat the checks. Code references are to `nullbin-server`
commit `180413c` (the v0.6.1 release) and `nullbin-cli` commit
`99ed6e0`, the commits named in the paper's §1. All checks were made
in November 2026.

## 1. Arithmetic and analytical results

| Paper item | How checked | Result |
|---|---|---|
| Padmé size counts (371, 370, 512, 513), Eq. 5–6, Table 7, §9.1 figures | `verification/math/padme.py` | All values reproduce exactly |
| Figure 2 (exact worst-case envelope and framing floor) | `verification/math/figure2_envelope.py` generates the plotted coordinates and asserts the envelope bounds 20,000 random sizes | Plot data comes from this script |
| Table 8, Eq. 8, Figure 3 (Null Chat capacity) | `verification/math/room.py` | Every computed cell (54) reproduces exactly |
| Table 4 exhaustion floors | Arithmetic from constants in `internal/server/server.go`, `internal/storage/quota.go`, `internal/rooms/rooms.go`. 10 GiB / (32 KiB + 67 B `MinBlobSize`) = 327,011 pastes, which at 20/min is 272.5 h; 10^5 / 20/min = 83.3 h | Matches |
| Table 2 minimum sizes | Sum of field sizes in `web/src/format.ts`, `comments.ts`, `room-crypto.ts` | Matches |

## 2. Claims about the code

Every constant, limit, mechanism and file or function name in §§2–8 and
Tables 1–6 was traced to source with `grep` and reading in the two repos. In
particular:

- **Crypto constants:** KDF contexts, Argon2id parameters (`OPSLIMIT/MEMLIMIT_MODERATE`), the password generator (56-character alphabet, 20 characters), link grammars (`web/src/link.ts`), AAD and domain strings (`room-crypto.ts`, `comments.ts`), and the join-proof construction.
- **Server limits:** every row of Table 4, the token hashing (`TokenMatches`, SHA-256, constant-time), the limiter refund and fail-closed behavior, `fairBudget`'s /48 grouping, `bandwidthWriter` wrapping `minRateWriter`, and `roomLimited`.
- **Corrections made while verifying the paper:**
  - Panic logging includes a stack trace.
  - Burn locks are per-paste, not striped.
  - The no-clobber commit holds only on POSIX; Windows uses `os.Rename`.
  - Update rollback is automatic, not atomic.
  - CORS is enforced by the Go API, not Caddy.
  - `X-Forwarded-For` is trusted only from Caddy's pinned IP.
  - `openRegular` is check-then-open.
- **Client hardening (Table 5):** browser items (`page-lifetime.ts`, `room.ts`, `index.html`, `api.ts`, CSP in `middleware.go`, filename CSS in `app.css`) and CLI items (`internal/tty`, `internal/fsutil`, `internal/procsec`, `client/*.go`).
- **Build and deploy (§7):** `Dockerfile`, `deploy/compose*.yaml`, `deploy/Caddyfile*`, `deploy/nullbin` (`check_config`, ancestry check, gitsign pinning, rollback), the systemd unit and timer, `web/build.mjs` guard rails, and the CLI `release.yml`.
- **Hardening table (Table 6):** each resolution was traced to the code at `180413c` (`deploy/nullbin`, `fairBudget`, `roomLimited`/`roomStrangers`/`roomJoins`, `idLock`, the `diskWrites` and `chunkCommits` gates, `isProgramFile` in `files.ts`, `assets.VerifySources`) and to its regression tests.
- **Browser memory (Table 5, R11):** wording matches `THREAT_MODEL.md` R11: app-owned byte arrays are zeroed on page departure; frame buffers, metadata and libsodium working memory are not.
- **ProVerif scope and abstractions:** checked against `proverif/*.pv`, `room.pvl` and `ROOM_PROTOCOL.md` §10.
- **Lines of code:** `wc -l` over non-test `.go` and `.ts` files.
- **`readBoundedLine` buffer retention (R5 bullet):** demonstrated with a program that mirrors its `append` pattern. For a 130-byte input, the first 128 bytes remain in the abandoned backing array after the result is zeroed.

## 3. Measurements (Table 10, §9.3)

All measurements were taken on 2026-11-29 on the machine described in §9.3,
with the toolchain the server pins (Go 1.27.4 via `GOTOOLCHAIN=go1.27.4`,
Node 26.13.1 from the official nodejs.org zip, checked against
`SHASUMS256.txt`) and Chrome 157.0.8103.79. They ran against `git archive`
copies of `nullbin-server` `180413c` and `nullbin-cli` `99ed6e0` in a scratch
directory; the repositories themselves were not touched. The frontend bundles
built with Node 26.13.1 are byte-identical to those built with Node 24.20.0.

To repeat them, first create clean source copies at the exact commits used
for the measurements. The benchmark harnesses do not modify the cloned
repositories:

```sh
git clone https://github.com/Nulliance/nullbin-server.git /tmp/nullbin-server-repo
git clone https://github.com/Nulliance/nullbin-cli.git /tmp/nullbin-cli-repo
mkdir -p /tmp/nullbin-server /tmp/nullbin-cli
git -C /tmp/nullbin-server-repo archive 180413c9d482f3a0322947f6b2058ba0cdd59f2b | tar -x -C /tmp/nullbin-server
git -C /tmp/nullbin-cli-repo archive 99ed6e0b38e2db1007956d5c6b04422574ac4ff8 | tar -x -C /tmp/nullbin-cli
(cd /tmp/nullbin-server && npm ci --ignore-scripts && npm run build)
docker build -f verification/proverif.Dockerfile -t nullbin-proverif:2.05 .
```

Then run the measurements from this repository:

```sh
sh verification/run-crypto-bench.sh /tmp/nullbin-server /tmp/nullbin-cli 20
sh verification/run-other-measurements.sh /tmp/nullbin-server /tmp/nullbin-cli
python -I verification/summarize_bench.py
```

Recorded output is in `verification/results/` (`cli.txt`, `chrome.jsonl`,
`artifacts.txt`, `proverif.txt`, `fuzz.txt`, `room-fuzz.txt`, and
`environment.txt`). `proverif.txt` records each model's query count and elapsed
time. A rerun of `run-other-measurements.sh` also saves each model's complete
stdout/stderr in `verification/results/proverif/{outsider,member,password,split}.log`.

- **CLI crypto:** `verification/cli/paperbench_test.go`, placed in `client/` of a copy of `nullbin-cli` and run with `PAPER_BENCH=1 go test -run TestPaperDecryptBench -count=1 -v ./client`, twenty times. It measures Argon2id, encryption, and direct and `stallReader` decryption, plus heap allocation.
- **Chrome crypto:** `verification/chrome/bench.ts`, bundled with the server repo's esbuild (`node_modules/.bin/esbuild bench.ts --bundle --format=iife --outfile=bench.js`) and run with `node run.mjs N` for twenty page loads in total. It uses the server repo's `playwright-core` and the installed Chrome 157.
- **Binaries:** `CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -trimpath -buildvcs=false -ldflags="-s -w -buildid="`, plus `-tags=api` for the API-only build. Assets were measured from `internal/assets/dist` with GNU `gzip -9`.
- **ProVerif:** build the supplied image with `docker build -f verification/proverif.Dockerfile -t nullbin-proverif:2.05 .`; `run-other-measurements.sh` runs all four models and saves their full logs. All 35 recorded results match Table 3.
- **Fuzzing:** each Go fuzzer was run for 20 s with `-parallel=16` from a `git archive` copy. The rates in Table 10 are total execs divided by elapsed time from each line of `fuzz.txt` (e.g., 387,817 / 21 s ≈ 18.5k/s for `FuzzHandler`); the `(N/sec)` figure Go prints on that line is the rate over the last few seconds only and can read 0 at the end of a run. `room-fuzz.test.ts` was run with `NB_ROOM_FUZZ_ROUNDS=100 NB_ROOM_FUZZ_STATS=1`; its 3,083 records/s is the sum of `records` over the 200 hostile-room tab lines in `room-fuzz.txt` (21,830) divided by the hostile test's 7.08 s.

Table 10 reports the median of twenty runs per runtime with min–max ranges
(`summarize_bench.py`). The paper calls the cross-runtime ratios indicative,
because timings on this laptop vary widely: CLI Argon2id medians ranged from
429 to 732 ms, and the CLI and Chrome Argon2id ranges overlap.

## 4. External sources

| Claim | Primary source checked |
|---|---|
| Bibliography entries [1]–[5], [11], [18], [21]–[25] | Publisher, IETF, ePrint, OpenAlex or DOI records (authors, venue, year, pages) |
| Bibliography entries [6]–[10] (RFC 9106, RFC 7748, RFC 8032, XChaCha draft-03, Albertini et al.) | rfc-editor.org RFC pages; IETF Datatracker (draft-03 dated 2020-01-10, status Expired, not an RFC); USENIX Security '22 presentation page BibTeX (pp. 3291–3308) |
| PrivateBin: no accounts; filesystem default, optional database; zlib before AES-GCM, no padding | PrivateBin `README.md`, `cfg/conf.sample.php`, and the wiki "Encryption format" page |
| Send needs Redis for metadata | `mozilla/send` `server/storage/index.js` and `server/storage/redis.js` |
| ffsend encrypts on the client | ffsend `README.md` |
| Signal pads to 80 B buckets (buffer is one byte short, `0x80` terminator) before one-to-one and group encryption | Signal-Android `PushTransportDetails.java` @ `2dd5703` (`PADDING_BLOCK_SIZE = 80`, `getPaddedMessageLength(n+1) - 1`), `EnvelopeContent.java`, `SignalServiceCipher.java`; Signal-Desktop `ts/textsecure/OutgoingMessage.preload.ts` @ `01e5971` (`padMessage`) |
| Megolm: AES-256-CBC with PKCS#7; "partial" forward secrecy | spec.matrix.org Megolm page (latest) |
| Matrix formal analysis covers the cryptographic core; state sharing conflicts with forward secrecy and post-compromise security | ePrint 2023/1300 abstract |
| Synapse uses SQLite or PostgreSQL | Synapse "Using Postgres" documentation |
| Firefox Send discontinued September 2020 | Mozilla support and blog pages |
| Trusted Types status and editor | w3.org/TR/trusted-types |
| Nulliance logo (`nulliance-logo.pdf`) | The `brand-mark` SVG embedded in nulliance.com's homepage, rendered to a vector PDF with headless Chrome (one path, black fill) |
| All bibliography URLs | Each returns HTTP 200; the `os#Root` anchor exists |

## 5. Known limitations (stated in the paper)

- Go fuzz rates depend on corpus state and run length, so they are order-of-magnitude figures.
- Chrome decryption reads from an in-memory `Blob.stream()`, not the network.
- The ProVerif results are about the models, not the TypeScript code.
- `split.pv`'s detection query (`Followed ==> h1 = h2 || Split`) is checked on the `Follow` process, which emits `Split` itself whenever the hashes differ, so it holds largely by construction. The stateful `Read` process has no detection query (the model's comments note that one does not terminate). The paper's Table 3 row and §4.3 say so; detection across readers and through receipts rests on the unit tests and `room-fuzz.test.ts`.
- `room-fuzz.test.ts` does not assert that honest members never appear in any warning: a reordering server can raise "out of order" about anyone, and a receipt conflict names both parties. The paper states both exceptions.
- `verification/proverif.Dockerfile` is not built in this repository's CI; its base image is digest-pinned, but its apt and opam installs are not version-locked.
- ProVerif was not part of CI at the pinned server commit (`180413c`). Server commit `fd65433` later added a CI job that runs all four models and checks all 35 results; `27a64db` then refreshed the apt package index before installing ProVerif's GTK dependency. The current server CI includes this job.

## 6. Code issues present at the pinned commits

Both are also stated in the paper (Table 5 and the R5/R8/R21 bullet).

- `nullbin-cli` `internal/fsutil.SaveVerifiedStream` on Windows: the commit is a destination check followed by `os.Rename`, so it can overwrite a file created in between.
- `nullbin-cli` `readBoundedLine` grows its buffer with `append`, leaving unzeroed copies of passwords longer than 128 bytes.
