-- Run in netflix_db and download the entire result as results/tables/existing_titles.csv.
-- JSON preserves embedded line breaks and distinguishes SQL nulls from empty strings.
SELECT show_id, to_jsonb(t)::text AS record
FROM public.netflix_titles AS t
ORDER BY show_id COLLATE "C";
