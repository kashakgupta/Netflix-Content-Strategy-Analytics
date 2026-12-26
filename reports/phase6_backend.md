# Phase 6 | Dashboard backend

## Choosing a source

The dashboard calls `dashboard_data()` in src/dashboard_cache.py once per rerun. The interface shows `Catalogue.source` and stops on a load error. PostgreSQL is the local default. The [Community Cloud deployment](deployment.md) defaults to CSV for checkouts under `/mount/src/`. A failed connection never starts CSV mode.

Set DATA_SOURCE in the PowerShell session before launching Streamlit, or in the project .env file. Environment variables take precedence. Restart the app when changing deployment settings.

```powershell
$env:DATA_SOURCE = 'postgres'
# For an intentional file-only deployment, choose this mode instead.
$env:DATA_SOURCE = 'csv'
```

- **PostgreSQL** reads the five netflix_clean tables and checks the totals against netflix_bi.summary in one read-only, repeatable-read transaction. The engine is disposed after the load. Run database/grant_dashboard_read.sql as the schema owner in a new netflix_db Query Tool tab. Expected access is schema usage, five readable tables and zero writable tables. The script is safe to repeat. It grants no write privileges.
- **CSV** reads netflix_cleaned.csv, netflix_genres.csv, netflix_countries.csv, netflix_cast.csv and netflix_directors.csv under data/processed. These are local outputs. Deployment requires authorized access to all five files.
- **Connection configuration** uses DB_HOST, DB_PORT, DB_NAME, DB_USER and DB_PASSWORD. Defaults are localhost, 5432, netflix_db and netflix_reader. Windows Credential Manager supplies the local reader password when DB_PASSWORD is absent. Keep secrets out of the synced repository. A hosted configuration requires a separately provisioned reader, matching database objects, private credentials and a trusted certificate. Non-loopback connections use verify-full and optionally DB_SSLROOTCERT. No hosted server has been tested.

Streamlit caches validated data for up to 15 minutes with a two-entry limit. CSV file modification times are part of the key. Call refresh_data() for an immediate refresh after replacing the database contents. Keep the database configuration fixed per application process. The cache is shared across viewers of the same deployment. Filters operate on returned copies.

## Counting and filtering

The Catalogue contains titles, genres, countries, cast and directors. The loader normalizes types, nulls and sort order. It rejects missing tables, required columns, malformed dates or integers, inconsistent duration units, duplicate IDs, duplicate relationships and orphaned credits.

Use Filters and apply_filters from src/analytics.py. Multiple selections within a field are alternatives. Different fields intersect. An empty selection or a None year range leaves that field unrestricted. A selected range is inclusive and excludes unknown years. Use None for the untouched slider so undated titles stay in the default selection. Unknown matches missing country links or classification codes. Search treats the supplied text literally and ignores case.

Countries and genres match through exact relationship labels. After matching, retain all relationships for those IDs. For example, a title credited to both India and Canada appears once in the India selection and retains its Canadian credit. A category ranking then shows the full credits of the selected titles. Percentages for overlapping labels may sum above 100%.

For sparse selections, annual growth needs two adjacent years with all months represented. The opportunity matrix needs four. Hide unavailable comparisons and display the reason. An empty selection returns zero title counts and undefined averages. Filtered strategic observations include a denominator, research question and limitation.

## Verification

From the project root run the following commands. The first runs ordinary tests. The second uses the Phase 1 export and private installer on a disposable PostgreSQL replica. The third checks the configured local server without running grants.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe database/test_phase6.py
.\.venv\Scripts\python.exe database/test_phase6.py --live
```

The tests cover source selection, failure messages, CSV validation, exact data parity, search, filters, distinct counts, cache reuse and Plotly serialization. Browser rendering belongs to the dashboard phase. Standalone Streamlit cache tests use the in-memory cache and may print a no-runtime warning.

## Live verification passed

After the owner applied the grant, the live check confirmed schema access and SELECT on all five tables for netflix_reader, with no insert, update, delete or truncate access. PostgreSQL and CSV matched field for field after normalization across 8,807 titles, 19,323 genre links, 10,012 country links, 64,124 cast links and 6,977 director links.

The six paired filter and KPI comparisons returned identical results in 0.925 seconds total, including 662 titles for India and Dramas, 831 with unknown country and zero for the unmatched search. One standalone run measured 0.628 seconds for CSV, 0.999 seconds for live PostgreSQL and 0.046 seconds for a cached read. These timings exclude browser rendering.
