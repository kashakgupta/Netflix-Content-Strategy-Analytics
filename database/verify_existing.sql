-- Run this single read-only statement in pgAdmin. Export the result grid as CSV.
-- Compare fingerprints only with the same column order and a UTF-8 database.
WITH raw AS (
 SELECT to_jsonb(t) AS doc, t.* FROM netflix_bi.source_titles t
), profile AS (
 SELECT count(*) AS rows, count(DISTINCT show_id) AS unique_ids,
 count(*) - count(DISTINCT doc) AS duplicate_rows,
 count(*) FILTER (WHERE type='Movie') AS movies,
 count(*) FILTER (WHERE type='TV Show') AS tv_shows,
 count(*) FILTER (WHERE type IS NULL OR type NOT IN ('Movie','TV Show')) AS unknown_types,
 min(release_year::text::int) FILTER (WHERE release_year::text ~ '^[0-9]{4}$') AS first_release,
 max(release_year::text::int) FILTER (WHERE release_year::text ~ '^[0-9]{4}$') AS last_release,
 count(*) FILTER (WHERE release_year::text !~ '^[0-9]{4}$') AS bad_years,
 count(*) FILTER (WHERE nullif(trim(date_added::text),'') IS NOT NULL AND
  (trim(date_added::text) !~ '^[A-Z][a-z]+ [0-9]{1,2}, [0-9]{4}$'
   OR NOT pg_input_is_valid(trim(date_added::text),'date'))) AS malformed_dates,
 count(*) FILTER (WHERE date_added::text <> trim(date_added::text)) AS padded_dates,
 count(*) FILTER (WHERE NOT coalesce(CASE type
  WHEN 'Movie' THEN duration ~ '^[1-9][0-9]* min$'
  WHEN 'TV Show' THEN duration ~ '^(1 Season|([2-9]|[1-9][0-9]+) Seasons)$' END,false)) AS missing_or_bad_duration,
 array_agg(DISTINCT rating ORDER BY rating) FILTER (WHERE rating NOT IN
 ('G','PG','PG-13','R','NC-17','NR','UR','TV-Y','TV-Y7','TV-Y7-FV','TV-G','TV-PG','TV-14','TV-MA')) AS unusual_ratings,
 -- Aggregate checksum for data comparison. Normalize only null/empty and cast column spelling.
 md5(string_agg(jsonb_build_array(show_id::text,type::text,title::text,coalesce(director,''),
 coalesce(doc->>'casts',doc->>'cast',''),coalesce(country,''),coalesce(date_added::text,''),
 release_year::text,coalesce(rating,''),coalesce(duration,''),listed_in,description)::text,
 chr(10) ORDER BY show_id COLLATE "C")) AS fingerprint
 FROM raw
), missing AS (
 SELECT key, count(*) FILTER (WHERE nullif(trim(value),'') IS NULL) AS n
 FROM raw CROSS JOIN LATERAL jsonb_each_text(doc) GROUP BY key
), checks AS (
 SELECT 'profile' AS section, key AS metric, value AS result FROM profile p, jsonb_each_text(to_jsonb(p))
 UNION ALL SELECT 'missing',key,n::text FROM missing
 UNION ALL SELECT 'column',column_name,data_type FROM information_schema.columns
 WHERE table_schema='public' AND table_name='netflix_titles'
 UNION ALL SELECT 'constraint',conname,pg_get_constraintdef(oid) FROM pg_constraint
 WHERE conrelid='public.netflix_titles'::regclass
 UNION ALL SELECT 'duplicate_id',show_id,count(*)::text FROM raw GROUP BY show_id HAVING count(*)>1
)
SELECT current_database() AS database_name, s.*,
 (SELECT count(*) FROM information_schema.views WHERE table_schema='netflix_bi') AS views,
 p.unique_ids, p.fingerprint = '7fe792aafe2fdd9fd1d393cf527f4cb4' AS csv_match
FROM profile p CROSS JOIN netflix_bi.summary s;
