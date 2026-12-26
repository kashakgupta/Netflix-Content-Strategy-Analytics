-- psql from project root. The staging table vanishes at commit.
\set ON_ERROR_STOP on
BEGIN;
CREATE TEMP TABLE incoming (
 show_id text PRIMARY KEY, type text, title text, director text, "cast" text,
 country text, date_added text, release_year integer, rating text,
 duration text, listed_in text, description text
) ON COMMIT DROP;
\copy incoming FROM 'data/raw/netflix_titles.csv' WITH (FORMAT csv, HEADER match, ENCODING 'UTF8')
LOCK TABLE public.netflix_titles IN SHARE ROW EXCLUSIVE MODE;
DO $$
BEGIN
 IF NOT EXISTS (SELECT FROM incoming) OR EXISTS (SELECT FROM incoming WHERE trim(show_id)='') THEN
   RAISE EXCEPTION 'Empty import or blank ID';
 END IF;
 IF NOT EXISTS (SELECT FROM public.netflix_titles) THEN
   INSERT INTO public.netflix_titles
    (show_id,type,title,director,casts,country,date_added,release_year,rating,duration,listed_in,description)
   SELECT * FROM incoming;
 END IF;
 -- Both directions catch changed, extra, missing and duplicate rows.
 IF EXISTS (
   WITH target AS (SELECT show_id,type,title,director,casts,country,date_added,
     release_year::integer,rating,duration,listed_in,description FROM public.netflix_titles)
   (TABLE target EXCEPT ALL TABLE incoming) UNION ALL (TABLE incoming EXCEPT ALL TABLE target)
 ) THEN RAISE EXCEPTION 'Existing data differs from CSV. No changes committed.';
 END IF;
END $$;
COMMIT;
