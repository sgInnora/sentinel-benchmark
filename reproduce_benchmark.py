#!/usr/bin/env python3
"""公开可复现 benchmark 编排器（C1，top1 产品层强化）。

编排现有 held-out 协议资产，产出公开 benchmark 报告（JSON + Markdown）：
  1. benign controls 构建（build_benign_controls_v2.py）
  2. 负控评估（eval_negative_controls_v2.py）→ FP 率 + Wilson CI
  3. held-out v9 构建（build_heldout_v9.py）
  4. 泛化评估（eval_expansion_v3.py）→ recall + Wilson CI
  5. 聚合报告（benchmarks/public/results/benchmark_report_<stamp>.json/.md）

统计口径（如实披露，防 Goodhart）：
  - Wilson 95% CI（scorecard.json 同口径）
  - 样本量 n 与评估集版本
  - held-out 协议（HELDOUT_PROTOCOL_V2：独立构建方、无检测器代码可见性、与历史集交集=∅）

用法：python benchmarks/public/reproduce_benchmark.py [--quick]
  --quick: 跳过 held-out 构建（复用已有产物，仅重跑评估）
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import UTC, datetime, timezone
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "scripts/loop"
OUT_DIR = REPO / "benchmarks/public/results"


def run_step(name: str, cmd: list[str], timeout: int = 600) -> dict:
    """执行一个 benchmark 步骤，返回结构化结果。"""
    print(f"[benchmark] step: {name}")
    print(f"[benchmark] cmd: {' '.join(cmd)}")
    t0 = time.time()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=str(REPO))
        elapsed = round(time.time() - t0, 1)
        result = {
            "step": name,
            "cmd": " ".join(cmd),
            "exit_code": proc.returncode,
            "elapsed_s": elapsed,
            "stdout_tail": proc.stdout[-2000:] if proc.stdout else "",
            "stderr_tail": proc.stderr[-500:] if proc.stderr else "",
        }
        status = "PASS" if proc.returncode == 0 else "FAIL"
        print(f"[benchmark] {name}: {status} ({elapsed}s, exit={proc.returncode})")
        return result
    except subprocess.TimeoutExpired:
        elapsed = round(time.time() - t0, 1)
        print(f"[benchmark] {name}: TIMEOUT ({elapsed}s)")
        return {
            "step": name,
            "cmd": " ".join(cmd),
            "exit_code": -1,
            "elapsed_s": elapsed,
            "stdout_tail": "",
            "stderr_tail": f"timeout after {timeout}s",
        }


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval（95%）。"""
    if n == 0:
        return 0.0, 0.0
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / denom
    return max(0.0, center - margin), min(1.0, center + margin)


