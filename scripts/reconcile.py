#!/usr/bin/env python3
"""
Reconcile the Data Vault against the generated CSVs (ground truth).

dbt tests check structure (not null / unique). This script checks *content*:
for every entity it recomputes, from the raw batches, how many rows a correct
Data Vault 2.0 load must contain after batches 1..N, and compares with the
database. Ghost records (unknown / error) are counted separately.

Usage:
    python scripts/reconcile.py --data data --batches 3
Exit code 1 if any check fails.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from load_raw import connect

GHOSTS = ("SYSTEM", "ERROR")


def read(data: Path, batch: int, table: str) -> list[dict]:
    with open(data / f"batch_{batch:02d}" / f"{table}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def count_versions(states_per_batch: list[dict]) -> int:
    """Number of satellite rows: a new row each time the state of a key changes."""
    last: dict = {}
    n = 0
    for states in states_per_batch:
        for key, state in states.items():
            if last.get(key) != state:
                n += 1
                last[key] = state
    return n


def count_ma_rows(sets_per_batch: list[dict]) -> int:
    """Multi-active satellite: the whole group is re-inserted when the set changes."""
    last: dict = {}
    n = 0
    for sets in sets_per_batch:
        for key, s in sets.items():
            if last.get(key) != s:
                n += len(s)
                last[key] = s
    return n


def expected(data: Path, batches: int) -> dict[str, int]:
    cust_key = lambda r: (r["country_code"], r["customer_id"])  # noqa: E731
    customers = [read(data, b, "customer") for b in range(1, batches + 1)]
    contacts = [read(data, b, "customer_contact") for b in range(1, batches + 1)]
    wallets = [read(data, b, "wallet") for b in range(1, batches + 1)]
    agents = [read(data, b, "agent") for b in range(1, batches + 1)]
    txns = [read(data, b, "transaction") for b in range(1, batches + 1)]

    identity = [{cust_key(r): (r["first_name"], r["last_name"], r["birth_date"], r["gender"]) for r in rows}
                for rows in customers]
    profile = [{cust_key(r): (r["kyc_level"], r["segment"], r["city"], r["updated_at"]) for r in rows}
               for rows in customers]
    contact_sets = []
    for rows in contacts:
        sets: dict = {}
        for r in rows:
            sets.setdefault(cust_key(r), set()).add((r["contact_type"], r["contact_value"]))
        contact_sets.append({k: frozenset(v) for k, v in sets.items()})
    wallet_state = [{r["wallet_id"]: (r["wallet_type"], r["currency"], r["status"], r["opened_at"]) for r in rows}
                    for rows in wallets]
    agent_state = [{r["agent_code"]: (r["agent_name"], r["region"], r["tier"]) for r in rows} for rows in agents]

    all_customers = {cust_key(r) for rows in customers + contacts for r in rows}
    return {
        "rdv.customer_h": len(all_customers),
        "rdv.wallet_h": len({r["wallet_id"] for rows in wallets for r in rows}),
        "rdv.agent_h": len({r["agent_code"] for rows in agents for r in rows}),
        "rdv.customer_wallet_l": len({(r["country_code"], r["customer_id"], r["wallet_id"])
                                      for rows in wallets for r in rows}),
        "rdv.transaction_nl": len({r["txn_id"] for rows in txns for r in rows}),
        "rdv.transaction_nhs_v0": len({r["txn_id"] for rows in txns for r in rows}),
        "rdv.customer_identity_s_v0": count_versions(identity),
        "rdv.customer_profile_s_v0": count_versions(profile),
        "rdv.customer_contact_ms_v0": count_ma_rows(contact_sets),
        "rdv.wallet_s_v0": count_versions(wallet_state),
        "rdv.agent_s_v0": count_versions(agent_state),
        # record tracking satellite: one row per key per delivery
        "rdv.wallet_ts": sum(len({r["wallet_id"] for r in rows}) for rows in wallets),
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="data")
    p.add_argument("--batches", type=int, required=True)
    p.add_argument("--schema-prefix", default="dv_", help="dbt target schema prefix (dv_ -> dv_rdv)")
    args = p.parse_args()

    exp = expected(Path(args.data), args.batches)
    failures = 0
    with connect() as conn, conn.cursor() as cur:
        print(f"{'relation':<30}{'expected':>10}{'actual':>10}{'ghosts':>8}  status")
        for rel, want in exp.items():
            schema, table = rel.split(".")
            cur.execute(
                f"select count(*) filter (where rsrc not in %s), count(*) filter (where rsrc in %s) "
                f"from {args.schema_prefix}{schema}.{table}", (GHOSTS, GHOSTS))
            got, ghosts = cur.fetchone()
            ok = got == want
            failures += not ok
            print(f"{rel:<30}{want:>10}{got:>10}{ghosts:>8}  {'OK' if ok else 'MISMATCH'}")
    print(f"\n{len(exp) - failures}/{len(exp)} checks OK")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
