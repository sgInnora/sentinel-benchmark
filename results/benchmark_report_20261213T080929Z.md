# Sentinel Public Benchmark Report — 20261213T080929Z

- Generated: 2026-12-13T08:09:49.245669+00:00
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

- build_benign_controls_v2: exit=0 (0.4s)
- eval_negative_controls_v2: exit=0 (12.8s)
- build_heldout_v9: exit=1 (0.2s)
- eval_expansion_v3: exit=0 (6.2s)