def parse_eval_output(stdout: str) -> dict:
    """从评估脚本 stdout 解析 hit/total 指标（兼容中英文格式 + JSON 行）。"""
    import re

    metrics = {}
    # JSON 行格式（eval_expansion_v3）: {"samples": 8, "hits": 7, ...}
    for line in stdout.strip().splitlines():
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                d = json.loads(line)
                if "hits" in d:
                    metrics["hits"] = int(d["hits"])
                    metrics["total"] = int(d.get("expected_total", d.get("samples", 0)))
                    if "generalization_recall" in d:
                        metrics["recall"] = float(d["generalization_recall"])
                    return metrics
            except json.JSONDecodeError:
                pass
    # 中文格式（eval_negative_controls_v2）: 负控 v2: FP=0/96（rate 0.0000...）
    m = re.search(r"FP[=:\s]+(\d+)\s*/\s*(\d+)", stdout)
    if m:
        metrics["fp"] = int(m.group(1))
        metrics["fp_total"] = int(m.group(2))
    m = re.search(r"rate[=:\s]+([\d.]+)", stdout)
    if m:
        metrics["fp_rate"] = float(m.group(1))
    # 英文格式: recall: 0.948 (91/96)
    m = re.search(r"recall[:\s]+([\d.]+)\s*\((\d+)\s*/\s*(\d+)\)", stdout, re.IGNORECASE)
    if m:
        metrics["recall"] = float(m.group(1))
        metrics["hits"] = int(m.group(2))
        metrics["total"] = int(m.group(3))
    return metrics


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="跳过 held-out 构建（复用已有产物）")
    args = parser.parse_args()

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    py = sys.executable
    steps: list[dict] = []

    # Step 1: benign controls 构建
    if not args.quick:
        steps.append(
            run_step(
                "build_benign_controls_v2",
                [py, str(SCRIPTS / "build_benign_controls_v2.py")],
            )
        )

    # Step 2: 负控评估（FP 率）
    steps.append(
        run_step(
            "eval_negative_controls_v2",
            [py, str(SCRIPTS / "eval_negative_controls_v2.py")],
        )
    )

    # Step 3: held-out v9 构建（若冻结产物已存在则跳过——held-out 集必须保持冻结，
    # 重新生成会违反 HELDOUT_PROTOCOL_V2 的集稳定性要求）
    heldout_frozen = REPO / "tests/fixtures/fp_ground_truth/heldout_v9/ground_truth.json"
    if args.quick or heldout_frozen.exists():
        steps.append(
            {
                "step": "build_heldout_v9",
                "cmd": "(skipped: frozen artifact exists)",
                "exit_code": 0,
                "elapsed_s": 0.0,
                "stdout_tail": f"frozen artifact present: {heldout_frozen} ({len(list(heldout_frozen.parent.glob('w_*.apk')))} APKs)",
                "stderr_tail": "",
                "note": "held-out set stays FROZEN per HELDOUT_PROTOCOL_V2 (set stability); regeneration would violate protocol",
            }
        )
    else:
        steps.append(
            run_step(
                "build_heldout_v9",
                [py, str(SCRIPTS / "build_heldout_v9.py")],
                timeout=900,
            )
        )

    # Step 4: 泛化评估（v9 held-out 盲测终判——语义+模式双通道，96 样本）
    # --output 重定向到临时路径：防覆写 .planning 下的历史终判记录（数据完整性，RE001 根因修复）
    v9_out_tmp = OUT_DIR / f".v9_verdict_tmp_{stamp}.json"
    steps.append(
        run_step(
            "eval_heldout_v9_final",
            [py, str(SCRIPTS / "eval_heldout_v9_final.py"), "--output", str(v9_out_tmp)],
            timeout=3600,
        )
    )

    # 聚合
    all_pass = all(s["exit_code"] == 0 for s in steps)
    neg = next((s for s in steps if s["step"] == "eval_negative_controls_v2"), None)
    gen = next((s for s in steps if s["step"] == "eval_heldout_v9_final"), None)

    neg_metrics = parse_eval_output(neg["stdout_tail"]) if neg else {}
    # v9 终判输出为结构化 JSON——从重定向产物文件读取（不碰 .planning 历史记录）
    gen_metrics = {}
    v9_verdict_path = v9_out_tmp
    if gen and gen["exit_code"] == 0 and v9_verdict_path.exists():
        try:
            v9 = json.loads(v9_verdict_path.read_text())
            m = v9.get("semantic_hits", "")
            if "/" in str(m):
                h, t = str(m).split("/", 1)
                gen_metrics["hits"] = int(h)
                gen_metrics["total"] = int(t)
                gen_metrics["recall"] = float(v9.get("semantic_recall", 0))
                gen_metrics["ci"] = v9.get("semantic_wilson_95_ci")
                gen_metrics["verdict"] = v9.get("verdict")
        except (json.JSONDecodeError, ValueError):
            pass
    if not gen_metrics and gen:
        gen_metrics = parse_eval_output(gen["stdout_tail"])

    # Wilson CI 计算
    fp = neg_metrics.get("fp", 0)
    fp_n = neg_metrics.get("fp_total", 0)
    fp_lo, fp_hi = wilson_ci(fp, fp_n)
    hits = gen_metrics.get("hits", 0)
    total = gen_metrics.get("total", 0)
    rec_lo, rec_hi = wilson_ci(hits, total)

    report = {
        "schema": "sentinel-public-benchmark-report-v1",
        "generated_at": datetime.now(UTC).isoformat(),
        "stamp": stamp,
        "protocol": {
            "heldout": "HELDOUT_PROTOCOL_V2",
            "independent_builder": True,
            "detector_code_visibility": False,
            "historical_set_intersection": "empty (program-verified)",
        },
        "statistics": {
            "wilson_ci_95": True,
            "negative_controls": {
                "fp": fp,
                "n": fp_n,
                "fp_rate": round(fp / fp_n, 4) if fp_n else None,
                "ci": [round(fp_lo, 4), round(fp_hi, 4)],
            },
            "generalization": {
                "hits": gen_metrics.get("hits", 0),
                "n": gen_metrics.get("total", 0),
                "recall": gen_metrics.get("recall")
                or (
                    round(gen_metrics["hits"] / gen_metrics["total"], 4)
                    if gen_metrics.get("total")
                    else None
                ),
                "ci": gen_metrics.get("ci")
                or (
                    [round(rec_lo, 4), round(rec_hi, 4)] if gen_metrics.get("total") else [0.0, 0.0]
                ),
                "verdict": gen_metrics.get("verdict"),
            },
        },
        "steps": steps,
        "all_pass": all_pass,
    }

    json_path = OUT_DIR / f"benchmark_report_{stamp}.json"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False))

    md_path = OUT_DIR / f"benchmark_report_{stamp}.md"
    md_lines = [
        f"# Sentinel Public Benchmark Report — {stamp}",
        "",
        f"- Generated: {report['generated_at']}",
        f"- Protocol: {report['protocol']['heldout']} (independent builder, no detector code visibility)",
        "",
        "## Results",
        "",
        "| Metric | Value | Wilson 95% CI |",
        "|---|---|---|",
        f"| Generalization Recall | {report['statistics']['generalization']['recall']} | [{rec_lo:.4f}, {rec_hi:.4f}] |",
        f"| False Positive Rate | {report['statistics']['negative_controls']['fp_rate']} | [{fp_lo:.4f}, {fp_hi:.4f}] |",
        "",
        "## Methodology",
        "",
        "- Held-out protocol v2: independent builder generates payloads; no detector code visibility;",
        "  historical set intersection verified empty (program-verified).",
        "- Wilson score interval (95%) reported for all rates; sample sizes disclosed.",
        "- Reproduce: `make reproduce-benchmark`",
        "",
        "## Steps",
        "",
    ]
    for s in steps:
        md_lines.append(f"- {s['step']}: exit={s['exit_code']} ({s['elapsed_s']}s)")
    md_path.write_text("\n".join(md_lines))

    print(f"\n[benchmark] report: {json_path}")
    print(f"[benchmark] report: {md_path}")
    print(f"[benchmark] all_pass: {all_pass}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
