-- Run after validation confirms one nonblank ID per title and views.sql succeeds.
-- Each named statement is independently executable. All dates describe the snapshot.
-- report: overview
SELECT * FROM netflix_bi.summary;

-- report: distinct_labels
SELECT dimension,count(DISTINCT label) AS labels FROM netflix_bi.labels GROUP BY dimension ORDER BY dimension;

-- report: ratings
SELECT * FROM netflix_bi.rating_distribution ORDER BY titles DESC,maturity;

-- report: releases
SELECT released,count(*) AS titles FROM netflix_bi.titles GROUP BY released ORDER BY released;

-- report: decades
SELECT released/10*10 AS decade,count(*) AS titles FROM netflix_bi.titles GROUP BY 1 ORDER BY 1;

-- report: annual
-- Fill missing calendar years. LAG compares adjacent years. Partial years can distort growth.
WITH calendar AS (
 SELECT generate_series(min(yr),max(yr)) AS yr FROM netflix_bi.yearly_additions
), series AS (
 SELECT yr,coalesce(titles,0) AS n,coalesce(movies,0) AS movies,coalesce(shows,0) AS shows
 FROM calendar LEFT JOIN netflix_bi.yearly_additions USING(yr)
), shares AS (
 SELECT *,lag(n) OVER (ORDER BY yr) AS prior,100.0*movies/nullif(n,0) AS movie_pct FROM series
)
SELECT yr,n,movies,shows,round(movie_pct,2) AS movie_pct,
 round(movie_pct-lag(movie_pct) OVER (ORDER BY yr),2) AS movie_share_change_pp,
 round(100.0*(n-prior)/nullif(prior,0),2) AS yoy_pct,
 round(avg(n) OVER (ORDER BY yr ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),2) AS trailing_up_to_3y
FROM shares ORDER BY yr;

-- report: periods
SELECT period,date_trunc(period,added::timestamp)::date AS starts,count(*) AS titles
FROM netflix_bi.titles CROSS JOIN (VALUES ('month'),('quarter')) p(period)
WHERE added IS NOT NULL GROUP BY 1,2 ORDER BY 1,2;

-- report: latest
SELECT show_id,title,type,added FROM netflix_bi.titles WHERE added IS NOT NULL ORDER BY added DESC,show_id LIMIT 20;

-- report: release_delay
-- A year difference is approximate. Preserve negative gaps for investigation.
SELECT type,extract(year FROM added)::int-released AS year_gap,count(*) AS titles
FROM netflix_bi.titles WHERE added IS NOT NULL AND released IS NOT NULL GROUP BY 1,2 ORDER BY 1,2;

-- report: genres
-- First ten rows are the top ten. Dense ranks preserve ties including at the low end.
SELECT *,dense_rank() OVER (ORDER BY titles DESC) AS high_rank,
 dense_rank() OVER (ORDER BY titles) AS low_rank FROM netflix_bi.genre_distribution ORDER BY titles DESC,genre;

-- report: genre_concentration
-- Share of label assignments, plus HHI (sum of squared shares, 0 to 1).
WITH shares AS (SELECT genre,titles/sum(titles) OVER () AS fraction,
 row_number() OVER (ORDER BY titles DESC,genre) AS pos FROM netflix_bi.genre_distribution)
SELECT round(100*sum(fraction) FILTER (WHERE pos<=5),2) AS top5_assignment_pct,
 round(sum(fraction*fraction),5) AS hhi FROM shares;

-- report: genre_trends
SELECT label AS genre,type,added_year AS yr,
 grouping(added_year) AS all_years,count(*) AS titles
FROM (SELECT label,type,extract(year FROM added)::int AS added_year FROM netflix_bi.labels
 JOIN netflix_bi.titles USING(show_id) WHERE dimension='genre') g
GROUP BY GROUPING SETS ((label,type,added_year),(label,type)) ORDER BY 1,2,4,3;

