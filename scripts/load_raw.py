#!/usr/bin/env python3
"""
Load one generated batch into the PostgreSQL landing schema (raw_momo).

Each run TRUNCATEs the landing tables and COPYs the batch in, i.e. the landing
zone always holds exactly one delivery — the classic pattern a Data Vault stage
reads from.

Connection settings come from the same environment variables as dbt:
    DV_PG_HOST (localhost) DV_PG_PORT (5432) DV_PG_USER (lab)
    DV_PG_PASSWORD (lab)   DV_PG_DB (dvlab)

Usage:
    python scripts/load_raw.py --data data --batch 1
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

import psycopg2

SCHEMA = "raw_momo"

DDL = {
    "country": """
        country_code      varchar(2)   not null,
        country_name      varchar(100) not null,
        currency          varchar(3)   not null,
        utc_offset_hours  integer      not null,
        load_ts           timestamp    not null,
        record_source     varchar(100) not null""",
    "customer": """
        country_code   varchar(2)   not null,
        customer_id    bigint       not null,
        first_name     varchar(100),
        last_name      varchar(100),
        birth_date     date,
        gender         varchar(1),
        kyc_level      integer,
        segment        varchar(30),
        city           varchar(100),
        updated_at     timestamp,
        load_ts        timestamp    not null,
        record_source  varchar(100) not null""",
    "customer_contact": """
        country_code   varchar(2)   not null,
        customer_id    bigint       not null,
        contact_type   varchar(30)  not null,
        contact_value  varchar(200) not null,
        load_ts        timestamp    not null,
        record_source  varchar(100) not null""",
    "wallet": """
        country_code   varchar(2)   not null,
        wallet_id      varchar(20)  not null,
        customer_id    bigint       not null,
        wallet_type    varchar(20),
        currency       varchar(3),
        status         varchar(20),
        opened_at      timestamp,
        load_ts        timestamp    not null,
        record_source  varchar(100) not null""",
    "agent": """
        country_code   varchar(2)   not null,
        agent_code     varchar(20)  not null,
        agent_name     varchar(100),
        region         varchar(100),
        tier           varchar(20),
        load_ts        timestamp    not null,
        record_source  varchar(100) not null""",
    "transaction": """
        country_code        varchar(2)    not null,
        txn_id              varchar(20)   not null,
        txn_ts_local        timestamp     not null,
        txn_type            varchar(30)   not null,
        sender_wallet_id    varchar(20)   not null,
        receiver_wallet_id  varchar(20),
        agent_code          varchar(20),
        amount              numeric(20,2) not null,
        fee                 numeric(20,2) not null,
        currency            varchar(3)    not null,
        status              varchar(20)   not null,
        load_ts             timestamp     not null,
        record_source       varchar(100)  not null""",
}


def connect():
    return psycopg2.connect(
        host=os.getenv("DV_PG_HOST", "localhost"),
        port=int(os.getenv("DV_PG_PORT", "5432")),
        user=os.getenv("DV_PG_USER", "lab"),
        password=os.getenv("DV_PG_PASSWORD", "lab"),
        dbname=os.getenv("DV_PG_DB", "dvlab"),
    )


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="data")
    p.add_argument("--batch", type=int, required=True)
    args = p.parse_args()
    folder = Path(args.data) / f"batch_{args.batch:02d}"

    with connect() as conn, conn.cursor() as cur:
        cur.execute(f"create schema if not exists {SCHEMA}")
        for table, cols in DDL.items():
            cur.execute(f'create table if not exists {SCHEMA}."{table}" ({cols})')
            cur.execute(f'truncate table {SCHEMA}."{table}"')
            with open(folder / f"{table}.csv", encoding="utf-8") as f:
                # empty strings become NULL (optional receiver / agent)
                cur.copy_expert(
                    f'copy {SCHEMA}."{table}" from stdin with (format csv, header true, null \'\')', f
                )
            cur.execute(f'select count(*) from {SCHEMA}."{table}"')
            print(f"  {SCHEMA}.{table:<17} {cur.fetchone()[0]:>7} rows")
    print(f"batch {args.batch:02d} loaded from {folder}")


if __name__ == "__main__":
    main()
