# Netflix Content Intelligence

**Content strategy and business analytics dashboard** · Kashak Gupta · PostgreSQL, Python, Jupyter, Plotly and Streamlit

**[Open the live dashboard](https://kashakgupta-netflix-content-strategy-analyt-dashboardapp-z2azie.streamlit.app/)** · [Executive summary](reports/executive_summary.md) · [Project report](reports/project_report.md) · [Testing evidence](reports/testing_report.md) · [Interview guide](reports/interview_preparation.md)

**Why did additions fall in 2020?** Among titles retained in this historical catalogue, 2020 had 137 fewer additions than 2019. Movies fell by 140 while TV shows rose by three. A content team could start by checking which film licences expired and which acquisitions changed. The catalogue identifies the shift. Explaining it takes additional evidence.

![Executive Overview showing 8,807 titles, format mix, annual additions and leading production countries](reports/screenshots/desktop.png)

## Questions for a content team

The project turns one catalogue export into a searchable dashboard. It tracks changes in format mix, identifies genres gaining or losing share, and shows how widely production credits are distributed. Each finding leads to a research question that a team could test before committing budget.

| Observation | Decision it informs |
|---|---|
| Movies make up 6,131 of 8,807 entries (69.62%). Series account for 2,676 (30.38%). | Separate formats when comparing acquisition volumes. A series counts once regardless of episode count. |
| Reality TV rose from 56 to 140 additions between 2017–2018 and 2019–2020. Its share rose 1.62 percentage points. | Compare starts and completion rates for similar releases after accounting for promotion and availability. |
| International Movies rose from 1,063 to 1,185 additions yet lost 7.05 percentage points of share. | Check absolute counts and share together before interpreting growth. |
| 1,315 of 7,976 titles with known production countries list several countries. Another 831 lack country data. | Verify missing credits and licensing territories before drawing regional conclusions. |

See the [annual series](results/tables/phase5/annual_mix.csv), [genre calculations](results/tables/phase5/genre_audit.csv) and [13 KPIs](results/tables/phase5/kpis.csv).

## Explore the dashboard

1. Open **Executive Overview**. Select India under Production country and Dramas under Genre. The reference snapshot returns **662 distinct titles**. Multiple choices within one filter match any choice. Different filters must all match.
2. Open **Content Explorer** to search within the selection by title, director or actor. Sort the results and export the matching rows. Reset filters before switching examples.
3. Compare the 2019 and 2020 film and series counts in **Content Trends**, then open **Strategic Insights** to inspect the genre comparison and its exclusions.

| Area | Pages and actual screenshots |
|---|---|
| Catalogue mix and timing | [Executive Overview](reports/screenshots/desktop.png) · [Content Trends](reports/screenshots/trends.png) · [Phone-width overview](reports/screenshots/mobile.png) |
| Content and production | [Genre Intelligence](reports/screenshots/genres.png) · [Global Content Analysis](reports/screenshots/phase8/map_1440.png) · [Audience and Content Profile](reports/screenshots/profile.png) |
| People and titles | [Talent Analytics](reports/screenshots/talent.png) · [Content Explorer](reports/screenshots/explorer.png) |
| Interpretation | [Strategic Insights](reports/screenshots/strategy.png) · [About the Project](reports/screenshots/phase8/about_1440.png) |

## Data and scope

The analysis uses [Netflix Movies and TV Shows by Shivam Bansal on Kaggle](https://www.kaggle.com/datasets/shivamb/netflix-shows). The file `netflix_titles.csv` has 12 columns and 8,807 rows. The latest addition is September 25, 2021. Ten titles have no addition date. Full-year comparisons exclude partial 2021. A month with observations does not establish that every acquisition was captured.

A catalogue entry is one `show_id`. Genre and country labels overlap. Production origin differs from viewing territory. Maturity codes describe content. The snapshot has no removal history, viewing, subscriber, cost or revenue data, so it cannot establish demand, demographics, profitability or a complete acquisition history.

## Architecture

```mermaid
flowchart TD
  A["Raw CSV · 12 fields"] --> B["PostgreSQL · raw titles"]
  B --> C["SQL validation, views and business queries"]
  C --> D["SQLAlchemy and psycopg2 · read-only access"]
  D --> E["Python and Jupyter · understand, clean and engineer features"]
  E --> F["Five processed CSV files"]
  C --> G["SQL cleaning · five PostgreSQL tables"]
  F --> H["Exploratory analysis · notebook 03"]
  H --> I["Business intelligence · notebook 04"]
  G --> J["Validated loader and shared metrics"]
  F --> J
  I -. KPI definitions .-> J
  J --> K["Streamlit · nine interactive pages"]
  K --> L["Recommendations and research questions"]
```

SQL and Python implement parallel cleaning paths. The loader validates both formats. [Database design and counting rules](reports/project_report.md#database-design) explain how the results are reconciled.

| Directory | Contents |
|---|---|
| `data/raw` and `data/processed` | The raw input stays local. Five reviewed CSV extracts support the dashboard. See [data and asset notices](THIRD_PARTY_NOTICES.md). |
| [database](database/) | PostgreSQL scripts, comparison utilities and validation |
| [notebooks](notebooks/) | Four executed notebooks in workflow order |
| [src](src/) | Connections, preprocessing, analytics, chart builders and cache |
| [dashboard](dashboard/) and [.streamlit](.streamlit/) | Application, page modules, styling and theme |
| [results](results/) | Analytical tables, figures and local map boundaries |
| [reports](reports/) and [tests](tests/) | Findings, screenshots, test evidence and automated checks |

## Run locally on Windows

For the hosted configuration and a CSV-only launch, see [deployment instructions](reports/deployment.md). The dashboard can run from the five included files without a database. Reproducing the notebooks also requires the raw data and PostgreSQL.

Use PowerShell from the project root. The existing configured workspace already has Python 3.12, a virtual environment and a verified PostgreSQL database. **Skip installation there.** If the app is already running, open [localhost on port 8501](http://localhost:8501). Otherwise run the following.

```powershell
$python = '.\.venv\Scripts\python.exe'
$env:DATA_SOURCE = 'postgres'
& $python -m streamlit run dashboard/app.py
```

Use the local URL printed by Streamlit. Stop the app with Ctrl+C before changing modes. For file-only use, set `$env:DATA_SOURCE = 'csv'` and run the same launch command. CSV mode requires all five files listed in the [data model](reports/project_report.md#database-design). The map also needs `src/country_codes.csv` and `results/graphs/world_50m.json`. A database error is shown explicitly. The app never switches sources automatically.

### New machine

Use Python 3.12 and PostgreSQL 18 with its command-line tools for the full workflow. The tested versions were Python 3.12.4 and PostgreSQL 18.4. Install the [pinned dependencies](requirements.txt) in a new environment.

```powershell
python -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
& $python -m pip check
& $python -m ipykernel install --sys-prefix --name netflix-strategy --display-name 'Python (Netflix Strategy)'
```

Obtain the source file from the dataset link above under its applicable terms. Save the original as `netflix_titles.csv` in the project root. Create the working copy once. The validation script compares these two files.

```powershell
New-Item -ItemType Directory -Force -Path data/raw | Out-Null
if (!(Test-Path data/raw/netflix_titles.csv)) {
    Copy-Item -LiteralPath .\netflix_titles.csv -Destination data/raw/netflix_titles.csv
}
Get-FileHash .\netflix_titles.csv, .\data\raw\netflix_titles.csv
```

The reference SHA-256 is `DF1F4AD2027A5A14C3A33932EF0D4054565FF88ADF92B7F263601B70FDC6F3F3`. A different file may give different results.

### Fresh PostgreSQL installation only

Use a new local cluster with no `netflix_db` or `netflix_reader`. For an existing database, inspect it with [the read-only inventory](database/inspect_existing.sql) and see [the legacy import notes](reports/phase1_sql.md). The original workspace already has its correction view and grants.

On a fresh cluster, run the following with an administrator account. Adjust the binary directory if necessary. The [setup script](database/fresh_setup.psql) uses psql's client-side CSV import. Run from the project root. It rejects an existing Netflix table, schema or reader. Its steps commit separately. If a step fails, inspect the failure and existing objects before retrying.

```powershell
$pg = 'C:\Program Files\PostgreSQL\18\bin'
& "$pg\createdb.exe" -h localhost -U postgres -E UTF8 -T template0 netflix_db
if ($LASTEXITCODE) { throw 'Database creation failed. Check for an existing database.' }
& "$pg\psql.exe" -X -h localhost -U postgres -d netflix_db -f database/fresh_setup.psql
if ($LASTEXITCODE) { throw 'Inspect the setup error before continuing.' }
& "$pg\psql.exe" -X -h localhost -U postgres -d netflix_db -c '\password netflix_reader'
```

Set a private password for the newly created reader at the prompt. Expect **5 readable and 0 writable** cleaned tables. The reader also needs SELECT on `netflix_bi.source_titles` and `netflix_bi.summary`. The dashboard and notebooks use the reader. Run [business queries](database/business_queries.sql) separately as the owner or an analyst with access to the other views.

The [connection settings](.env.example) default to `localhost`, port `5432`, `netflix_db` and `netflix_reader`. The original Windows account uses Credential Manager. On another machine, supply the reader password privately in the PowerShell session used to launch Python.

```powershell
$env:DB_PASSWORD = (Get-Credential -UserName netflix_reader -Message 'Local PostgreSQL reader').GetNetworkCredential().Password
```

Keep secrets out of files, command history, notebooks and screenshots. Close that session when finished.

### Run the notebooks

The first two notebooks require PostgreSQL even when the dashboard will use CSV. Use `& $python -m notebook` and select **Python (Netflix Strategy)**, or run all four from PowerShell. The command writes executed copies to `results`. Notebook cells regenerate processed files, tables and charts. Use a separate working copy if preserving an earlier run.

```powershell
New-Item -ItemType Directory -Force -Path results | Out-Null
foreach ($book in Get-ChildItem notebooks/*.ipynb | Sort-Object Name) {
    & $python -m nbconvert --execute --to notebook --ExecutePreprocessor.kernel_name=netflix-strategy --ExecutePreprocessor.timeout=240 --output-dir=results $book.FullName
    if ($LASTEXITCODE) { throw "Notebook failed: $($book.Name)" }
}
```

1. [Understand the data](notebooks/01_Data_Understanding.ipynb) and compare PostgreSQL with the CSV.
2. [Clean and prepare](notebooks/02_Data_Cleaning.ipynb) the title file and four relationship files.
3. [Explore the catalogue](notebooks/03_Exploratory_Data_Analysis.ipynb) with pandas, NumPy, Matplotlib, Seaborn and Plotly.
4. [Calculate business metrics](notebooks/04_Business_Insights.ipynb) and compare genre shares.

### Verify results

```powershell
$env:DASHBOARD_TEST_SOURCE = 'csv'
& $python -m pytest -p no:cacheprovider
& $python -m database.validate_phase8
$env:DASHBOARD_TEST_SOURCE = 'postgres'
& $python -m pytest tests/test_dashboard_app.py -p no:cacheprovider
```

The first command after setting the mode uses local processed data. The next checks the reference snapshot against live SQL and notebook outputs. The last repeats the app tests with PostgreSQL. The [deployment checks](reports/testing_report.md) passed 25 tests and four PostgreSQL reruns. All nine hosted pages loaded the processed CSV data in a signed-out browser. PostgreSQL remains the default for local development.

## Next research steps

Add removal dates and licensing territories to reconstruct availability over time. Link viewing, promotion and cost data to evaluate the genre hypotheses. Test keyboard navigation and physical mobile devices before a wider release.

**Developer** · Kashak Gupta. Independent educational portfolio project. No affiliation with Netflix.
