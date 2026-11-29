#!/usr/bin/env python3
"""
End-to-end lab pipeline (cross-platform: Linux, macOS, Windows/PowerShell).

  1. generate synthetic data           generator/generate_data.py
  2. build the metadata workbook       metadata/build_metadata.py
  3. TurboVault: workspace + project + import + dbt generation
  4. dbt deps
  5. for each batch: load raw -> dbt build
  6. reconcile the vault against the CSV ground truth

Usage (from the repository root, virtual environment active):
    python scripts/pipeline.py                     # everything, 3 batches
    python scripts/pipeline.py --batches 5 --customers 5000 --txns 100000
    python scripts/pipeline.py --skip-generate     # reuse existing TurboVault output
    python scripts/pipeline.py --fresh             # drop the dbt schemas first
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TV_DIR = ROOT / "turbovault"
PROJECT = "momo_dv"
DBT_DIR = TV_DIR / "projects" / PROJECT / "exports" / "dbt_project"
PY = sys.executable


def step(title: str) -> None:
    print(f"\n{'=' * 78}\n== {title}\n{'=' * 78}", flush=True)


def run(cmd: list[str], cwd: Path = ROOT, env: dict | None = None) -> None:
    exe = shutil.which(cmd[0]) or cmd[0]
    print(f"$ {' '.join(cmd)}   (in {cwd.relative_to(ROOT) if cwd != ROOT else '.'})", flush=True)
    t = time.time()
    res = subprocess.run([exe, *cmd[1:]], cwd=cwd, env=env)
    print(f"  -> exit {res.returncode} in {time.time() - t:.1f}s", flush=True)
    if res.returncode != 0:
        sys.exit(res.returncode)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="data")
    p.add_argument("--batches", type=int, default=3)
    p.add_argument("--customers", type=int, default=500)
    p.add_argument("--txns", type=int, default=5000)
    p.add_argument("--skip-generate", action="store_true", help="skip steps 2-3 (TurboVault)")
    p.add_argument("--fresh", action="store_true", help="drop dv_* schemas before loading")
    args = p.parse_args()

    env = dict(os.environ, DBT_PROFILES_DIR=str(ROOT / "dbt"), PYTHONIOENCODING="utf-8")

    step("1. Generate synthetic data")
    run([PY, "generator/generate_data.py", "--out", args.data, "--batches", str(args.batches),
         "--customers", str(args.customers), "--txns", str(args.txns)])

    if not args.skip_generate:
        step("2. Build metadata workbook")
        run([PY, "metadata/build_metadata.py"])

        step("3. TurboVault Engine: workspace, project, import, generate")
        config = TV_DIR / "projects" / PROJECT / "config.yml"
        if not (TV_DIR / "db.sqlite3").exists():
            # Fresh clone: turbovault.yml and config.yml are committed, the SQLite state is not.
            # --overwrite is needed because workspace init refuses an existing turbovault.yml.
            run(["turbovault", "workspace", "init", "--overwrite", "--db-engine", "sqlite3",
                 "--db-name", "db.sqlite3", "--stage-schema", "stage", "--rdv-schema", "rdv",
                 "--skip-admin"], cwd=TV_DIR, env=env)
            # --config keeps the committed config.yml; `project init --name` would silently
            # overwrite it with defaults (see findings/FINDINGS.md, TV-03).
            run(["turbovault", "project", "init", "--config", str(config.relative_to(TV_DIR))],
                cwd=TV_DIR, env=env)
        else:
            run(["turbovault", "import", "--project", PROJECT, "--source", "../metadata/mobile_money_dv.xlsx"],
                cwd=TV_DIR, env=env)
        run(["turbovault", "generate", "--project", PROJECT, "--type", "dbt"], cwd=TV_DIR, env=env)

    if args.fresh:
        step("Drop previous dbt schemas")
        sys.path.insert(0, str(ROOT / "scripts"))
        from load_raw import connect
        with connect() as conn, conn.cursor() as cur:
            for s in ("dv_stage", "dv_rdv", "dv_bdv", "dv_control"):
                cur.execute(f"drop schema if exists {s} cascade")
        print("  dropped dv_stage, dv_rdv, dv_bdv, dv_control")

    step("4. dbt deps")
    if (DBT_DIR / "dbt_packages" / "datavault4dbt").exists() and os.getenv("DV_SKIP_DEPS"):
        print("  DV_SKIP_DEPS set and datavault4dbt present: skipping")
    else:
        run(["dbt", "deps"], cwd=DBT_DIR, env=env)

    for b in range(1, args.batches + 1):
        step(f"5.{b} Load batch {b:02d} and dbt build")
        run([PY, str(ROOT / "scripts" / "load_raw.py"), "--data", str(ROOT / args.data), "--batch", str(b)], env=env)
        run(["dbt", "build"], cwd=DBT_DIR, env=env)

    step("6. Reconcile vault vs. ground truth")
    run([PY, "scripts/reconcile.py", "--data", args.data, "--batches", str(args.batches)], env=env)
    print("\nPipeline completed successfully.")


if __name__ == "__main__":
    main()
