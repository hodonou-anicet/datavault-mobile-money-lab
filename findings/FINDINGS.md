# Findings log

Running log of everything found while testing **TurboVault Engine 0.25.0** and
**datavault4dbt 2.4.0** end-to-end on a synthetic multi-country mobile money
Data Vault (PostgreSQL 16, dbt Core 1.12, Python 3.12/3.13).

Each finding has an ID, a status and a minimal way to reproduce it. Findings are
turned into GitHub issues / PRs on the upstream repositories once confirmed.

Status legend: **confirmed** (reproduced) · **by code reading** (logic verified in
source, not yet reproduced on the affected platform) · **question** (design question
for the maintainers) · **reported** (link to upstream issue/PR).

| ID | Tool | Severity | Status | Title |
|----|------|----------|--------|-------|
| [TV-01](#tv-01) | TurboVault | low | confirmed | `generate` without `--type` aborts in non-interactive shells, docs say dbt is the default |
| [TV-02](#tv-02) | TurboVault | low | confirmed | Bundled TPC-H example raises its own naming-collision warnings |
| [TV-03](#tv-03) | TurboVault | medium | confirmed | `project init --name` silently overwrites an existing `config.yml` |
| [TV-04](#tv-04) | TurboVault | low | confirmed | Fresh clone of a committed workspace needs `workspace init --overwrite` |
| [TV-05](#tv-05) | TurboVault | medium | confirmed | Generated `packages.yml` allows datavault4dbt `>=1.0.0`, but generated models need `>=1.9.0` |
| [TV-06](#tv-06) | TurboVault | **high** | reported [#246](https://github.com/ScalefreeCOM/turbovault-engine/issues/246) + [fix](https://github.com/hodonou-anicet/turbovault-engine/tree/fix/portable-default-load-date) | Default load date `sysdate()` breaks stages on PostgreSQL (and other adapters) |
| [TV-07](#tv-07) | TurboVault | low | already known [#165](https://github.com/ScalefreeCOM/turbovault-engine/issues/165) | `config.example.yml` uses an `hd_` prefix for hash keys |
| [TV-08](#tv-08) | TurboVault | low | confirmed | Excel format docs miss columns used by the sample workbook |
| [TV-09](#tv-09) | TurboVault | info | confirmed | Telemetry is on by default with no runtime notice |
| [TV-10](#tv-10) | TurboVault | low | suggestion | Generated `dbt_project.yml` has an empty `vars:` block by default |
| [TV-11](#tv-11) | TurboVault | **high** | confirmed, not reported yet | `project init --config` silently drops the `default_*` source-value settings from `config.yml` |
| [DV-01](#dv-01) | datavault4dbt | medium | reported [#541](https://github.com/ScalefreeCOM/datavault4dbt/issues/541) | `first_day_of_week` has no per-adapter fallback: wrong week start on 5 adapters when the var is not copied |
| [DV-02](#dv-02) | datavault4dbt | low | confirmed | `dbt_project.yml` still says `version: 2.0.0` at tag `v2.4.0` |
| [Q-01](#q-01) | both | question | — | PIT rows for every snapshot since 2020-01-01, before any data exists |
| [Q-02](#q-02) | datavault4dbt | question | — | Reference table view exposes the ghost record as a business row |

---

## What works (positive results)

Worth saying loudly, because it is the main result so far:

* **First-time-right generation.** A non-trivial model (composite business key
  across 2 sources, composite hub key inside a link, the same hub referenced twice
  in a non-historized link with NULL-able foreign keys, multi-active satellite,
  record-tracking satellite, reference hub/sat/table, PIT + snapshot control)
  imported from Excel with **zero warnings** and produced a dbt project that ran
  **70/70 PASS** on PostgreSQL on the first attempt.
* **Content is correct, not just structurally valid.** `scripts/reconcile.py`
  recomputes expected row counts from the CSV ground truth after 3 delta batches:
  **12/12 checks OK** — including unchanged re-deliveries (no new satellite rows),
  exact duplicates inside a batch, a multi-active group shrinking (contact removed),
  NULL foreign keys mapped to the zero key `000…0`.
* **Deterministic output.** Regenerating from a fresh clone produces a byte-identical
  dbt project (checked in CI).

---

## TV-01

**`turbovault generate --project X` without `--type` aborts in non-interactive shells.**

* Docs (`docs/02_getting-started/03_step-by-step-example.md`): *"`dbt` is the default
  generation type, so `turbovault generate --project tpch_dv` works too."*
* Actual (0.25.0, stdin not a TTY, e.g. CI): an interactive picker is opened →
  `Warning: Input is not a terminal (fd=0). Aborted.`
* Suggestion: when stdin is not a TTY, default to `dbt` (as documented), or make the
  docs say `--type` is required in CI.

## TV-02

**The bundled `TurboVault_TPCH_Data.xlsx` raises naming-collision warnings.**

`turbovault generate` on the official example prints `validate.name.*` WARN rows:
groups `LineItem` and `Lineitem` give the same technical name `lineitem`.
The first thing a new user runs should be warning-free; rename one group in the sample.

## TV-03

**`project init --name <p>` silently overwrites `projects/<p>/config.yml`.**

Repro: commit a project with a customised `config.yml` (e.g. `profile_name: momo_lab`),
clone fresh (no `db.sqlite3`), run `turbovault project init --name momo_dv --source …`
→ `config.yml` is rewritten with defaults (`profile_name: default`), no warning.
Workaround used in this repo: `turbovault project init --config projects/momo_dv/config.yml`
— which keeps most fields but not all of them (see TV-11).
Suggestion: refuse or warn when the file exists (like `workspace init` does), or reuse it.

## TV-04

**Fresh clone of a committed workspace.** Committing `turbovault.yml` + `config.yml`
(but not the SQLite state) is the natural Git workflow. On a fresh clone,
`workspace init` refuses because `turbovault.yml` exists, even though `db.sqlite3`
does not → `--overwrite` is required. A documented "rehydrate from committed config"
path (or `workspace init` creating only what is missing) would make CI setups simpler.

## TV-05

**Generated `packages.yml` version range is too permissive.**

Generated:
```yaml
packages:
  - package: ScalefreeCOM/datavault4dbt
    version: [">=1.0.0", "<3.0.0"]
```
Every generated model calls the macros with `yaml_metadata=…`. That parameter only
exists since **datavault4dbt v1.9.0** (checked by bisecting the tags:
`v1.8.1` → no `yaml_metadata` in `stage.sql`, `v1.9.0` → present). A project with a
lock file or pin below 1.9.0 would fail with confusing compilation errors.
Suggestion: emit the minimum version the templates actually need (`>=1.9.0`, or
`>=2.0.0` if templates rely on 2.x features).

## TV-06

**Default load date `sysdate()` is not portable — stages fail on PostgreSQL.**

* `default_load_date_value` docs: *"With none, `sysdate()`"*. A source table without
  `Load_Date_Column` gets `ldts: "sysdate()"` in its stage.
* `sysdate()` exists on Snowflake/Oracle/Redshift, **not on PostgreSQL** (nor on
  DuckDB, BigQuery, SQL Server…).
* Repro: remove `Load_Date_Column` for one table → `dbt run -s <stage>` →
  `function sysdate() does not exist … CAST( sysdate() as TIMESTAMPTZ ) AS ldts`.
* Suggested fix (verified): default to the adapter-dispatched macro datavault4dbt
  already ships, `{{ datavault4dbt.current_timestamp() }}` — on PostgreSQL it compiles
  to `CAST( now() as TIMESTAMPTZ ) AS ldts` and the stage builds. The default lives in
  `backend/engine/services/source_values.py` (`DEFAULT_LOAD_DATE`). Note: the SQLMesh
  renderer already transpiles `sysdate()` per dialect; the dbt path does not.
* **Fix:** branch [`fix/portable-default-load-date`](https://github.com/hodonou-anicet/turbovault-engine/tree/fix/portable-default-load-date)
  (commit `fdcf349`, [diff against `main`](https://github.com/ScalefreeCOM/turbovault-engine/compare/main...hodonou-anicet:turbovault-engine:fix/portable-default-load-date)),
  offered in a comment on #246 because the repository only accepts pull requests from
  collaborators. dbt stages write the default as `{{ datavault4dbt.current_timestamp() }}`;
  SQLMesh output and user-set values are unchanged; the dbt import treats the generated
  default as "inherit". 5 new tests, full suite 1198 passed, `test_round_trip.py` passed,
  end-to-end `dbt build` 70/70 on PostgreSQL.

## TV-07

Already reported upstream as #165.


`config.example.yml` shows `hashkey_naming: "hd_[[ entity_name ]]"` — the `hd_`
prefix is the hashdiff convention; the documented default is `hk_[[ entity_name ]]`.
Copy-pasting the example produces hash keys named like hashdiffs.

## TV-08

**Excel metadata format docs vs. sample workbook.** Columns used by
`TurboVault_TPCH_Data.xlsx` but absent from `docs/04_concepts/02_excel-metadata-format.md`:
`pit.Dimension_Key_Name`, `ref_table.Included_Columns / Excluded_Columns / Historized`,
`Target_Column_Sort_Order` (hubs/links/sats). The rule that a non-historized-link
payload row with `Target_Primary_Key_Physical_Name` filled becomes part of the link
hash key (dependent child key) is also only discoverable by reading generated code.

## TV-09

Anonymous telemetry (`telemetry.turbovault.app`) is enabled by default. It is
documented in the README with two opt-outs (`TURBOVAULT_DISABLE_TELEMETRY=1`,
`disable_anonymous_usage_stats: true`), and CI is detected. Suggestion only: print a
one-time notice on first run (as dbt does), which matters for regulated
environments (banks, telcos) where outbound calls must be declared.

## TV-10

**Generated `dbt_project.yml` has no datavault4dbt `vars` by default.**
TurboVault can write a `vars:` block from `dbt_project.vars` in `config.yml`
(verified: it works and survives `project init --config`), but it is empty unless
the user fills it. datavault4dbt asks users to copy its global variable defaults
into their own project (see DV-01), so generated projects run on macro fallbacks —
visible as the `first_day_of_week` warning on every `dbt build`. Suggestion: seed
`dbt_project.vars` with datavault4dbt's defaults (or at least the adapter-dependent
ones) when a project is created, or document the setting next to the generation docs.

## TV-11

**`project init --config` rewrites `config.yml` and drops documented settings.**

Repro: put these documented keys in `projects/<p>/config.yml`, start from an empty
workspace database, run `turbovault project init --config projects/<p>/config.yml`,
then diff the file:

```
LOST:  configuration.default_load_date_value
       configuration.default_record_source_value
       configuration.default_static_part_of_record_source
       output.dbml_output_dir
KEPT:  hashkey_naming, hashdiff_naming, stage_naming, include_source_columns,
       add_default_tags, use_delivery_method, profile_name, schemas, materializations
```

The loss is effective, not cosmetic: after `project init --config`, `generate`
falls back to `sysdate()` (TV-06) although the project asked for another load date.
Setting the same key *after* init and running `generate` works. Since the docs call
`config.yml` "the single source of truth", rewriting it should never drop keys.

Cause: `write_project_config()` (`backend/engine/services/project_config.py`)
serialises a hard-coded list of fields; besides the three above it also omits
`bdv_database` and the output-dir overrides (by code reading). `apply_settings()` in
the same module already does a safe load-merge-validate round-trip.

## DV-01

**`first_day_of_week` has no per-adapter fallback.**

* The datavault4dbt README says the global variable defaults "are set inside the
  packages `dbt_project.yml` and should be copied to your own `dbt_project.yml`":
  dbt scopes a package's `vars:` to the package's own nodes, so root-project models
  never see them unless they are copied.
* Most supporting macros cope with a missing variable through per-adapter
  implementations with hard-coded fallbacks equal to the documented defaults
  (e.g. `beginning_of_all_times`). `first_day_of_week` only has `default__`, which
  falls back to `1` on **every** adapter.
* The documented default is `2` for **bigquery, synapse, fabric, oracle, sqlserver**.
  On those adapters a project that did not copy the variable gets
  `is_beginning_of_week` / `is_end_of_week` for the wrong weekday (BigQuery
  `DAYOFWEEK` 1 = Sunday), silently shifting the weekly logic of `control_snap_v1`
  and every PIT using it — only a warning is printed.
* The warning is misleading: `Adapter 'postgres' not found in 'first_day_of_week'
  variable` — the adapter is in the package mapping; the variable is simply not set
  in the root project.
* Reproduced on PostgreSQL (warning on every run, locally and in CI); adding
  `vars: {datavault4dbt.first_day_of_week: {"postgres": "1"}}` to the root project
  removes it. Impact on the five other adapters verified by code reading
  (`macros/tables/<adapter>/control_snap_v0.sql`).
* Weekday numbering checked in each adapter's `control_snap_v0`: on bigquery,
  sqlserver/fabric/synapse and oracle `1` = Sunday and `2` = Monday, so the fallback
  flags Sunday/Saturday as beginning/end of week instead of Monday/Sunday.
* Suggestion: per-adapter fallback equal to the documented defaults + a clearer warning.

## DV-02

At tag `v2.4.0` (= `main`, commit `528ab35`, 2026-11-24) `dbt_project.yml` still
declares `version: 2.0.0`.

## Q-01

**PIT size.** The generated `control_snap_v0` starts at `2020-01-01`; with the default
log logic `customer_bp` holds 2,202 hash keys × 188 snapshots = 413,976 rows for data
that only exists since 2026-11-01. At real mobile money scale (millions of customers)
that is significant. Is a data-driven start date (or a documented TurboVault setting
for `start_date`) planned?

## Q-02

`country_r` (reference table view) returns the ghost record as a row:
`(unknown) | … | (unknown) | (unknown) | -1`. Intended? Consumers of a reference table
usually expect business rows only.
