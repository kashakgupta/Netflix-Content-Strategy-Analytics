# Phase 3 | Cleaning the historical catalogue

The six code cells in notebooks/02_Data_Cleaning.ipynb ran in order against the live netflix_bi.source_titles view. The read-only Python account reads the correction view from Phase 1. The notebook calls src/preprocessing.py on a copy, checks the input for changes, writes UTF-8 files and reads them back for comparison. The original CSV and public.netflix_titles are unchanged.

## Count titles by catalogue ID

All 8,807 IDs were nonblank and unique. No exact duplicate rows were removed. Trimming a trailing nonbreaking space in Consequences revealed two matching sets of descriptive fields (s3372 and s6530). The underlying catalogue has separate IDs. Both are flagged and retained pending independent evidence. Counts describe catalogue entries. In future loads the Python pipeline removes exact duplicates and stops if differing records share an ID.

## Cleaning decisions

- Preserve spelling, punctuation and international characters. Trim field boundaries, split comma lists, collapse internal whitespace in labels, remove blank tokens and keep each title-label pair once in original order. Retain historical country names as recorded. Equal names can represent different people.
- Keep missing credits and countries null. Use Unknown only in displays. No placeholder enters a ranking. There are 2,634 missing directors, 825 missing casts and 831 missing countries. Country count measures recorded countries. Co-production status is unknown when none were listed. There are 1,315 titles with multiple countries and 6,661 with one.
- Trimmed 88 dates and parsed English month names. All nonempty dates parsed. Ten remain missing. Day is the day of month and quarter is 1–4. Exclude undated titles only from date-dependent results.
- Signed addition delay equals addition year minus release year. Fourteen cases (12 series and two movies) range from −3 to −1. The snapshot cannot resolve whether release conventions or data issues caused these gaps. Keep the signed delay and flag, with null content age for negative or unknown gaps. Zero means the same calendar year.
- Recovered 74 minutes for s5542, 84 for s5795 and 66 for s5814. Each movie had no duration and an explicit runtime in rating. The seven missing ratings include the four originally absent. All durations now have a valid unit. Movie bands use below 90, 90–119 and 120+ minutes. Series bands use one, two to three and four or more seasons.
- The illustrative maturity mapping groups TV-Y, TV-Y7 and TV-Y7-FV as Children, G, PG, TV-G and TV-PG as Family, TV-14 and PG-13 as Teen, and R, NC-17 and TV-MA as Adult. NR, UR and missing or unrecognized values are Unclassified. These are rough label groups across different standards. They cannot establish viewer demographics.

## Output and verification

| File under data/processed | Table under netflix_clean | Rows |
|---|---|---:|
| netflix_cleaned.csv | netflix_cleaned | 8,807 |
| netflix_genres.csv | title_genres | 19,323 |
| netflix_countries.csv | title_countries | 10,012 |
| netflix_cast.csv | title_cast | 64,124 |
| netflix_directors.csv | title_directors | 6,977 |

Each relationship has a composite primary key and a foreign key to the catalogue. Multiple credits give more relationships than titles. Use distinct show_id values for counts across joins. The cleaned table has 35 fields. Interpret duration_value only with duration_unit. The date, quality and anomaly reports are in results/tables/phase3.

Run the full database/load_cleaned.sql in the netflix_db owner session after the notebook. The transaction reads the verified Phase 1 views, stages data in temporary tables and creates a separate schema. It compares both directions on repeat runs and rejects conflicting data. No changes to the raw table, earlier views or existing role grants are required. The Phase 1 views continue to describe the source. Use the new tables or processed files for cleaned metrics.

The temporary PostgreSQL export replica passed two loads, complete field-by-field comparison against all five CSVs, five primary key and four foreign key checks, and rejection of a changed row. Three controlled pytest tests passed.

After the owner ran the loader, the live PostgreSQL catalog confirmed all five tables, five validated primary keys and four validated foreign keys. The insert counters and estimated live rows for each table matched the figures above, with zero reported updates and deletes. The loader compares staged and stored rows in both directions before commit. The reader has no direct SELECT on the new schema, so these statistics are separate from an independent COUNT(*) check. Reprocessing the live source view reproduced every field of the five CSVs, including the three runtime corrections and 14 negative delays.
