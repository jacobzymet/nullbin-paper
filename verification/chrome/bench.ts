// Browser benchmark built from nullbin-server's real web/src code paths.
// Copy this directory to <nullbin-server copy>/bench/ before bundling.
import { loadSodium } from '../web/src/sodium.ts';
import { deriveKey, openPaste, preparePaste } from '../web/src/crypto.ts';
import { ByteReader } from '../web/src/format.ts';

const TARGET_BLOB = 104_891_246; // blob size of an exact 100 MiB padded stream
const MIB = 100;

function median(xs: number[]): number {
  const s = [...xs].sort((a, b) => a - b);
  return s[Math.floor(s.length / 2)]!;
}

async function run(): Promise<Record<string, unknown>> {
  const sodium = await loadSodium();
  const key = new Uint8Array(32).fill(7);
  const salt = new Uint8Array(16).fill(9);

  const argon: number[] = [];
  for (let i = 0; i < 6; i++) {
    const t = performance.now();
    deriveKey(sodium, key, 'correct horse battery', salt);
    if (i > 0) argon.push(performance.now() - t);
  }

  // Find the file size whose blob is exactly TARGET_BLOB (stream = 100 MiB).
  let size = 100 * 1024 * 1024 - 200;
  const source = new Blob([new Uint8Array(100 * 1024 * 1024).fill(0xab)]);
  const input = (n: number) => ({
    text: '', file: source.slice(0, n), filename: 'x.bin',
    mime: 'application/octet-stream', password: '', discussion: false,
  });
  for (;;) {
    const p = preparePaste(sodium, input(size));
    if (p.totalSize === TARGET_BLOB) break;
    if (p.totalSize > TARGET_BLOB) size -= 1; else size += 1;
  }

  const enc: number[] = [];
  const dec: number[] = [];
  let parts: Uint8Array[] = [];
  let fragmentKey = new Uint8Array(0);
  for (let i = 0; i < 6; i++) {
    const inp = input(size);
    const t = performance.now();
    const p = preparePaste(sodium, inp);
    const out: Uint8Array[] = [];
    let total = 0;
    for await (const c of p.chunks()) { out.push(c); total += c.length; }
    if (i > 0) enc.push(performance.now() - t);
    if (total !== TARGET_BLOB) throw new Error(`blob ${total}`);
    parts = out;
    fragmentKey = p.fragmentKey;
  }
  for (let i = 0; i < 6; i++) {
    const t = performance.now();
    const opened = await openPaste(sodium, new ByteReader(new Blob(parts as BlobPart[]).stream()), fragmentKey, async () => null);
    let got = 0;
    for await (const c of opened.file!) got += c.length;
    if (i > 0) dec.push(performance.now() - t);
    if (got !== size) throw new Error(`file ${got}`);
  }
  return {
    argon2idMs: median(argon),
    encMiBps: MIB / (median(enc) / 1000),
    decMiBps: MIB / (median(dec) / 1000),
    blob: TARGET_BLOB,
  };
}

(window as unknown as { benchResult: Promise<unknown> }).benchResult = run().catch((e) => ({ error: String(e) }));
