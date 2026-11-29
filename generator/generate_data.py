#!/usr/bin/env python3
"""
Synthetic multi-country mobile money dataset generator.

Fully synthetic: every name, number and identifier is randomly generated.
No real operator data, schema or customer is used.

The data is designed to exercise Data Vault edge cases:
  * business keys that collide across countries (customer_id 1 exists in every
    country) -> composite business key (country_code, customer_id)
  * multi-active contacts (several MSISDNs / emails per customer)
  * transactions with optional agent and optional receiver (NULL foreign keys)
  * delta batches: changed attributes, unchanged re-deliveries, exact duplicate
    rows inside a batch, late-arriving transactions, new customers
  * accented names and apostrophes (N'Guessan, Kouassi-Yao, Béatrice...)
  * currencies with very different magnitudes (XOF/XAF vs GNF)

Output: one CSV per table per batch under <out>/batch_XX/.

Usage:
    python generator/generate_data.py --out data --batches 3 --customers 500 --txns 5000
"""
from __future__ import annotations

import argparse
import csv
import random
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

COUNTRIES = {
    # code: (name, currency, utc_offset_hours, msisdn_prefix, txn_amount_scale)
    "CI": ("Côte d'Ivoire", "XOF", 0, "+22507", 1),
    "SN": ("Sénégal", "XOF", 0, "+22177", 1),
    "CM": ("Cameroun", "XAF", 1, "+2376", 1),
    "GN": ("Guinée", "GNF", 0, "+22462", 15),  # ~15x the XOF amounts
}

FIRST_NAMES = [
    "Aya", "Kouadio", "Adjoua", "Yao", "Awa", "Moussa", "Fatou", "Mamadou",
    "Aminata", "Ibrahima", "Béatrice", "Hervé", "Joëlle", "Désiré", "Mariam",
    "Serge", "Clémence", "Boubacar", "Ndeye", "Cheikh", "Nadège", "Arsène",
    "Hélène", "Oumar", "Kadiatou", "Alpha", "Mireille", "Thierry", "Ange",
    "Grâce",
]
LAST_NAMES = [
    "Koné", "Traoré", "N'Guessan", "Kouassi-Yao", "Diallo", "Ndiaye", "Sow",
    "Bamba", "Ouattara", "Coulibaly", "Fofana", "Mbappé", "Eto'o", "Nkoulou",
    "Camara", "Bah", "Sylla", "Diop", "Faye", "Konaté", "Yapi", "Gnagne",
    "Tchoumi", "Essomba", "Kaboré",
]
CITIES = {
    "CI": ["Abidjan", "Bouaké", "Yamoussoukro", "San-Pédro", "Korhogo", "Daloa"],
    "SN": ["Dakar", "Thiès", "Saint-Louis", "Ziguinchor", "Kaolack"],
    "CM": ["Douala", "Yaoundé", "Bafoussam", "Garoua", "Bamenda"],
    "GN": ["Conakry", "Kankan", "Labé", "Nzérékoré", "Kindia"],
}
REGIONS = {
    "CI": ["Lagunes", "Gbêkê", "Poro", "San-Pédro"],
    "SN": ["Dakar", "Thiès", "Kaolack"],
    "CM": ["Littoral", "Centre", "Ouest", "Nord"],
    "GN": ["Conakry", "Kankan", "Labé"],
}
SEGMENTS = ["MASS", "YOUTH", "PREMIUM", "MERCHANT_OWNER"]
TXN_TYPES = ["CASH_IN", "CASH_OUT", "P2P", "MERCHANT_PAYMENT", "BILL_PAYMENT", "AIRTIME"]
TXN_STATUS = ["SUCCESS"] * 18 + ["FAILED", "REVERSED"]

BASE_LOAD_TS = datetime(2026, 11, 1, 2, 0, 0)  # batch 1 lands at 02:00 UTC


