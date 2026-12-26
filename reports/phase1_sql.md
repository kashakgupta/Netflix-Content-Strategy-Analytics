# Phase 1 | Historical catalogue SQL

## Evidence and limits

The pgAdmin inventory of netflix_db showed 8,807 rows in public.netflix_titles. The workspace had no earlier business query files. The inventory does not recover ad hoc query history. Preserve any prior queries saved in pgAdmin separately.

The reference reports came from the original CSV loaded into a temporary local PostgreSQL 18 instance. The live validation export matched 37 of 38 supplied checks, including all 12 column types, missing counts and 8,807 distinct IDs. The content fingerprint differed. Two additional reference constraints (primary key and NOT NULL on show_id) were absent on the live table. These constraints do not enter the fingerprint. The installation added a separate schema and left the raw table intact.

## Field comparison and existing database installation

The full pgAdmin export resolved the fingerprint discrepancy. Across 357 IDs, 330 descriptions, 25 cast lists, four titles and one director field lack 769 double quotes in total. Removing double quotes from the corresponding CSV fields explained every difference. The original import settings are unknown.

For this existing database, use **database/install_existing.sql once instead of views.sql**. Generate it with the project Python and database/prepare_existing.py using the two local inputs data/raw/netflix_titles.csv and results/tables/existing_titles.csv plus the reference validation result. The generated file contains dataset excerpts and stays out of Git. It adds netflix_bi.source_titles and nine analytical views in a new schema. Each substitution requires the current field to equal the CSV value stripped of quotes. The transaction verifies the corrected fingerprint and checks for nonempty results from all 23 reports before commit. A schema collision stops installation. Use the corrected source view for subsequent analysis.

The temporary PostgreSQL replica passed the installer, direct comparison of every corrected field with the CSV (treating null and empty as equivalent), and a separate check that the underlying records were unchanged.

## Live verification passed

The owner's pgAdmin screenshot of database/verify_existing.sql on netflix_db confirms 10 views, 8,807 titles, 8,807 unique IDs and csv_match = true. The corrected source view matches the normalized reference fingerprint. The live summary agrees with overview.csv on 6,131 movies (69.62%) and 2,676 shows (30.38%). The verification query checks these metrics independently of the installer's 23 report checks. Installation is complete. Use the read-only verification query for future checks.

## Reproduction

1. From the project root run ` .\.venv\Scripts\python.exe database\test_phase1.py ` with local socket access. It uses the installed PostgreSQL 18 bin directory or PG_BIN. It creates a temporary password-protected cluster on loopback, loads schema.sql, runs import_data.sql twice, creates nine views, checks all imported fields and executes the reports. Temporary database files are cleaned up. The test refreshes results/tables/phase1_reference.
2. In pgAdmin on netflix_db run only database/data_validation.sql. Export the full grid with headers to results/tables/existing_validation.csv. Run ` .\.venv\Scripts\python.exe database\compare_validation.py `. Review the schema, constraints and all differences. A matching fingerprint is evidence of agreement after normalizing selected empty fields. It is not a byte comparison. A date column converted during the prior import may change formatting. Investigate discrepancies before proceeding.
3. For a fresh, matching import only, install database/views.sql once. It creates a separate netflix_bi schema and fails on name collisions. Use the named statements in business_queries.sql individually in pgAdmin to see each result. Reconcile these definitions with cleaned tables after Phase 3.
4. For an empty database only, use psql from the project root with `-X -v ON_ERROR_STOP=1 -d DATABASE_NAME -f database/schema.sql -f database/import_data.sql` and the appropriate host and role. The import uses client-side CSV parsing, header matching, a temporary table with unique IDs and a transaction. It maps cast to casts by position. A lock prevents concurrent writes during comparison. EXCEPT ALL in both directions detects differences including duplicate rows. Existing nonempty data is never replaced.

## Findings from the reference run

- The 8,807 distinct IDs cover 6,131 movies (69.62%) and 2,676 series (30.38%). Release years span 1925–2021. The latest recorded addition was September 25, 2021. Annual additions peaked at 2,016 in 2019. Ten missing dates are excluded. The final year is incomplete.
- International Movies appears on 2,752 titles. The five leading genres account for 46.95% of genre assignments. HHI is 0.06357 on a zero-to-one scale. It measures concentration by summing squared shares of all assignments.
- The United States appears on 3,690 titles and India on 1,046. There are 1,315 titles listing multiple production countries. Each title counts once for each listed country or genre. Country shares therefore overlap. These figures describe representation only.
- Median runtime was 98 minutes across 6,128 usable movie durations. Series averaged 1.76 seasons. Three missing runtimes coincide with minute strings in rating for s5542, s5795 and s5814. The raw views exclude these from runtime aggregates and group their ratings with unknowns. Preserve the source and investigate corrections during cleaning.
- Missing values include 2,634 director, 825 cast, 831 country and four rating fields. There are 88 dates with surrounding spaces. Names are comma-separated labels, so identical names may conflate individuals. Country labels have not been standardized.

## Reading the SQL

The labels view splits comma lists with string_to_array and unnest, then removes duplicate title-label pairs. Grouping by a single dimension avoids multiplying unrelated credits. Country-genre and talent joins use distinct IDs. RANK leaves gaps after ties and DENSE_RANK does not. LAG compares consecutive calendar years. The trailing average includes up to three available years. NULLIF avoids dividing by zero. Release delay uses calendar years because exact release dates are unavailable.

The reference run checked annual totals and independently reproduced country and genre counts from CSV. Report execution alone does not verify every metric. Broader SQL and Python parity testing remains in Phase 8.
