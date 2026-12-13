# Sentinel Public Benchmark Report — 20261213T211412Z

- Generated: 2026-12-13T21:20:51.307235+00:00
- Protocol: HELDOUT_PROTOCOL_V2 (independent builder, no detector code visibility)

## Results

| Metric | Value | Wilson 95% CI |
|---|---|---|
| Generalization Recall | 0.9167 | [0.8441, 0.9572] |
| False Positive Rate | 0.0 | [0.0000, 0.0385] |

## Methodology

- Held-out protocol v2: independent builder generates payloads; no detector code visibility;
  historical set intersection verified empty (program-verified).
- Wilson score interval (95%) reported for all rates; sample sizes disclosed.
- Reproduce: `make reproduce-benchmark`

## Steps

- build_benign_controls_v2: exit=0 (0.2s)
- eval_negative_controls_v2: exit=0 (13.2s)
- build_heldout_v9: exit=0 (0.0s)
- eval_heldout_v9_final: exit=0 (385.2s)