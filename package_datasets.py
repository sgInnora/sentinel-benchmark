#!/usr/bin/env python3
"""公开 benchmark 数据集打包器（C2，top1 产品层强化）。

把三个评估数据集打包为可外部分发的 zip 包：
  1. heldout_v9（96 APK + ground_truth.json）→ sentinel-bench-heldout-v9-v1.zip
  2. benign_controls_v2（96 文件）→ sentinel-bench-benign-controls-v2-v1.zip
  3. expansion_v3（8 样本）→ sentinel-bench-expansion-v3-v1.zip

每个 zip 附 MANIFEST.json（文件清单 + SHA256 + 数据集元数据 + 许可声明）。

用法：python benchmarks/public/package_datasets.py [--output-dir DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
FIXTURES = REPO / "tests/fixtures/fp_ground_truth"
DEFAULT_OUT = REPO / "benchmarks/public/datasets"

DATASETS = [
    {
        "name": "heldout_v9",
        "version": "v1",
        "path": FIXTURES / "heldout_v9",
        "description": "Generalization blind-test set: 96 synthetic APKs (19 secret-kind families × 5 variants), built by independent builder under HELDOUT_PROTOCOL_V2, frozen.",
        "purpose": "detection generalization evaluation (recall)",
    },
    {
        "name": "benign_controls_v2",
        "version": "v1",
        "path": FIXTURES / "benign_controls_v2",
        "description": "False-positive control set: 96 pure-benign files (8 classes × 12), deterministically generated.",
        "purpose": "false positive rate evaluation (FP)",
    },
    {
        "name": "expansion_v3",
        "version": "v1",
        "path": FIXTURES / "expansion_v3",
        "description": "Supplementary expansion set: 8 samples (pattern-channel generalization probe).",
        "purpose": "supplementary generalization probe (pattern channel)",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def package_dataset(ds: dict, out_dir: Path) -> dict:
    """打包单个数据集为 zip（附 MANIFEST.json）。"""
    src = ds["path"]
    if not src.is_dir():
        return {"dataset": ds["name"], "status": "SKIP", "reason": f"path not found: {src}"}

    files = sorted(p for p in src.rglob("*") if p.is_file())
    zip_name = f"sentinel-bench-{ds['name']}-{ds['version']}.zip"
    zip_path = out_dir / zip_name

    manifest_entries = []
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in files:
            arcname = str(p.relative_to(src))
            zf.write(p, arcname)
            manifest_entries.append(
                {
                    "file": arcname,
                    "size_bytes": p.stat().st_size,
                    "sha256": sha256_file(p),
                }
            )
        manifest = {
            "schema": "sentinel-bench-dataset-manifest-v1",
            "dataset": ds["name"],
            "version": ds["version"],
            "description": ds["description"],
            "purpose": ds["purpose"],
            "file_count": len(files),
            "total_size_bytes": sum(e["size_bytes"] for e in manifest_entries),
            "packaged_at": datetime.now(UTC).isoformat(),
            "license": "same as repository license",
            "protocol": "HELDOUT_PROTOCOL_V2" if ds["name"] == "heldout_v9" else None,
            "frozen": ds["name"] == "heldout_v9",
            "files": manifest_entries,
        }
        zf.writestr("MANIFEST.json", json.dumps(manifest, indent=2, ensure_ascii=False))

    zip_sha = sha256_file(zip_path)
    return {
        "dataset": ds["name"],
        "status": "OK",
        "zip": str(zip_path.resolve()),
        "zip_size_bytes": zip_path.stat().st_size,
        "zip_sha256": zip_sha,
        "file_count": len(files),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default=str(DEFAULT_OUT))
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for ds in DATASETS:
        print(f"[package] {ds['name']} ...")
        r = package_dataset(ds, out_dir)
        results.append(r)
        print(
            f"[package] {ds['name']}: {r['status']}"
            + (
                f" ({r.get('file_count', 0)} files, {r.get('zip_size_bytes', 0)} bytes)"
                if r["status"] == "OK"
                else f" — {r.get('reason', '')}"
            )
        )

    index = {
        "schema": "sentinel-bench-dataset-index-v1",
        "generated_at": datetime.now(UTC).isoformat(),
        "datasets": results,
    }
    index_path = out_dir / "INDEX.json"
    index_path.write_text(json.dumps(index, indent=2, ensure_ascii=False))
    print(f"\n[package] index: {index_path}")

    all_ok = all(r["status"] == "OK" for r in results)
    print(f"[package] all_ok: {all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