-- report: countries
-- First ten rows are the top ten. Each producer receives full credit so percentages overlap.
SELECT c.*,rank() OVER (ORDER BY c.titles DESC) AS overall_rank,
 rank() OVER (ORDER BY movies DESC) AS movie_rank,rank() OVER (ORDER BY shows DESC) AS show_rank,
 round(100.0*c.titles/(SELECT nullif(titles,0) FROM netflix_bi.summary),2) AS catalogue_pct
FROM netflix_bi.country_distribution c ORDER BY c.titles DESC,country;

-- report: coproductions
SELECT show_id,count(*) AS countries,string_agg(label,', ' ORDER BY label) AS partners
FROM netflix_bi.labels WHERE dimension='country' GROUP BY show_id HAVING count(*)>1 ORDER BY 2 DESC,1;

-- report: country_genres
SELECT c.label AS country,g.label AS genre,count(DISTINCT c.show_id) AS titles,
 round(100.0*count(DISTINCT c.show_id)/nullif(d.titles,0),2) AS pct_of_country_titles
FROM netflix_bi.labels c JOIN netflix_bi.labels g USING(show_id)
JOIN netflix_bi.country_distribution d ON d.country=c.label
WHERE c.dimension='country' AND g.dimension='genre' GROUP BY 1,2,d.titles ORDER BY 1,3 DESC,2;

-- report: movie_minutes
SELECT count(minutes) AS valid_runtimes,round(avg(minutes),2) AS mean_minutes,
 percentile_cont(0.5) WITHIN GROUP (ORDER BY minutes) AS median_minutes FROM netflix_bi.movie_duration;

-- report: runtime_bands
SELECT band,count(*) AS titles FROM netflix_bi.movie_duration GROUP BY band ORDER BY band;

-- report: movie_extremes
WITH ranked AS (SELECT *,rank() OVER (ORDER BY minutes) AS shortest,
 rank() OVER (ORDER BY minutes DESC) AS longest FROM netflix_bi.movie_duration WHERE minutes IS NOT NULL)
SELECT * FROM ranked WHERE shortest<=10 OR longest<=10 ORDER BY minutes,show_id;

-- report: seasons
SELECT seasons,count(*) AS titles,(SELECT round(avg(seasons),2) FROM netflix_bi.tv_seasons) AS mean_seasons
FROM netflix_bi.tv_seasons GROUP BY seasons ORDER BY seasons DESC NULLS LAST;

-- report: longest_series
SELECT * FROM netflix_bi.tv_seasons WHERE seasons=(SELECT max(seasons) FROM netflix_bi.tv_seasons) ORDER BY show_id;

-- report: talent
SELECT dimension,label,count(DISTINCT show_id) AS titles FROM netflix_bi.labels
WHERE dimension IN ('actor','director') GROUP BY 1,2 ORDER BY 1,3 DESC,2;

-- report: directors_by_type
SELECT type,label AS director,count(DISTINCT show_id) AS titles FROM netflix_bi.labels
JOIN netflix_bi.titles USING(show_id) WHERE dimension='director' GROUP BY 1,2 ORDER BY 1,3 DESC,2;

-- report: talent_segments
-- Retain all leaders tied for first place in each segment.
WITH counts AS (
 SELECT s.dimension AS segment,s.label AS category,p.dimension AS credit,p.label AS person,
 count(DISTINCT p.show_id) AS titles FROM netflix_bi.labels p JOIN netflix_bi.labels s USING(show_id)
 WHERE (p.dimension IN ('actor','director') AND s.dimension='country')
 OR (p.dimension='actor' AND s.dimension='genre') GROUP BY 1,2,3,4
), ranked AS (
 SELECT *,rank() OVER (PARTITION BY segment,category,credit ORDER BY titles DESC) AS pos FROM counts
)
SELECT * FROM ranked WHERE pos=1 ORDER BY 1,2,3,4;
