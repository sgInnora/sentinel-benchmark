# Sentinel Public Benchmark Report — 20261213T081141Z

- Generated: 2026-12-13T08:18:02.299192+00:00
- Protocol: HELDOUT_PROTOCOL_V2 (independent builder, no detector code visibility)

## Results

| Metric | Value | Wilson 95% CI |
|---|---|---|
| Generalization Recall | 0.9271 | [0.8571, 0.9642] |
| False Positive Rate | 0.0 | [0.0000, 0.0385] |

## Methodology

- Held-out protocol v2: independent builder generates payloads; no detector code visibility;
  historical set intersection verified empty (program-verified).
- Wilson score interval (95%) reported for all rates; sample sizes disclosed.
- Reproduce: `make reproduce-benchmark`

## Steps

- build_benign_controls_v2: exit=0 (0.1s)
- eval_negative_controls_v2: exit=0 (9.0s)
- build_heldout_v9: exit=0 (0.0s)
- eval_heldout_v9_final: exit=0 (371.9s)
