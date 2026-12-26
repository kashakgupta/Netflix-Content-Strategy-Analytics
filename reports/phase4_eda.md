# Netflix Content Intelligence | Historical catalogue analysis

Kashak Gupta · Phase 4 · [Executed notebook](../notebooks/03_Exploratory_Data_Analysis.ipynb) · [Supporting tables](../results/tables/phase4/)

The snapshot includes 8,807 catalogue IDs. The most recent recorded addition was September 25, 2021. The clearest shift between 2019 and 2020 was in movies. Film additions fell by 140 while series additions rose by three. This is a change in the composition of titles retained in the snapshot. Removals, audience demand and acquisition spending are unknown.

## How to read the charts

Count each ID once per selected group. Countries, genres and credits overlap. Two IDs for *Consequences* remain flagged pending identity verification. Ten undated titles remain in the composition charts. The calendar comparison uses 2015–2020 because each of those years contains observations in every month. Earlier sparse years and partial 2021 remain in the historical data. Open the HTML charts locally in a browser.

## 01 · How much of the catalogue is film versus television?

Movies account for 6,131 of 8,807 titles (69.62%). The other 2,676 entries are series (30.38%). A title-based acquisition benchmark will therefore lean toward films even though a series can supply many episodes.

Count IDs once and divide by the full snapshot size. The ring shows share and the bars show scale. This is title mix, independent of hours available or watched.

[content type distribution](../results/graphs/content_type_distribution.png)

## 02 · How did additions and format mix change?

Additions peaked at 2,016 in 2019, up 22.26% from 2018. The 2020 total fell 6.80% to 1,879. Movie additions fell by 140 while series rose by three, so the change was concentrated in film. The 1,498 entries in 2021 run only through September 25. A full-year decline cannot be inferred.

Group by year added, compute percentage change against the preceding year and track share in percentage points. Suppress growth if either year lacks twelve represented months. Asterisks mark sparse or partial years. Earlier additions can be missing because the dataset is a snapshot.

[yearly content additions](../results/graphs/yearly_content_additions.png) · [content type trends](../results/graphs/content_type_trends.png)

## 03 · Which release cohorts supply the catalogue?

Of 8,807 titles, 7,472 were released from 2010 onward, including 5,927 in the 2010s. That decade contributes 4,184 films and 1,743 series. The 1,335 earlier titles form a smaller back catalogue. Comparing the partial 2020s with a full decade would exaggerate that difference.

Release year describes production vintage. Use five-year bins, annual frequencies and decade totals. Compare pre-2010 releases with 2010 onward using a fixed decade boundary. Early and recent decades cover unequal spans.

[release year distribution](../results/graphs/release_year_distribution.png) · [release decade distribution](../results/graphs/release_decade_distribution.png)

## 04 · Which genre labels dominate, and how broad is the mix?

International Movies leads with 2,752 titles, followed by Dramas (2,427). The broad label TV Shows occurs only 16 times, even though 2,676 titles have that format. Use type for format comparisons. The five largest labels account for 46.95% of assignments. All 42 labels occurred in both 2018 and 2020, yet their effective count rose from 12.8 to 15.5 as assignments became more evenly distributed.

Count one title per genre. Concentration uses shares of all title–genre pairs, so shares sum to one. HHI is the sum of squared shares and its reciprocal is the equivalent number of equally represented labels. The trend chart follows the four largest labels as shares of annual additions. Editorial categories can overlap.

[top 10 genres](../results/graphs/top_10_genres.png) · [genre treemap (interactive)](../results/graphs/genre_treemap.html) · [genre type heatmap](../results/graphs/genre_type_heatmap.png) · [genre trends](../results/graphs/genre_trends.png)

## 05 · Where is production concentrated?

The US appears on 3,690 titles, India on 1,046 and the UK on 806. Of 7,976 titles with known countries, 1,315 (16.49%) list several countries. Country breadth rose from 52 in 2016 to 82 in 2018 and reached 76 in 2020. This uneven path merits comparing concentration alongside volume. The map covers 119 of 122 labels. West Germany, the Soviet Union and East Germany account for nine assignments retained in the tables.

