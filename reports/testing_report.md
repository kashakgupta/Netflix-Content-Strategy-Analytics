# Phase 8 testing report

**Local validation passed on 26 December 2026.** The final suite passed 23 of 23 tests. The four dashboard tests passed again with live PostgreSQL. No failing tests remain. These results cover this Windows environment, Python 3.12.4 and the historical 8,807-title snapshot.

## Source and metric checks

Run `python -m database.validate_phase8` from the project root in the project environment. The script uses a read-only database connection. It checks the supplied snapshot, so the fixed counts should be reviewed for a future dataset.

| Check | Observed result |
|---|---|
| Source preservation | The root CSV and raw copy matched byte for byte. The first notebook compared the corrected SQL source with the CSV. |
| Title integrity | 8,807 rows and unique IDs before and after cleaning. No exact duplicate rows. 6,131 movies and 2,676 shows. |
| Dates and elapsed years | 8,797 dates parsed. Ten undated titles stay out of annual counts. The delay calculation excluded 14 negative gaps and retained 3,241 same-year additions. |
| Durations | Every movie minute and series season count matched the source. Three explicit minute values moved from rating to duration, leaving seven ratings missing. |
| Missing credits | 831 titles lack a country, 825 lack cast and 2,634 lack a director. Missing credits create no synthetic relationships. |
| Distinct relationships | All 19,323 genre, 10,012 country, 64,124 cast and 6,977 director pairs matched independent splits of the raw fields. No repeated or orphaned pairs. |
| PostgreSQL and CSV | Five normalized tables matched field for field. All 42 genre, 122 country, 36,439 actor and 4,993 director counts matched SQL distinct-ID counts. |
| Annual additions | All 14 observed years matched for totals, movies, shows and months represented. The snapshot ends in September 2021. |
| Business metrics | All 13 Python KPIs matched SQL and the saved six-decimal scorecard. The 2020 comparison used 1,879 additions against 2,016 in 2019, a decline of 6.80%. |

## Notebook reproduction

Ran unmodified notebook copies in filename order in an isolated temporary workspace with the project kernel and a link to the existing virtual environment. Only source modules, the raw input and map boundary files were supplied as inputs. Fresh kernels executed each notebook. Existing notebook files and reports were preserved.

```powershell
python -m nbconvert --execute --to notebook --ExecutePreprocessor.kernel_name=netflix-strategy --ExecutePreprocessor.timeout=240 --output-dir=executed notebooks/*.ipynb
```

| Notebook | Code cells | Output objects |
|---|---:|---:|
| Data understanding | 9 | 21 |
| Data cleaning | 6 | 19 |
| Exploratory analysis | 13 | 65 |
| Business insights | 6 | 18 |

All 34 cells executed in sequence with outputs and no cell errors. The four files passed nbformat validation and source comparison. The 57 processed and analytical CSVs matched byte for byte. All 29 PNG charts matched in RGB pixels. Three interactive HTML files matched after normalizing generated UUIDs.

## Dashboard checks

The final commands used the project virtual environment.

```powershell
$env:DASHBOARD_TEST_SOURCE = 'csv'
python -m pytest
$env:DASHBOARD_TEST_SOURCE = 'postgres'
python -m pytest tests/test_dashboard_app.py --tb=short -p no:cacheprovider
```

- **Full suite** passed 23 tests in 76.56 seconds. Coverage includes conflicting IDs, invalid dates and units, empty results, zero denominators, co-productions, missing fields, source errors and caching. A controlled three-title case checks that multiple matching credits count once and preserve other credits.
- **Live dashboard** passed the same four Streamlit tests in 59.83 seconds. Both runs checked all nine pages, all seven sidebar controls together, title, actor and director searches, the mix chart count, reset, unknown countries and empty selections. India plus Dramas yielded 662 distinct titles.
- **Edge** rendered nine pages in each mode at 1,440 × 970 and 390 × 844, covering 36 page, source and width combinations. Checked page and main-container widths, chart counts, exceptions and selected Plotly text bounds. Reviewed visual samples for spacing, contrast and readability. The sidebar link opened Explorer. In both modes the actual download for *Dick Johnson Is Dead* contained one row with 11 columns.
- **Launch** used the running PostgreSQL app at [localhost on port 8501](http://localhost:8501) and a temporary CSV app launched with `DATA_SOURCE=csv` and `python -m streamlit run dashboard/app.py --server.port 8518 --server.address localhost --server.headless true`. Both health endpoints responded. The CSV server was stopped after testing. Port 8501 remained healthy.

## Issues and fixes

1. The first run passed 21 tests and hit one setup error. Windows denied access to pytest's default temporary directory. A fresh base directory gave 22 passes. The missing-file test now simulates a file read failure directly. Adding the controlled filter case brought the total to 23. The final standard run warned about writing the optional pytest cache. Use `-p no:cacheprovider` to skip caching.
2. At phone width the vertical legend squeezed the map and the workflow text extended past its box. Moved the legend below the map and wrapped the workflow. Both pages passed repeat checks at both widths in both modes. See the updated [mobile map](screenshots/phase8/map_390.png), [desktop map](screenshots/phase8/map_1440.png), [mobile workflow](screenshots/phase8/about_390.png) and [desktop workflow](screenshots/phase8/about_1440.png).
3. Jupyter reported its Windows selector-thread fallback. A local server log also recorded a connection reset during browser checks. All notebook outputs, browser runs, downloads and final health checks succeeded.

## Community Cloud verification · 27 December 2026

The initial deployment reached the local PostgreSQL default and requested a password. The updated loader selects CSV by default for the hosted checkout under `/mount/src/`. A regression test fails if this mode tries to construct a database engine. All five public GitHub CSV files matched the validated local files byte for byte. The extended suite passed 25 tests and four PostgreSQL dashboard reruns. A read-only comparison matched all five tables and six selections across both modes.

In a signed-out Edge session, all nine [hosted pages](https://kashakgupta-netflix-content-strategy-analyt-dashboardapp-z2azie.streamlit.app/) reported Processed CSV. The seven chart pages rendered 36 Plotly charts with data, plus the embedded production map. Explorer showed 8,807 titles and About reported 35 cleaned fields. The overview showed 6,131 movies and 2,676 series.

## Remaining limits

Edge used resized desktop viewports. Physical touch devices, other browsers, keyboard and screen-reader accessibility, exhaustive hover and selection behavior, and load testing remain unverified. This historical snapshot supports catalogue comparisons only.
