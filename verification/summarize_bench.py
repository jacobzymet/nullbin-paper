"""Summarizes verification/results/{cli.txt,chrome.jsonl} into the Table 10 crypto rows.

Each run is already a median of five; this prints the median of the runs
with the min-max range, as Table 10 reports them, plus the ratios and the
CLI Argon2id interquartile range quoted in Section 9.3.

    python -I verification/summarize_bench.py
"""
import json
import pathlib
import re
import statistics

RESULTS = pathlib.Path(__file__).resolve().parent / "results"


def cli_runs():
    runs, cur = [], None
    for line in (RESULTS / "cli.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("== run"):
            cur = {}
            runs.append(cur)
            continue
        if m := re.match(r"argon2id: ([\d.]+) ms", line):
            cur["argon"] = float(m[1])
        elif m := re.match(r"encrypt: ([\d.]+) MiB/s.*blob (\d+) B", line):
            cur["enc"], cur["blob"] = float(m[1]), int(m[2])
        elif m := re.match(r"(direct|stallReader): ([\d.]+) MiB/s, ([\d.]+) MiB allocated", line):
            cur[m[1]], cur[m[1] + "_alloc"] = float(m[2]), float(m[3])
    return runs


def chrome_runs():
    lines = (RESULTS / "chrome.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(l) for l in lines if l.strip()]


def stat(xs):
    return statistics.median(xs), min(xs), max(xs)


def show(label, xs, unit, fmt="{:.1f}"):
    med, lo, hi = stat(xs)
    print(f"{label:34s} {fmt.format(med)} {unit} [{lo:.0f}-{hi:.0f}]  (n={len(xs)})")
    return med, lo, hi


cli, chrome = cli_runs(), chrome_runs()
print("Chrome:", sorted({r["chrome"] for r in chrome}))
print("blobs:", sorted({r["blob"] for r in cli} | {r["blob"] for r in chrome}))
a_cli = show("Argon2id CLI", [r["argon"] for r in cli], "ms")
a_chr = show("Argon2id Chrome", [r["argon2idMs"] for r in chrome], "ms")
e_cli = show("enc CLI", [r["enc"] for r in cli], "MiB/s")
e_chr = show("enc Chrome", [r["encMiBps"] for r in chrome], "MiB/s")
d_cli = show("dec CLI direct", [r["direct"] for r in cli], "MiB/s")
d_st = show("dec CLI stallReader", [r["stallReader"] for r in cli], "MiB/s")
d_chr = show("dec Chrome", [r["decMiBps"] for r in chrome], "MiB/s")

q = statistics.quantiles([r["argon"] for r in cli], n=4, method="inclusive")
print(f"CLI Argon2id IQR: {q[0]:.0f}-{q[2]:.0f} ms")
print(f"Argon2id Chrome/CLI: {a_chr[0] / a_cli[0]:.2f}x "
      f"({a_chr[1] / a_cli[2]:.2f}-{a_chr[2] / a_cli[1]:.2f}x from range endpoints)")
print(f"enc CLI/Chrome: {e_cli[0] / e_chr[0]:.2f}x "
      f"({e_cli[1] / e_chr[2]:.2f}-{e_cli[2] / e_chr[1]:.2f}x)")
for k in ("direct_alloc", "stallReader_alloc"):
    print(f"{k}: {sorted({r[k] for r in cli})} MiB")
print(f"stallReader vs direct: {100 * (1 - d_st[0] / d_cli[0]):.1f}% lower; "
      f"{d_st[1] / 16:.1f}-{d_st[2] / 16:.1f}x the 16 MiB/s cap")
