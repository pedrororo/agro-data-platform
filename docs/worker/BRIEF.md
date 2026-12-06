# Brief: merge big_data in, re-aim phase 1 at Databricks Free Edition

Worker: Codex, max model/effort. Work only in this folder (a worktree of agro_data_platform on
branch `feat/databricks-lakehouse`). No git commit/push (the manager commits). No package installs.
Network: allowed for reading public docs and public data APIs (≤ 1 req/s); no logins, no keys.
Write in Portuguese like the existing docs (ADRs, design doc); code comments in English.

## Context
- This repo: README (7 phases), `docs/adr/0001–0004` (Airflow, MinIO+Parquet, Cepea manual deposit,
  no LibreOffice), `docs/design/fase-1-ingestao.md`. Nothing built yet.
- Sister repo to absorb: `/home/pedro-300/Documents/personal_data/projects/big_data` (read-only):
  Cepea daily price series 2015–2025 (dólar, milho, suínos by state), raw `.xls` + processed CSV,
  `src/convert.py`, `src/plot.py`.
- Why the change: the owner is a Data Engineer whose interviews come from Brazilian Databricks roles.
  The project must produce honest, hands-on Databricks evidence: Delta Lake, Unity Catalog,
  Lakeflow Declarative Pipelines (ex-DLT) with expectations, Databricks Asset Bundles + CI, and it
  must run on **Databricks Free Edition** (serverless only, quotas; check current limits in the docs
  and write them down with the doc URL).

## Steps
1. **Merge big_data:** copy its `src/` to `legacy/big_data/src/` and its `data/` to
   `data/cepea_snapshot/` (keep both raw and processed), plus a short `legacy/big_data/README.md`
   saying where it came from. Do not change the copied files.
2. **Explore the data sources** (public, no key): BCB SGS API (pick 6–10 series: Selic, IPCA,
   câmbio PTAX, IGP-M…, record codes), IBGE SIDRA (e.g. IPCA by group, PAM/agro production), Conab
   (price/harvest open data), Cepea (terms of use: can the series be republished? quote the
   relevant line with URL, ≤ 15 words). For each: endpoint, format, update frequency, history
   length, licence/terms, one real sample request result (first rows only). Write
   `docs/design/fontes-de-dados.md`.
3. **New ADRs:** `0005-databricks-free-edition.md` (supersedes 0001 Airflow and 0002 MinIO for the
   main path; mark those two "Substituída por 0005" at the top, keep their text), and
   `0006-cepea-como-snapshot.md` (Cepea data used as a static snapshot unless the terms allow more).
4. **Rewrite `docs/design/fase-1-ingestao.md`** for the new path: bronze (raw API JSON/CSV into a
   Unity Catalog volume → Auto Loader or COPY INTO), silver (typed Delta, one row per série×data,
   MERGE idempotent), gold (monthly indicators joined with Cepea prices), Lakeflow expectations,
   Asset Bundle layout, GitHub Actions running unit tests locally + `databricks bundle validate`,
   what runs locally without Databricks (pure-Python parsers with tests). Free Edition limits must
   shape the design.
5. **Scaffold only what can be tested locally:** `src/ingest/bcb_sgs.py` and `src/ingest/ibge_sidra.py`
   (fetch + parse into rows; parse functions pure), unit tests in `tests/` against saved small
   fixtures from step 2 (`tests/fixtures/`), `databricks.yml` + `resources/` bundle skeleton (not
   deployable without credentials — say so), `pyproject.toml` or `requirements.txt` listing deps
   (do not install). Use the Python at
   `/home/pedro-300/Documents/personal_data/remote-jobs-base-main/.venv/bin/python` for tests
   (stdlib unittest if pytest is missing).
6. **Update README**: phase table (phase 1 = Databricks lakehouse, status "desenho + ingestão
   local"), how to run the tests, what needs a Databricks Free Edition account.

## Done when
Tests pass; docs and ADRs written; `docs/worker/REPORT.md` lists files created, commands run, test
results, what you could not verify. Final message: test count/result, sources checked (+ terms
verdict for Cepea), files created. Two-strike rule applies.