@dataclass
class Customer:
    country: str
    customer_id: int
    first_name: str
    last_name: str
    birth_date: date
    gender: str
    kyc_level: int
    segment: str
    city: str
    updated_at: datetime
    contacts: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class Wallet:
    country: str
    wallet_id: str
    customer_id: int
    wallet_type: str
    currency: str
    status: str
    opened_at: datetime


@dataclass
class Agent:
    country: str
    agent_code: str
    agent_name: str
    region: str
    tier: str


class Generator:
    def __init__(self, seed: int, customers_per_country: int, txns_per_batch: int):
        self.rng = random.Random(seed)
        self.n_customers = customers_per_country
        self.n_txns = txns_per_batch
        self.customers: dict[tuple[str, int], Customer] = {}
        self.wallets: dict[str, Wallet] = {}
        self.agents: dict[str, Agent] = {}
        self.next_customer_id = {c: 1 for c in COUNTRIES}
        self.next_wallet_seq = {c: 1 for c in COUNTRIES}
        self.next_txn_seq = 1

    # ------------------------------------------------------------------ entities
    def _msisdn(self, country: str) -> str:
        return COUNTRIES[country][3] + "".join(str(self.rng.randint(0, 9)) for _ in range(7))

    def _new_customer(self, country: str, ts: datetime) -> Customer:
        cid = self.next_customer_id[country]
        self.next_customer_id[country] += 1
        first, last = self.rng.choice(FIRST_NAMES), self.rng.choice(LAST_NAMES)
        c = Customer(
            country=country,
            customer_id=cid,
            first_name=first,
            last_name=last,
            birth_date=date(1960, 1, 1) + timedelta(days=self.rng.randint(0, 16000)),
            gender=self.rng.choice(["F", "M"]),
            kyc_level=self.rng.choice([0, 1, 1, 2, 2, 2, 3]),
            segment=self.rng.choice(SEGMENTS),
            city=self.rng.choice(CITIES[country]),
            updated_at=ts,
        )
        c.contacts.append(("MSISDN_PRIMARY", self._msisdn(country)))
        if self.rng.random() < 0.35:
            c.contacts.append(("MSISDN_SECONDARY", self._msisdn(country)))
        if self.rng.random() < 0.25:
            slug = (first + "." + last).lower().replace("'", "").replace(" ", "")
            c.contacts.append(("EMAIL", f"{slug}{cid}@example.invalid"))
        self.customers[(country, cid)] = c

        wtype = "MERCHANT" if c.segment == "MERCHANT_OWNER" else "PERSONAL"
        self._new_wallet(c, wtype, ts)
        if self.rng.random() < 0.1:  # some customers hold a 2nd wallet
            self._new_wallet(c, "SAVINGS", ts)
        return c

    def _new_wallet(self, c: Customer, wtype: str, ts: datetime) -> Wallet:
        seq = self.next_wallet_seq[c.country]
        self.next_wallet_seq[c.country] += 1
        w = Wallet(
            country=c.country,
            wallet_id=f"{c.country}-W{seq:07d}",
            customer_id=c.customer_id,
            wallet_type=wtype,
            currency=COUNTRIES[c.country][1],
            status="ACTIVE",
            opened_at=ts - timedelta(days=self.rng.randint(0, 900)),
        )
        self.wallets[w.wallet_id] = w
        return w

    def _init_agents(self) -> None:
        for country in COUNTRIES:
            for i in range(1, max(5, self.n_customers // 25) + 1):
                code = f"AG-{country}-{i:05d}"
                self.agents[code] = Agent(
                    country=country,
                    agent_code=code,
                    agent_name=f"Kiosque {self.rng.choice(LAST_NAMES)} {i}",
                    region=self.rng.choice(REGIONS[country]),
                    tier=self.rng.choice(["MASTER", "SUB", "SUB", "SUB"]),
                )

    # ------------------------------------------------------------------ batches
    def batch(self, n: int) -> dict[str, list[dict]]:
        load_ts = BASE_LOAD_TS + timedelta(days=n - 1)
        rec_src = lambda country, table: f"MOMO_CORE/{country}/{table}"  # noqa: E731
        changed: set[tuple[str, int]] = set()

        if n == 1:
            self._init_agents()
            for country in COUNTRIES:
                for _ in range(self.n_customers):
                    self._new_customer(country, load_ts - timedelta(hours=self.rng.randint(1, 48)))
            changed = set(self.customers)
        else:
            # ~5% new customers per country
            for country in COUNTRIES:
                for _ in range(max(1, self.n_customers // 20)):
                    c = self._new_customer(country, load_ts - timedelta(hours=3))
                    changed.add((c.country, c.customer_id))
            # ~8% existing customers change something
            existing = [k for k in self.customers if k not in changed]
            for key in self.rng.sample(existing, k=max(1, len(existing) * 8 // 100)):
                c = self.customers[key]
                what = self.rng.choice(["kyc", "city", "segment", "contact_add", "contact_drop", "contact_change"])
                if what == "kyc" and c.kyc_level < 3:
                    c.kyc_level += 1
                elif what == "city":
                    c.city = self.rng.choice(CITIES[c.country])
                elif what == "segment":
                    c.segment = self.rng.choice(SEGMENTS)
                elif what == "contact_add" and not any(t == "MSISDN_SECONDARY" for t, _ in c.contacts):
                    c.contacts.append(("MSISDN_SECONDARY", self._msisdn(c.country)))
                elif what == "contact_drop" and len(c.contacts) > 1:
                    c.contacts.pop()
                else:  # number portability: primary number changes
                    c.contacts[0] = ("MSISDN_PRIMARY", self._msisdn(c.country))
                c.updated_at = load_ts - timedelta(hours=self.rng.randint(1, 20))
                changed.add(key)
            # a few wallets get blocked / closed
            for wid in self.rng.sample(list(self.wallets), k=max(1, len(self.wallets) // 100)):
                self.wallets[wid].status = self.rng.choice(["BLOCKED", "CLOSED", "DORMANT"])
            # ~2% unchanged customers are re-delivered as-is (must NOT create sat rows)
            for key in self.rng.sample(existing, k=max(1, len(existing) // 50)):
                changed.add(key)

        # --- customer + contacts (only changed / new / re-delivered rows: delta feed)
        customers, contacts = [], []
        for key in sorted(changed):
            c = self.customers[key]
            customers.append({
                "country_code": c.country, "customer_id": c.customer_id,
                "first_name": c.first_name, "last_name": c.last_name,
                "birth_date": c.birth_date.isoformat(), "gender": c.gender,
                "kyc_level": c.kyc_level, "segment": c.segment, "city": c.city,
                "updated_at": c.updated_at.isoformat(sep=" "),
                "load_ts": load_ts.isoformat(sep=" "), "record_source": rec_src(c.country, "CUSTOMER"),
            })
            # multi-active: the full current set of contacts is always delivered
            for ctype, value in c.contacts:
                contacts.append({
                    "country_code": c.country, "customer_id": c.customer_id,
                    "contact_type": ctype, "contact_value": value,
                    "load_ts": load_ts.isoformat(sep=" "), "record_source": rec_src(c.country, "CONTACT"),
                })
        # exact duplicate rows inside the same batch (a classic extraction bug)
        for row in self.rng.sample(customers, k=max(1, len(customers) // 200)):
            customers.append(dict(row))

        # --- wallets: full snapshot every batch
        wallets = [{
            "country_code": w.country, "wallet_id": w.wallet_id, "customer_id": w.customer_id,
            "wallet_type": w.wallet_type, "currency": w.currency, "status": w.status,
            "opened_at": w.opened_at.isoformat(sep=" "),
            "load_ts": load_ts.isoformat(sep=" "), "record_source": rec_src(w.country, "WALLET"),
        } for w in self.wallets.values()]

        # --- agents: full snapshot every batch
        agents = [{
            "country_code": a.country, "agent_code": a.agent_code, "agent_name": a.agent_name,
            "region": a.region, "tier": a.tier,
            "load_ts": load_ts.isoformat(sep=" "), "record_source": rec_src(a.country, "AGENT"),
        } for a in self.agents.values()]

        # --- transactions: event feed (non-historized)
        transactions = []
        wallets_by_country: dict[str, list[Wallet]] = {}
        for w in self.wallets.values():
            if w.status == "ACTIVE":
                wallets_by_country.setdefault(w.country, []).append(w)
        agents_by_country: dict[str, list[Agent]] = {}
        for a in self.agents.values():
            agents_by_country.setdefault(a.country, []).append(a)

        for i in range(self.n_txns):
            country = self.rng.choice(list(COUNTRIES))
            _, currency, offset, _, scale = COUNTRIES[country]
            ttype = self.rng.choice(TXN_TYPES)
            sender = self.rng.choice(wallets_by_country[country])
            receiver = agent = None
            if ttype in ("P2P", "MERCHANT_PAYMENT"):
                receiver = self.rng.choice(wallets_by_country[country])
            if ttype in ("CASH_IN", "CASH_OUT"):
                agent = self.rng.choice(agents_by_country[country])
            amount = round(self.rng.choice([500, 1000, 2000, 5000, 10000, 25000, 100000]) * scale
                           * self.rng.uniform(0.5, 1.5), 2)
            fee = 0.0 if ttype in ("CASH_IN", "AIRTIME") else round(amount * 0.01, 2)
            # local business timestamp; 1% are late arrivals from up to 10 days earlier
            delay = timedelta(days=self.rng.randint(2, 10)) if self.rng.random() < 0.01 else timedelta()
            txn_utc = load_ts - timedelta(seconds=self.rng.randint(60, 86400)) - delay
            transactions.append({
                "country_code": country,
                "txn_id": f"TX{self.next_txn_seq:010d}",
                "txn_ts_local": (txn_utc + timedelta(hours=offset)).isoformat(sep=" "),
                "txn_type": ttype,
                "sender_wallet_id": sender.wallet_id,
                "receiver_wallet_id": receiver.wallet_id if receiver else "",
                "agent_code": agent.agent_code if agent else "",
                "amount": f"{amount:.2f}", "fee": f"{fee:.2f}", "currency": currency,
                "status": self.rng.choice(TXN_STATUS),
                "load_ts": load_ts.isoformat(sep=" "), "record_source": rec_src(country, "TRANSACTION"),
            })
            self.next_txn_seq += 1

        # --- country reference: same every batch
        countries = [{
            "country_code": code, "country_name": name, "currency": cur, "utc_offset_hours": off,
            "load_ts": load_ts.isoformat(sep=" "), "record_source": "REFDATA/COUNTRY",
        } for code, (name, cur, off, _, _) in COUNTRIES.items()]

        return {
            "customer": customers, "customer_contact": contacts, "wallet": wallets,
            "agent": agents, "transaction": transactions, "country": countries,
        }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default="data", help="output folder")
    p.add_argument("--batches", type=int, default=3)
    p.add_argument("--customers", type=int, default=500, help="customers per country in batch 1")
    p.add_argument("--txns", type=int, default=5000, help="transactions per batch")
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()

    gen = Generator(args.seed, args.customers, args.txns)
    for b in range(1, args.batches + 1):
        tables = gen.batch(b)
        folder = Path(args.out) / f"batch_{b:02d}"
        folder.mkdir(parents=True, exist_ok=True)
        for name, rows in tables.items():
            with open(folder / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)
        print(f"batch {b:02d}: " + ", ".join(f"{k}={len(v)}" for k, v in tables.items()))


if __name__ == "__main__":
    main()
