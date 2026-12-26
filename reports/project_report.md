# Netflix Content Strategy & Business Analytics Dashboard

**Project report · Kashak Gupta**

[Setup and architecture diagram](../README.md#architecture) · [Executive summary](executive_summary.md) · [Validation evidence](testing_report.md)

## The decision

A content planner reviewing a smaller 2020 intake needs to know where to investigate first. Did both formats slow down? Did individual genres keep pace with the catalogue? Which comparisons rely on incomplete metadata?

The clearest place to start is film licensing. Among catalogue entries still visible in this snapshot, film additions fell by 140 and series rose by three. Those movements explain the net decrease of 137. They leave the causes open. The next decision is which contracts, releases and viewing records to review before changing an acquisition budget.

This project has three objectives. Reconcile the source with the database, measure changes in catalogue composition on consistent terms, and let a reviewer reproduce each result in a notebook or inspect the underlying titles in Streamlit.

## Dataset and observation window

[Shivam Bansal's Netflix Movies and TV Shows dataset](https://www.kaggle.com/datasets/shivamb/netflix-shows) supplies 8,807 entries with 12 fields each. Each row identifies a title, format, director, cast, production countries, addition date, release year, maturity rating, duration, genre labels and description alongside its catalogue ID.

Release years run from 1925 to 2021. Recorded additions run from January 2008 through September 25, 2021. The analysis separates three questions.

| Question | Unit and denominator |
|---|---|
| What was present? | All 8,807 distinct IDs, including ten without a date |
| What was added in a given year? | Distinct IDs assigned to that year among 8,797 dated titles |
| How long after release was it added? | 8,783 titles with nonnegative calendar-year differences |

The snapshot omits removals. Older additions may have disappeared before data collection. A year with twelve represented months qualifies for comparisons, although that alone cannot show full coverage.

## System architecture

PostgreSQL stores the raw import, analytical views and five cleaned tables. Python reads the database through SQLAlchemy and psycopg2. Pandas and NumPy support feature engineering and aggregation. Four Jupyter notebooks record intermediate checks and interpretation. Matplotlib and Seaborn produce static figures. Plotly provides interactive charts in the analytical files and Streamlit dashboard.

Two processing paths make disagreement visible. SQL builds the cleaned database tables from the views. Python independently prepares CSVs from the source view. The loader standardizes types and ordering so the tests can compare every field. The dashboard reads one explicitly selected source at a time. See the [data flow](../README.md#architecture).

## Database design

`public.netflix_titles` holds the import. The CSV's `cast` column is called `casts` in this table. The `netflix_bi` schema contains a source view and nine analytical views. The application reads the following relations under `netflix_clean`.

| Table | Key | Rows | Python export |
|---|---|---:|---|
| `netflix_cleaned` | `show_id` | 8,807 | `netflix_cleaned.csv` |
| `title_genres` | `show_id, genre` | 19,323 | `netflix_genres.csv` |
| `title_countries` | `show_id, country` | 10,012 | `netflix_countries.csv` |
| `title_cast` | `show_id, actor` | 64,124 | `netflix_cast.csv` |
| `title_directors` | `show_id, director` | 6,977 | `netflix_directors.csv` |

Each relationship has a composite primary key and a foreign key to the cleaned title. A film credited to two countries and three genres yields two country rows and three genre rows. Joining those tables directly produces six combinations. Counting rows after that join would inflate the film total. Filtering by ID first and counting distinct IDs per group avoids that error.

### SQL methodology

An initial inventory found the expected row count in an existing PostgreSQL import. A field comparison then identified 769 missing quotation marks in 360 fields across 357 IDs. The original import was preserved. A correction view restores the CSV value only where removing its quotes exactly reproduces the stored field. The [import investigation](phase1_sql.md) records how the view was verified. A [fresh install](../database/fresh_setup.psql) uses a direct source view because its CSV import already preserves quotes.

The [23 business queries](../database/business_queries.sql) use grouped counts, conditional aggregates, common table expressions and window functions. The annual query constructs a calendar and uses `LAG` to compare adjacent years. The reporting layer additionally checks observed months before displaying year-over-year growth. The initial SQL views profile the import. The final scorecard uses the cleaned fields, including the recovered movie runtimes.

This example reproduces the format comparison using the reader account.

```sql
SELECT year_added,
       COUNT(DISTINCT show_id) FILTER (WHERE type = 'Movie') AS movies,
       COUNT(DISTINCT show_id) FILTER (WHERE type = 'TV Show') AS series,
       COUNT(DISTINCT show_id) AS titles
FROM netflix_clean.netflix_cleaned
WHERE year_added IN (2019, 2020)
GROUP BY year_added
ORDER BY year_added;
```

### Python integration and cleaning

[The connection module](../src/database.py) builds a SQLAlchemy engine with the psycopg2 driver and a read-only session. The dashboard loader reads all five tables in one repeatable-read transaction and checks format counts against `netflix_bi.summary`. Credentials come from private configuration or the local Windows credential store.

The [preprocessing module](../src/preprocessing.py) produces 35 title fields. The [cleaning audit](phase3_cleaning.md) explains the main choices.

| Issue | Treatment and consequence |
|---|---|
| Possible duplicate works | No exact duplicate rows were found. Two records for *Consequences* have matching descriptive fields after trimming. Both distinct IDs remain flagged pending identity evidence. |
| Multiple labels | Split each field separately, trim whitespace, discard empty tokens and keep each ID and label together once. Preserve the first encountered order. |
| Missing credits | Keep 2,634 unknown directors, 825 unknown casts and 831 unknown production origins missing. Unknown credits add no invented names to rankings. |
| Mixed duration units | Store movie minutes and series seasons separately. Three movies had explicit runtimes in the rating field and empty durations. Moving 74, 84 and 66 minutes restored all durations and left seven ratings missing. |
| Dates and delay | Derive month, quarter, year, decade and signed addition delay. Flag 14 negative gaps and exclude them from average age. Retain 3,241 same-year additions as zero. |
| Derived categories | Group maturity codes and duration bands, count genres and countries, and flag co-productions when at least two countries are recorded. Missing origin leaves the flag unknown. |

## Exploratory findings

### The 2020 decrease was concentrated in films

| Addition year | Movies | Series | Total | Movie share |
|---|---:|---:|---:|---:|
| 2018 | 1,237 | 412 | 1,649 | 75.02% |
| 2019 | 1,424 | 592 | 2,016 | 70.63% |
| 2020 | 1,284 | 595 | 1,879 | 68.33% |

Growth in 2020 was `(1,879 − 2,016) / 2,016 = −6.80%`. The 1,498 entries dated 2021 cover only nine months. Comparing them directly to 2020 would confound volume with observation time.

![Recorded additions by year, highlighting the 2019 peak and partial years](../results/graphs/yearly_content_additions.png)

### Production credits and geographic reach

The United States appears on 3,690 titles, India on 1,046 and the United Kingdom on 806. The five leading countries account for **63.72% of country credits**. A different calculation finds **70.93% of known-origin titles** list at least one of those countries. The first measure divides credits by 10,012 assignments. The second counts 5,657 distinct IDs out of 7,976. Use the first for concentration and the second for coverage.

The map displays 119 of 122 labels. East Germany, West Germany and the Soviet Union remain in the tabular results to avoid assigning historical credits to modern borders. Production location alone says nothing about where a title was available to stream.

![Geographic distribution of the leading production credits](../results/graphs/top_10_countries.png)

### Runtime, maturity and content mix

Movies average 99.56 minutes. Series average 1.76 seasons, with 1,793 single-season entries. These units cannot be combined into a viewing-hours estimate without episode lengths. The largest derived maturity group is Adult, with 4,009 titles (45.52%). These labels describe the catalogue and provide no evidence about the ages of viewers.

## Business intelligence and research priorities

The [scorecard](../results/tables/phase5/kpis.csv) reports 13 measures. The [genre analysis](../results/tables/phase5/genre_audit.csv) compares 2017–2018 with 2019–2020. These are the latest adjacent two-year windows with observations in all 48 months.

Total additions rose from 2,837 to 3,895, an increase of 37.29%. A genre gained share if its additions grew faster than this benchmark. The analysis required at least 20 baseline titles and at least one in each earlier year. The median snapshot size among eligible labels was 370. Of 42 labels, 33 qualified and 20 gained share. The [sensitivity check](../results/tables/phase5/sensitivity.csv) admitted 41 labels at a minimum of 10 and 29 at a minimum of 30. The threshold is an analytical choice.

![Eligible genres by catalogue size and change in additions, with median size and growth benchmarks](../results/graphs/content_opportunity_matrix.png)

| Genre | Earlier | Later | Share change | Next question |
|---|---:|---:|---:|---|
| International Movies | 1,063 | 1,185 | −7.05 pp | Which production regions account for the slower growth? |
| Documentaries | 373 | 306 | −5.29 pp | Did fewer contracts start or more titles expire? |
| Reality TV | 56 | 140 | +1.62 pp | Did viewing rise with supply after accounting for promotion? |
| Anime Series | 33 | 88 | +1.10 pp | Does the change hold across regions and release cohorts? |

Each percentage-point change subtracts the earlier fraction of all additions from the later fraction. International Movies grew by 122 titles, yet its share fell from 37.47% to 30.42%. Its count grew more slowly than total additions. A title can carry several labels, so genre shares need not sum to 100%.

### Recommended sequence

1. **Review the film cohort first.** Match 2019 and 2020 titles to acquisition, renewal and expiry dates. Separate the effect of new supply from titles missing because they left the service.
2. **Check metadata before selecting markets.** Resolve missing country credits and add licensing territories and languages. Recompute rankings and record whether the shortlist changes.
3. **Test smaller growing labels.** Compare starts, completion rates and cost per completed view for matched titles in the same release window, territory and promotion tier. The current dataset cannot determine a return on investment.

## Dashboard implementation

The [Streamlit entry point](../dashboard/app.py) shares seven controls across nine pages. Values within a control use OR. Different controls use AND. Restricting year added excludes undated entries. The selected IDs retain their other credits, so a co-production can still appear under a second country.

The [cache](../src/dashboard_cache.py) keeps validated data for up to 900 seconds and includes CSV modification times in its file-mode key. Filtering happens after loading. Explorer applies literal, case-insensitive search, sorts records and downloads the selection. Empty selections provide a reset path. The strategic comparison requires four consecutive years with observations in every month of the filtered data.

![Content Explorer with a single matching title and export control](screenshots/explorer.png)

## Verification and limits

The [testing report](testing_report.md) records 23 passing tests, four successful dashboard reruns against live PostgreSQL and 34 executed notebook code cells. All five cleaned tables, annual counts, rankings and 13 KPIs agreed. Browser checks covered nine pages at desktop and phone widths in both modes. Physical devices, comprehensive accessibility testing, other browsers and production load remain outside the verified scope.

A later implementation could track title availability over time, use stable person identifiers to separate namesakes and link viewing activity to licensing costs. Any commercial recommendation would need that additional evidence.

## Conclusion

The format breakdown gives a concrete starting point for investigation. The film cohort accounts for the entire net decline between 2019 and 2020, while the genre comparison shows why volume and relative share can move in opposite directions. The most useful follow-up is to reconcile title histories before inferring a change in audience preferences.

## References and reproducible evidence

- [Dataset source and attribution](https://www.kaggle.com/datasets/shivamb/netflix-shows)
- [Source audit notebook](../notebooks/01_Data_Understanding.ipynb) and [cleaning notebook](../notebooks/02_Data_Cleaning.ipynb)
- [Exploratory analysis notebook](../notebooks/03_Exploratory_Data_Analysis.ipynb) and [12 analytical questions](phase4_eda.md)
- [Business insights notebook](../notebooks/04_Business_Insights.ipynb), [annual mix](../results/tables/phase5/annual_mix.csv) and [interactive genre matrix](../results/graphs/content_opportunity_matrix.html)
- [Dashboard screenshots and launch instructions](../README.md)
