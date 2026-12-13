# Innora-Sentinel Public Benchmark

Detection generalization & false positive control benchmark for [Innora-Sentinel](https://github.com/sgInnora/sentinel-action) — an AI-driven security analysis platform covering APK/ELF/PE/Mach-O and firmware formats.

## Headline Results

| Metric | Value | Wilson 95% CI | n |
|---|---|---|---|
| **Semantic recall** (held-out blind) | **0.9479** | [0.8838, 0.9776] | 96 |
| **FP rate** (benign controls) | **0.0** | [0.0, 0.0388] | 96 |

> Baseline: git commit `1a312e39b0` (v9 final adjudication). Three-run reproduction variance: 0.9271 → 0.8958 → 0.9167 (all within each other's Wilson CI — natural LLM-judgment variance, honestly disclosed).

## Quick Start

```bash
git clone https://github.com/sgInnora/sentinel-benchmark.git
cd sentinel-benchmark
make reproduce-benchmark
```

Or run the orchestrator directly:

```bash
python3 reproduce_benchmark.py
```

## Contents

- [`WHITEPAPER.md`](WHITEPAPER.md) — Full methodology + results + reproduction guide
- [`DATASETS.md`](DATASETS.md) — Dataset documentation (held-out v9 + benign controls v2)
- [`datasets/`](datasets/) — Packaged dataset zips (heldout_v9, benign_controls_v2, expansion_v3)
- [`reproduce_benchmark.py`](reproduce_benchmark.py) — One-command reproduction orchestrator
- [`results/`](results/) — Benchmark run reports (JSON + Markdown)

## Methodology Highlights

- **Held-out protocol (HELDOUT_PROTOCOL_V2)**: independently-built blind test sets, frozen after construction, generational isolation (empty intersection verified), preregistered pass criteria
- **Wilson score 95% CI**: all rates reported with accurate CIs (not naive Wald)
- **Full sample-size disclosure**: every metric reports its n
- **Honest limitations disclosure**: LLM gateway prerequisite for the semantic channel; pattern channel is deterministic and serves as stability reference

## Blog

- [How to Benchmark an AI Security Scanner Without Fooling Yourself](blog/2026-12-13-benchmark-methodology.md) — methodology deep-dive: held-out protocols, Wilson intervals, FP control, and anti-Goodharting

## License

AGPL-3.0 (same as Innora-Sentinel). Datasets are released for benchmark reproduction purposes.
