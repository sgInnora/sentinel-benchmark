# Sentinel Public Benchmark Report — 20261213T081028Z

- Generated: 2026-12-13T08:10:45.690321+00:00
- Protocol: HELDOUT_PROTOCOL_V2 (independent builder, no detector code visibility)

## Results

| Metric | Value | Wilson 95% CI |
|---|---|---|
| Generalization Recall | None | [0.0000, 0.0000] |
| False Positive Rate | None | [0.0000, 0.0000] |

## Methodology

- Held-out protocol v2: independent builder generates payloads; no detector code visibility;
  historical set intersection verified empty (program-verified).
- Wilson score interval (95%) reported for all rates; sample sizes disclosed.
- Reproduce: `make reproduce-benchmark`

## Steps

- build_benign_controls_v2: exit=0 (0.1s)
- eval_negative_controls_v2: exit=0 (7.1s)
- build_heldout_v9: exit=0 (0.0s)
- eval_expansion_v3: exit=0 (9.8s)
