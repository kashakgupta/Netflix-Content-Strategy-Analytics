-- Phase 3. Run the complete file as the owner in netflix_db.
-- Build from the verified Phase 1 views. No client paths or server file privileges.
BEGIN ISOLATION LEVEL REPEATABLE READ;
SET LOCAL search_path = pg_catalog, pg_temp;
DO $guard$
BEGIN
 IF current_database() <> 'netflix_db' THEN RAISE EXCEPTION 'Select netflix_db'; END IF;
 IF NOT EXISTS (SELECT FROM netflix_bi.titles) THEN RAISE EXCEPTION 'Empty catalogue'; END IF;
END $guard$;

-- Normalize lists independently, retaining the first occurrence of each label.
CREATE TEMP TABLE tokens ON COMMIT DROP AS
WITH split AS (
 SELECT s.show_id, d.kind, btrim(regexp_replace(v.item, '[[:space:]' || chr(160) || ']+', ' ', 'g')) AS label, v.ord
 FROM netflix_bi.titles s
 CROSS JOIN LATERAL (VALUES ('genres',s.listed_in),('countries',s.country),
                            ('cast',s.casts),('directors',s.director)) d(kind,items)
 CROSS JOIN LATERAL unnest(string_to_array(d.items,',')) WITH ORDINALITY v(item,ord)
)
SELECT show_id,kind,label,min(ord) AS first_seen FROM split
WHERE label<>'' AND lower(label)<>'unknown' GROUP BY show_id,kind,label;

CREATE TEMP TABLE staged ON COMMIT DROP AS
WITH lists AS (
 SELECT show_id,
 string_agg(label,', ' ORDER BY first_seen) FILTER (WHERE kind='directors') AS director,
 string_agg(label,', ' ORDER BY first_seen) FILTER (WHERE kind='cast') AS actors,
 string_agg(label,', ' ORDER BY first_seen) FILTER (WHERE kind='countries') AS country,
 string_agg(label,', ' ORDER BY first_seen) FILTER (WHERE kind='genres') AS listed_in,
 count(*) FILTER (WHERE kind='genres')::int AS genres,
 count(*) FILTER (WHERE kind='countries')::int AS countries
 FROM tokens GROUP BY show_id
), parsed AS (
 SELECT r.*, t.added, t.released, t.minutes, t.seasons,
 coalesce(r.type='Movie' AND nullif(trim(r.duration),'') IS NULL
          AND trim(r.rating) ~ '^[1-9][0-9]* min$',false) AS recovered
 FROM netflix_bi.source_titles r JOIN netflix_bi.titles t USING(show_id)
), base AS (
 SELECT p.show_id,p.type,btrim(p.title,' '||chr(160)) AS title,
 l.director,l.actors AS "cast",l.country,p.added AS date_added,p.released AS release_year,
 CASE WHEN NOT recovered THEN upper(trim(p.rating)) END AS rating,
 trim(CASE WHEN recovered THEN p.rating ELSE p.duration END) AS duration,
 l.listed_in,btrim(p.description,' '||chr(160)) AS description,
 coalesce(l.genres,0) AS genre_count,coalesce(l.countries,0) AS country_count,
 nullif(trim(p.date_added),'') IS NOT NULL AND p.added IS NULL AS invalid_date,
 extract(year FROM p.added)::int AS yr, recovered,
 CASE WHEN recovered THEN split_part(trim(p.rating),' ',1)::int ELSE p.minutes END AS mins,
 p.seasons
 FROM parsed p LEFT JOIN lists l USING(show_id)
)
SELECT show_id,type,title,director,"cast",country,date_added,release_year,rating,duration,listed_in,description,
 release_year/10*10 AS release_decade,genre_count,country_count,
 CASE WHEN country_count>0 THEN country_count>1 END AS international_coproduction,
 invalid_date,yr AS year_added,to_char(date_added,'FMMonth') AS month_added,
 extract(month FROM date_added)::int AS month_number,extract(quarter FROM date_added)::int AS quarter_added,
 extract(day FROM date_added)::int AS day_added,yr-release_year AS addition_delay_years,
 yr<release_year AS negative_delay,CASE WHEN yr>=release_year THEN yr-release_year END AS content_age_at_addition,
 recovered AS runtime_recovered,
 CASE WHEN rating IN ('TV-Y','TV-Y7','TV-Y7-FV') THEN 'Children'
      WHEN rating IN ('G','PG','TV-G','TV-PG') THEN 'Family'
      WHEN rating IN ('TV-14','PG-13') THEN 'Teen'
      WHEN rating IN ('TV-MA','R','NC-17') THEN 'Adult' ELSE 'Unclassified' END AS maturity_group,
 duration IS NOT NULL AND coalesce(mins,seasons) IS NULL AS invalid_duration,
 coalesce(mins,seasons) AS duration_value,
 CASE WHEN mins IS NOT NULL THEN 'minutes' WHEN seasons IS NOT NULL THEN 'seasons' END AS duration_unit,
 mins AS movie_duration_minutes,seasons AS tv_show_seasons,
 CASE WHEN mins<90 THEN '<90' WHEN mins<120 THEN '90-119' WHEN mins>=120 THEN '120+' END AS movie_duration_category,
 CASE WHEN seasons=1 THEN '1' WHEN seasons<=3 THEN '2-3' WHEN seasons>=4 THEN '4+' END AS tv_show_season_category,
 count(*) OVER (PARTITION BY type,title,director,"cast",country,date_added,release_year,rating,duration,listed_in,description)>1
 AS possible_duplicate
