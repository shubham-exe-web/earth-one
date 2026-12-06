"""
Single-command reproducibility entry point for Earth One Forest (Paper 4.1).

Usage:
    python reproduce_paper.py --mode quick   # Verify code, tests, ledger, and checksums
    python reproduce_paper.py --mode full    # Also fetch STAC chips & run real-data validation
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run_step(label: str, cmd: list[str]) -> None:
    print(f"\n=== [{label}] ===")
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)


def write_checksums(audit_dir: Path, targets: list[Path]) -> Path:
    lines = []
    for path in sorted(targets):
        if path.is_file():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            rel = path.relative_to(ROOT).as_posix()
            lines.append(f"{digest}  {rel}")
    out_file = audit_dir / "checksums.sha256"
    out_file.write_text("\n".join(lines) + "\n")
    return out_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Reproduce Earth One Forest Paper 4.1 artifacts.")
    parser.add_argument("--mode", choices=["quick", "full"], default="quick")
    args = parser.parse_args()

    py = sys.executable
    audit_dir = ROOT / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)

    # 1. Layer A software verification & unit test suite
    run_step("Layer A & Unit Tests", [py, "-m", "pytest", "tests/forest/", "-v"])

    # 2. Optional full real-data STAC fetch + M1-M6 ablation + event validation
    if args.mode == "full":
        run_step("STAC Data Fetch (Held-Out Tiles)", [py, "scripts/fetch_stac_data.py"])
        if (ROOT / "scripts/run_ablation_benchmark.py").exists():
            run_step("M1-M6 Ablation Benchmark", [py, "scripts/run_ablation_benchmark.py"])
        if (ROOT / "scripts/run_event_validation.py").exists():
            run_step("Independent Event & GEDI Validation", [py, "scripts/run_event_validation.py"])

    # 3. Parametric global ledger & Taylor uncertainty
    if (ROOT / "src/earth_one/forest/global_runner.py").exists():
        run_step("Parametric Global Ledger", [py, "-m", "earth_one.forest.global_runner"])

    # 4. Generate cryptographic checksums & manifest
    tracked_files = (
        list((ROOT / "src/earth_one/forest").glob("*.py"))
        + list((ROOT / "configs").glob("*.geojson"))
        + list(audit_dir.glob("*.csv"))
        + list(audit_dir.glob("*.json"))
    )
    checksum_file = write_checksums(audit_dir, tracked_files)

    manifest = {
        "mode": args.mode,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "checksum_file": checksum_file.relative_to(ROOT).as_posix(),
        "tracked_file_count": len(tracked_files),
    }
    manifest_path = audit_dir / "paper_tables_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print(f"\nReproduction ({args.mode}) complete. Manifest written to {manifest_path}")


if __name__ == "__main__":
    main()
