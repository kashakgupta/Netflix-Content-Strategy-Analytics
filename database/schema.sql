-- Fresh database only. IF NOT EXISTS leaves the legacy table intact.
CREATE TABLE IF NOT EXISTS public.netflix_titles (
 show_id text PRIMARY KEY, type text, title text, director text, casts text,
 country text, date_added text, release_year integer, rating text,
 duration text, listed_in text, description text
);
