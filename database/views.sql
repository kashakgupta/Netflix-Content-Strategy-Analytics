-- One-time install. A namespace collision stops the transaction without replacing work.
BEGIN;
CREATE SCHEMA netflix_bi;
CREATE VIEW netflix_bi.titles AS
SELECT show_id,type,title,director,casts,country,listed_in,
 CASE WHEN release_year::text ~ '^[0-9]{4}$' THEN release_year::text::int END AS released,
 CASE WHEN pg_input_is_valid(trim(date_added::text),'date') THEN trim(date_added::text)::date END AS added,
 CASE WHEN rating IN ('G','PG','PG-13','R','NC-17','NR','UR','TV-Y','TV-Y7','TV-Y7-FV','TV-G','TV-PG','TV-14','TV-MA')
      THEN rating ELSE 'Unknown' END AS maturity,
 CASE WHEN type='Movie' AND duration ~ '^[1-9][0-9]* min$' THEN split_part(duration,' ',1)::int END AS minutes,
 CASE WHEN type='TV Show' AND duration ~ '^[1-9][0-9]* Seasons?$' THEN split_part(duration,' ',1)::int END AS seasons
FROM public.netflix_titles;

-- One row per title and label. Splitting each dimension independently avoids cross products.
CREATE VIEW netflix_bi.labels AS
SELECT DISTINCT show_id,dimension,trim(item) AS label FROM netflix_bi.titles
CROSS JOIN LATERAL (VALUES ('genre',listed_in),('country',country),('actor',casts),('director',director)) d(dimension,items)
CROSS JOIN LATERAL unnest(string_to_array(items,',')) AS u(item)
WHERE trim(item)<>'';

CREATE VIEW netflix_bi.summary AS
WITH counts AS (SELECT count(*) AS titles,count(*) FILTER (WHERE type='Movie') AS movies,
 count(*) FILTER (WHERE type='TV Show') AS shows FROM netflix_bi.titles)
SELECT *,round(100.0*movies/nullif(titles,0),2) AS movie_pct,
 round(100.0*shows/nullif(titles,0),2) AS show_pct FROM counts;

CREATE VIEW netflix_bi.yearly_additions AS
SELECT extract(year FROM added)::int AS yr,count(*) AS titles,
 count(*) FILTER (WHERE type='Movie') AS movies,count(*) FILTER (WHERE type='TV Show') AS shows
FROM netflix_bi.titles WHERE added IS NOT NULL GROUP BY 1;

CREATE VIEW netflix_bi.genre_distribution AS
SELECT label AS genre,count(*) AS titles FROM netflix_bi.labels WHERE dimension='genre' GROUP BY label;

CREATE VIEW netflix_bi.country_distribution AS
SELECT label AS country,count(*) AS titles,count(*) FILTER (WHERE type='Movie') AS movies,
 count(*) FILTER (WHERE type='TV Show') AS shows
FROM netflix_bi.labels JOIN netflix_bi.titles USING(show_id) WHERE dimension='country' GROUP BY label;

CREATE VIEW netflix_bi.rating_distribution AS
SELECT maturity,count(*) AS titles FROM netflix_bi.titles GROUP BY maturity;

CREATE VIEW netflix_bi.movie_duration AS
SELECT show_id,title,minutes,CASE WHEN minutes IS NULL THEN 'Unknown' WHEN minutes<90 THEN '<90'
 WHEN minutes<120 THEN '90-119' ELSE '120+' END AS band FROM netflix_bi.titles WHERE type='Movie';

CREATE VIEW netflix_bi.tv_seasons AS
SELECT show_id,title,seasons FROM netflix_bi.titles WHERE type='TV Show';
COMMIT;
