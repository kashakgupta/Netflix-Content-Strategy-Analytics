# Interview guide · Netflix Content Intelligence

[Dashboard walkthrough](../README.md#explore-the-dashboard) · [Project report](project_report.md) · [Test results](testing_report.md)

## A 45-second introduction

> I built a dashboard to investigate changes in a historical Netflix catalogue. I checked 8,807 title records against PostgreSQL, cleaned the metadata in Python and created a nine-page Streamlit app. My main question was what changed between 2019 and 2020. The snapshot showed 137 fewer additions overall, but the two formats moved in different directions. Movies fell by 140 and series rose by three. That led me to recommend reviewing film acquisitions and expiring licences. I would need contract and viewing records to explain the cause or make a spending decision.

Adapt the wording to your own experience. Be ready to open the code and explain a calculation. Describe the project as an independent analysis of a public historical dataset.

## A three-minute demonstration

| Time | Action | Point to make |
|---|---|---|
| 0:00–0:30 | Reset **Executive Overview**. Show 8,807 titles and the format split. | Each series counts once, regardless of length. Movies account for 69.62% of entries. |
| 0:30–1:00 | Select India and Dramas in the sidebar. Open **Content Explorer**. | The same 662 IDs carry through. Search for `kher` under Actor, show the filtered export, then reset. |
| 1:00–1:40 | Open **Content Trends** and expand the annual figures. | Compare 2,016 additions in 2019 with 1,879 in 2020. Explain why September 2021 is a partial endpoint. |
| 1:40–2:20 | Open **Strategic Insights** and inspect genre counts. | International Movies gained 122 additions while losing 7.05 percentage points of share. The whole catalogue grew faster across these two-year windows. |
| 2:20–3:00 | Open the [testing report](testing_report.md) and the [SQL comparison](../database/validate_phase8.py). | The two data paths agreed on every cleaned table and all 13 KPIs. Explain what data would be needed for the next decision. |

If the app is unavailable, use the [actual overview](screenshots/desktop.png), [trend page](screenshots/trends.png) and [opportunity matrix](../results/graphs/content_opportunity_matrix.png). The screenshots show recorded results. They cannot demonstrate live interactions.

## Technical questions and answers

### 1. Why combine PostgreSQL, Python and Jupyter?

PostgreSQL gives me a stable source, constraints and reusable SQL views. Python makes it easy to parse inconsistent fields, calculate metrics and build charts. Jupyter shows the steps and intermediate checks behind each result. I kept reusable functions in [src](../src/) so the dashboard and notebooks can share calculations.

### 2. How does Python connect to the database?

[The database module](../src/database.py) creates a SQLAlchemy engine using psycopg2. The local reader has SELECT access to two views and five cleaned tables. Its password comes from private configuration. The app reads the five tables in a single read-only, repeatable-read transaction. That keeps the reads consistent if data changes mid-load.

### 3. What was the most important data quality issue?

The original import had the right number of rows, yet 357 titles had lost 769 double quotes across 360 fields. I compared fields by ID, preserved the original table and used a guarded correction view. The correction applies only if removing quotes from the CSV value reproduces the stored value. Then I compared the corrected records with the source again. [Evidence](phase1_sql.md)

### 4. How did you handle duplicates and missing values?

I checked exact rows and IDs separately. An identical repeated row can be collapsed. Conflicting rows using the same ID trigger an error. Two *Consequences* entries have distinct IDs but matching descriptive fields after trimming. I retained both with a review flag. I kept missing people and countries null. The UI can display Unknown without adding a fictional country to the rankings.

### 5. What did you do with mixed duration units and dates?

I separated movie minutes from series seasons. Three movies had missing durations and explicit minute values in the rating column. I moved those values, leaving the ratings unknown. Ten titles lacked addition dates, so I kept them in catalogue totals and excluded them from time series. For the average delay, I also excluded 14 negative gaps and retained same-year additions as zero. [Cleaning decisions](phase3_cleaning.md)

### 6. How do you avoid counting a title multiple times?

Imagine one movie with two countries and three genres. A direct join creates six rows. I store a unique pair for each title and country, and another for each title and genre. I select IDs first, then count each ID once within the group. The movie contributes one to the catalogue and one to each of its three genre counts. The sum of genre counts can exceed the total.

### 7. How did you write the SQL?

I grouped records at the level needed for the question. The [annual query](../database/business_queries.sql) builds a calendar, groups additions by year and uses `LAG` to retrieve the previous total. `NULLIF` protects division by zero. For a simpler live example, use the [format comparison](project_report.md#sql-methodology) and explain why `year_added` differs from `release_year`.

### 8. Can you calculate a KPI without the dashboard?

| Metric | Calculation | Interpretation |
|---|---|---|
| Movie share | 6,131 ÷ 8,807 = 69.62% | Share of catalogue IDs |
| 2020 growth | (1,879 − 2,016) ÷ 2,016 = −6.80% | Change relative to 2019 |
| Co-production rate | 1,315 ÷ 7,976 = 16.49% | Share among titles with a recorded origin |
| Movie share change | 68.33% − 70.63% ≈ −2.30 percentage points | Shift in the mix of additions |

A zero denominator makes a percentage undefined. I display a missing value in that case. I also avoid reporting annual growth unless both adjacent years have observations in all twelve months.

### 9. How do the seven filters interact?

Content type, production country, genre, release year, year added, maturity rating and classification group work together. India or Canada matches either country. Adding Dramas requires a matching genre as well. A title matching both countries still counts once. The selected titles keep all their credits, which explains why another production country can appear in the breakdown. [Filter code](../src/analytics.py)

### 10. How does the dashboard respond to a change?

Streamlit reruns the page when a filter changes. The loader caches validated data for up to 15 minutes. It also checks file modification times in CSV mode. The app applies the current filters to the selected source and recalculates charts and KPIs. If nothing matches, it explains how to reset. If PostgreSQL fails, the app shows an error so the user knows the source is unavailable.

### 11. How can a genre grow and still lose share?

International Movies went from 1,063 of 2,837 additions to 1,185 of 3,895. The count grew by 11.48%, while total additions grew by 37.29%. Its share fell from 37.47% to 30.42%. I compare both measures because they answer different questions.

### 12. Why choose 20 titles for the opportunity matrix?

Small starting counts can make percentage changes look dramatic. I required at least 20 baseline additions with representation in both 2017 and 2018. That left 33 eligible labels, of which 20 gained share in 2019–2020. Changing the threshold to 10 or 30 yielded 41 or 29 eligible labels. The choice changes coverage and should be explained as a screening rule. [Sensitivity results](../results/tables/phase5/sensitivity.csv)

### 13. How did you validate the dashboard?

I compared raw and cleaned IDs, independently split the four relationship fields, matched SQL and Python outputs and executed all four notebooks from fresh kernels. The full suite passed 23 tests. I repeated four dashboard tests against live PostgreSQL. Browser checks covered both sources at two screen widths, including a real CSV download. The smaller width was emulated in Edge. Testing on physical phones remains open.

### 14. What can the dashboard tell you about demand?

It shows what was present in the historical catalogue. It cannot identify what viewers watched, why a licence changed, who the viewers were or whether a genre was profitable. A maturity rating classifies a title. A production country identifies an origin. Neither gives the location or age of the audience.

### 15. What would you build next?

I would first add licensing start and end dates by territory so I could reconstruct active catalogues over time. Then I would compare starts, completions and costs for similar releases with comparable promotion. With much larger data, I would measure query and rendering time before deciding which aggregations to move into PostgreSQL.

## A closing question for the interviewer

> If your team saw a fall in film additions, which evidence would you check first to separate a change in acquisition strategy from expiring rights?