FROM base;

-- Create once. On subsequent runs compare both directions instead of replacing data.
CREATE SCHEMA IF NOT EXISTS netflix_clean;
DO $load$
DECLARE rel text; col text; mismatch boolean;
BEGIN
 IF to_regclass('netflix_clean.netflix_cleaned') IS NULL THEN
   CREATE TABLE netflix_clean.netflix_cleaned (LIKE pg_temp.staged,
      PRIMARY KEY(show_id), CHECK (length(trim(show_id))>0),
      CHECK (content_age_at_addition IS NULL OR content_age_at_addition>=0),
      CHECK (duration_value>0 AND
       ((type='Movie' AND duration_unit='minutes' AND movie_duration_minutes=duration_value AND tv_show_seasons IS NULL)
       OR (type='TV Show' AND duration_unit='seasons' AND tv_show_seasons=duration_value AND movie_duration_minutes IS NULL))));
   INSERT INTO netflix_clean.netflix_cleaned SELECT * FROM pg_temp.staged;
 END IF;
 IF EXISTS ((TABLE pg_temp.staged EXCEPT ALL TABLE netflix_clean.netflix_cleaned)
            UNION ALL (TABLE netflix_clean.netflix_cleaned EXCEPT ALL TABLE pg_temp.staged)) THEN
   RAISE EXCEPTION 'Existing cleaned records differ. Review without replacing them.';
 END IF;
 FOR rel,col IN VALUES ('genres','genre'),('countries','country'),('cast','actor'),('directors','director') LOOP
   IF to_regclass('netflix_clean.title_'||rel) IS NULL THEN
     EXECUTE format('CREATE TABLE netflix_clean.%I (
       show_id text REFERENCES netflix_clean.netflix_cleaned(show_id),
       %I text CHECK (btrim(%I)<>''''), PRIMARY KEY(show_id,%I))','title_'||rel,col,col,col);
     EXECUTE format('INSERT INTO netflix_clean.%I SELECT show_id,label FROM pg_temp.tokens WHERE kind=$1','title_'||rel) USING rel;
   END IF;
   EXECUTE format('SELECT EXISTS (
     (SELECT show_id,label FROM pg_temp.tokens WHERE kind=$1 EXCEPT ALL TABLE netflix_clean.%1$I)
     UNION ALL (TABLE netflix_clean.%1$I EXCEPT ALL SELECT show_id,label FROM pg_temp.tokens WHERE kind=$1))',
     'title_'||rel) INTO mismatch USING rel;
   IF mismatch THEN RAISE EXCEPTION 'Review existing % relationships',rel; END IF;
 END LOOP;
 IF (SELECT count(*) FROM pg_temp.staged) <> (SELECT titles FROM netflix_bi.summary)
 OR EXISTS (SELECT FROM pg_temp.staged WHERE invalid_duration OR invalid_date OR duration_value IS NULL) THEN
   RAISE EXCEPTION 'Source quality changed. Review flags before loading.';
 END IF;
END $load$;
COMMIT;

SELECT count(*) AS titles, count(DISTINCT show_id) AS unique_ids,
 (SELECT count(*) FROM netflix_clean.title_genres) AS genres,
 (SELECT count(*) FROM netflix_clean.title_countries) AS countries,
 (SELECT count(*) FROM netflix_clean.title_cast) AS actors,
 (SELECT count(*) FROM netflix_clean.title_directors) AS directors,
 count(*) FILTER (WHERE runtime_recovered) AS recovered,
 count(*) FILTER (WHERE negative_delay) AS negative_delays
FROM netflix_clean.netflix_cleaned;
