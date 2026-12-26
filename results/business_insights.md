# Netflix Content Intelligence | Portfolio research

Kashak Gupta · Historical snapshot · [Executive summary](../reports/executive_summary.md) · [Executed analysis](../notebooks/04_Business_Insights.ipynb)

## What changed in the portfolio?

Movies make up 69.62% of the snapshot. Their share of additions fell from 75.02% in 2018 to 68.33% in 2020. Between 2019 and 2020, additions fell by 137 titles. Movies fell from 1,424 to 1,284 while series rose from 592 to 595. The decline was concentrated in films. These figures only include titles retained in the historical dataset.

![Series and international co-production trends](graphs/portfolio_history.png)

## Scorecard and metric definitions

The [13 calculated KPIs](tables/phase5/kpis.csv) use distinct catalogue IDs. Two matching descriptions for *Consequences* have separate IDs and remain flagged. Ten undated titles contribute to the snapshot, but cannot be assigned to a year.

| Measure | Result | Basis |
|---|---:|---|
| Titles | 8,807 | Distinct IDs |
| Movies | 6,131 | IDs classified as Movie |
| Series | 2,676 | IDs classified as TV Show |
| Movie share | 69.62% | 6,131 / 8,807 |
| Series share | 30.38% | 2,676 / 8,807 |
| Production labels | 122 | Distinct known country labels, including historical territories |
| Genres | 42 | Distinct editorial categories |
| Mean movie duration | 99.56 min | 6,131 valid runtimes, including three recovered values |
| Mean series length | 1.76 seasons | 2,676 valid season counts |
| 2020 additions | 1,879 | Latest year with all months represented |
| 2020 growth | −6.80% | Change of −137 divided by 2,016 additions in 2019 |
| Co-productions | 1,315 | IDs with at least two recorded countries |
| Mean addition delay | 4.70 years | 8,783 nonnegative calendar-year differences |

The [annual table](tables/phase5/annual_mix.csv) divides each format count by that year's additions. Growth requires adjacent years with 12 observed months each and a positive prior total. Undefined values stay blank. 2021 ends on September 25. Full month coverage cannot guarantee that every title ever added appears here.

## Geography and maturity

The United States, India, United Kingdom, Canada and France account for 63.72% of 10,012 country assignments. Counting their combined reach once per title gives 5,657 of 7,976 known-origin titles (70.93%). The two percentages differ because their denominators answer different questions. Among the 122 labels, 38 appear on one title each, including Albania and Angola. Another 831 titles lack a country.

The US spans all 42 genre labels. Canada spans 37 on 445 titles and Australia spans 36 on 160. Among countries with at least 100 titles, Australia has the lowest genre concentration index (0.0536). The 100-title floor reduces the influence of sparse samples. A label's leading genre share divides linked genre titles by that country's unique titles. Shared productions appear in each applicable country.

The [historical comparison](tables/phase5/geography_history.csv) shows 52 production labels in 2016, 82 in 2018 and 76 in 2020. Multi-country titles accounted for 71 of 410 known-origin additions in 2016 (17.32%) and 282 of 1,771 in 2020 (15.92%). Counts rose while the proportion fell. Country coverage divides known-origin entries by all additions that year. It fell to 76.10% in partial 2021, another reason to avoid broad comparisons.

The [maturity groups](tables/phase5/maturity.csv) cover Adult (4,009), Teen (2,650), Family (1,411), Children (647) and Unclassified (90). Each percentage uses all 8,807 titles. The labels combine rating systems for descriptive analysis and cannot identify actual audience ages.

## Opportunity matrix

[Open the interactive chart](graphs/content_opportunity_matrix.html) · [Qualified labels](tables/phase5/opportunity_matrix.csv) · [Exclusions](tables/phase5/excluded_genres.csv) · [All labels](tables/phase5/genre_audit.csv)

![Genre size and growth](graphs/content_opportunity_matrix.png)

Compare additions in 2017–2018 and 2019–2020. These equal windows contain 2,837 and 3,895 distinct additions. Position along the logarithmic horizontal axis represents snapshot titles. Snapshot penetration divides a genre's full title count by 8,807. Position along the vertical axis represents the change in genre additions divided by its earlier count. A title can carry several labels.

- **Eligibility.** Require at least 20 baseline titles and presence in both earlier years. A single extra recent title changes growth by five percentage points at a baseline of 20. Zero baselines give undefined growth. All nine exclusions in this run fall below the floor.
- **Size.** The eligible median is 370 snapshot titles. This includes undated and partial-year records. Labels at the median enter the larger group. Size describes the snapshot and cannot serve as a historical forecasting input.
- **Direction.** Growth above 37.29% means a label gained share of additions. The exact benchmark uses the increase of 1,058 over 2,837. Share change subtracts the label's earlier share of 2,837 from its later share of 3,895 and is expressed in percentage points. Flat or losing share includes labels with positive count growth below the benchmark.
- **Sensitivity.** [Varying the baseline](tables/phase5/sensitivity.csv) from 10 to 20 to 30 leaves 41, 33 and 29 eligible labels. Corresponding median sizes are 253, 370 and 395. Near-threshold categories deserve caution. Action & Adventure gained only 0.03 percentage points.

| Snapshot size | Gaining share | Flat or losing share |
|---|---:|---:|
| At least 370 | 11 | 6 |
| Below 370 | 9 | 7 |

The five largest genre labels account for 46.95% of 19,323 assignments. The [concentration index](tables/phase5/concentration.csv) sums squared assignment shares. A single label would score one. Genre concentration is 0.06357 and country concentration is 0.16155. The two dimensions have different numbers of labels and classification practices.

Only four eligible labels declined in absolute additions. Documentaries fell by 67, Stand-Up Comedy by 38, the broad Movies label by 11 and Stand-Up Comedy & Talk Shows by 11. Broad categories such as Movies and TV Shows are genre labels distinct from the format field. Classic Movies rose from 19 to 73 but fails the baseline rule.

## Research recommendations

| Evidence | Implication | Suggested investigation | Additional data needed | Limitation |
|---|---|---|---|---|
| Film additions fell by 140 in 2020 while series rose by three. | Format mix explains the net change. | Reconstruct both cohorts after accounting for expirations. | Acquisition dates, removal logs and contract windows | Surviving titles omit removals. |
| Reality TV rose from 56 to 140 and Anime Series from 33 to 88. | Both small labels gained share. | Compare matched releases by market and launch month before considering expansion. | Impressions, starts, completion, licensing costs and regional availability | Small starting counts magnify growth. |
| International Movies rose from 1,063 to 1,185 but lost 7.05 percentage points of additions. | Rising volume can coexist with a smaller portfolio share. | Break the label down by language, territory and year. | Language metadata, regional rights and classification history | Overlapping tags can change without changes in demand. |
| Documentaries fell from 373 to 306, down 17.96%. | A supply change deserves a licensing review. | Separate catalogue expiry effects from new release patterns. | Renewal dates, rights costs, verified viewing hours and search activity | The snapshot cannot explain the decline. |
| The five largest country groups reach 70.93% of titles with known origins. | Missing credits and shared productions affect geographical comparisons. | Audit the 831 unknowns before comparing thinner country groups with regional search interest. | Verified credits, local search, language preferences and rights availability | Production location cannot identify subscriber location. |
| Adult classifications account for 45.52% of titles. | Classification conventions influence apparent mix. | Check rating consistency by market before comparing age-category coverage. | Country-specific classifications and authorized aggregate audience research | Maturity labels cannot establish viewer demographics. |

The matrix is a way to prioritize research. Neither profitability nor the likely commercial return of adding a title can be estimated from this dataset.
