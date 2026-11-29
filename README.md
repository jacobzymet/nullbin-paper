# Nullbin: Ephemeral Encrypted Sharing and Bounded Group Messaging with a Small Trusted Base

Technical report by Jacob Zymet, November 2026. **[Read the PDF](paper.pdf).**

Nullbin is a self-hostable system that combines expiring end-to-end encrypted
text and file sharing (Paste) with memory-only, forward-secret group chat for
2–20 people (Null Chat). This report describes its design, threat model,
protocols, server and client hardening, and build and deployment pipeline, and
reports ProVerif models of the chat protocol's core, fuzzing results, and
performance measurements. Project page:
[nulliance.com/work/nullbin](https://nulliance.com/work/nullbin/).

This is a technical report written by the system's developer. It has not been
peer reviewed, and Nullbin has not yet had an independent security audit.

The implementation is in [nullbin-server](https://github.com/Nulliance/nullbin-server)
and [nullbin-cli](https://github.com/Nulliance/nullbin-cli). The report
describes `nullbin-server` v0.6.1 (commit `180413c`) and `nullbin-cli` commit
`99ed6e0`.

## Contents

| Path | What it is |
|---|---|
| [`paper.pdf`](paper.pdf) | The report |
| [`paper.tex`](paper.tex) | LaTeX source |
| [`VERIFICATION.md`](VERIFICATION.md) | How every claim, number, and reference in the report was checked, how to reproduce the measurements, and known limitations |
| [`verification/math/`](verification/math/) | Scripts that recompute the Padmé sizes, Figure 2, and the Null Chat capacity table |
| [`verification/cli/`](verification/cli/), [`verification/chrome/`](verification/chrome/) | Crypto benchmark harnesses for the CLI and the browser |
| [`verification/run-*.sh`](verification/), [`summarize_bench.py`](verification/summarize_bench.py) | Scripts that rerun the measurements and summarize them into Table 10 |
| [`verification/proverif.Dockerfile`](verification/proverif.Dockerfile) | Image for running the ProVerif models |
| [`verification/results/`](verification/results/) | Recorded output of the measurements reported in the paper |

## Build the PDF

On Debian or Ubuntu:

```sh
sudo apt-get install -y latexmk texlive-latex-base texlive-latex-recommended \
  texlive-latex-extra texlive-pictures texlive-fonts-recommended lmodern
latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error paper.tex
```

GitHub Actions rebuilds `paper.pdf` whenever `paper.tex` or the logo changes.

## Reproduce the results

The arithmetic checks need only Python 3:

```sh
python3 verification/math/padme.py
python3 verification/math/room.py
python3 verification/math/figure2_envelope.py
```

The measurements need Go 1.27.4, Node 26.13.1, Chrome, Docker, and Python 3.
[`VERIFICATION.md` §3](VERIFICATION.md#3-measurements-table-10-93) gives the
exact steps: check out the pinned server and CLI commits, build the ProVerif
image, then run `run-crypto-bench.sh`, `run-other-measurements.sh`, and
`summarize_bench.py`.

## License

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), except for the
Nulliance name and logo and third-party material identified in the report.
See [LICENSE](LICENSE).

## Citation

Use [CITATION.cff](CITATION.cff) (GitHub's "Cite this repository" button reads
it). To cite a specific claim or result, cite the report's section, table, or
equation.