Give each listed producer full credit. Measure breadth by the number of country labels and concentration among country assignments. Compare co-productions only where a country is known. The map uses the [UN M49 codes](https://unstats.un.org/unsd/methodology/m49/overview/) with reviewed aliases and Plotly’s Taiwan code. Historical labels without current boundaries remain in the tables. The [Plotly boundaries](https://cdn.plot.ly/world_50m.json) describe geography, not service availability.

[production map (interactive)](../results/graphs/production_map.html) · [top 10 countries](../results/graphs/top_10_countries.png) · [country content distribution](../results/graphs/country_content_distribution.png) · [country diversity](../results/graphs/country_diversity.png)

## 06 · How do maturity labels vary by format and country?

TV-MA is the most frequent code in both formats (2,062 films and 1,145 series). The Adult grouping is largest overall at 4,009 titles. The Teen grouping covers 55.7% of India-linked titles and 20.3% of US-linked titles. Compare classification practices and format mix before drawing conclusions about content positioning.

Keep unknown ratings visible. Compare the original rating codes and the broader Phase 3 groups. The stacked country bars use within-country shares so different catalogue sizes do not dominate. Classification systems vary across markets and reveal no actual audience ages.

[rating distribution](../results/graphs/rating_distribution.png) · [ratings by type](../results/graphs/ratings_by_type.png) · [country maturity](../results/graphs/country_maturity.png)

## 07 · How long are movies, and how does runtime vary?

Across 6,131 movies, mean runtime is 99.56 minutes and median runtime is 98. The 90–119 minute range contains 3,092 movies. The median is 126.5 minutes for titles linked to India and 94 for those linked to the US. Runtime benchmarks should account for country and genre mix. The cleaned mean includes the three recovered runtimes omitted from the earlier SQL average.

Use positive movie minutes only, including the three recovered values. Compare medians across the highest-volume genres and countries, keeping a title once per label. The box plots include outliers. Multiple labels mean the groups are not independent.

[movie duration distribution](../results/graphs/movie_duration_distribution.png) · [movie duration by genre](../results/graphs/movie_duration_by_genre.png) · [runtime country](../results/graphs/runtime_country.png)

## 08 · How many seasons are recorded for each series?

One season is the mode. Of 2,676 series, 1,793 (67.0%) have one recorded season and 883 have more. The mean is 1.76 seasons, with Grey’s Anatomy reaching 17. A one-season count could describe a limited series or a recent release. It cannot establish cancellation.

Separate the exact season-count distribution from one-season versus multi-season titles. Include every series tied at the maximum. These are observed counts at the snapshot date and cannot establish retention, completion or renewal.

[tv show season distribution](../results/graphs/tv_show_season_distribution.png)

## 09 · Do additions cluster in particular months or quarters?

Across 2015–2020, Q4 has 2,242 additions and leads for both movies (1,559) and series (683). December leads pooled months with 804, but the strongest month shifted to November in 2019 and January in 2020. Treat year-end clustering as a planning question rather than a dependable annual schedule.

Pool the same twelve months for each comparison year. Inspect individual years to distinguish isolated spikes from recurring patterns. Missing months in sparse or partial years are excluded from the heatmap and pooled rankings. The historical monthly and quarterly tables retain all dated records.

[monthly content additions](../results/graphs/monthly_content_additions.png) · [year month heatmap](../results/graphs/year_month_heatmap.png)

## 10 · Which directors and actors appear across the most titles?

Rajiv Chilaka leads credited directors with 22 titles, all tagged Children & Family Movies. Anupam Kher appears on 43 titles, including 40 linked to India. These clusters help explain the aggregate rankings. Director coverage is incomplete on 2,634 titles and cast is missing on 825.

Rank by distinct title IDs with alphabetical tie breaks for display. All ties share the same competition rank in the CSV. Count distinct titles again after matching a person to genres or countries. A name can refer to multiple people, missing credits reduce coverage and frequency cannot measure popularity.

[top directors](../results/graphs/top_directors.png) · [top cast members](../results/graphs/top_cast_members.png)

## 11 · How soon after release were titles added?

The 8,783 usable records have a median gap of one year and a mean of 4.70. Films have a two-year median versus zero for series. In 2019 the mean reached 5.28 years while the median stayed at one. A relatively small number of older titles can move the average. Ten missing dates and fourteen negative gaps are excluded.

Use the nonnegative year gap from Phase 3. A zero gap means the same calendar year. Display both mean and median because old releases produce a long tail. The histogram includes every usable gap. The yearly trend compares years with twelve observed months.

[release addition delay](../results/graphs/release_addition_delay.png) · [delay trend](../results/graphs/delay_trend.png)

## 12 · Which segments explain differences in catalogue mix?

Of the 1,046 titles linked to India, 864 (82.6%) carry International Movies and 662 (63.3%) carry Dramas. These overlapping labels describe the same catalogue from different angles. TV-MA occurs on 1,130 International Movies titles. Across all formats, 3,241 of 8,797 dated titles share their release and addition year. The matrices describe association and cannot explain acquisition decisions.

Cross production countries with genres, genres with rating codes, and release years with addition years. Show selected high-volume labels while retaining full matrices. The grouped ratings chart in section 6, country format bars in section 5 and runtime boxes in section 7 complete the comparisons. These are descriptive associations only.

[country genre heatmap](../results/graphs/country_genre_heatmap.png) · [genre rating heatmap](../results/graphs/genre_rating_heatmap.png) · [release year addition year](../results/graphs/release_year_addition_year.png)

## Reproduction and verification

Run the following command in PowerShell from the project root. Keep the five processed CSVs, src/country_codes.csv and results/graphs/world_50m.json available. The notebook regenerates the charts and CSV tables without a network request.

```powershell
.\.venv\Scripts\python.exe -m nbconvert --execute --to notebook --inplace --ExecutePreprocessor.kernel_name=netflix-strategy --ExecutePreprocessor.timeout=150 notebooks/03_Exploratory_Data_Analysis.ipynb
```

All 13 code cells ran in sequence. The saved notebook passed nbformat validation and contains 27 embedded figures. The PNG files passed image integrity checks. Edge rendered both interactive HTML files with external hostnames blocked. Hover and zoom were not separately tested. The annual totals and format splits agreed with the Phase 1 PostgreSQL reference on all 14 years. Country, genre and rating counts matched for every label. Monthly and quarterly totals reconcile to the comparison window. The country mapping is stored in [country_codes.csv](../src/country_codes.csv) and its coverage in [map_coverage.csv](../results/tables/phase4/map_coverage.csv).
