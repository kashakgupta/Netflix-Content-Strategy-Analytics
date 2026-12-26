-- Run the whole file as postgres in the netflix_db Query Tool. Safe to repeat.
-- Use a fresh Query Tool tab with no other pending work.
BEGIN;
DO $check$
BEGIN
 IF current_database() <> 'netflix_db' THEN
    RAISE EXCEPTION 'Open the netflix_db Query Tool before running this file';
 END IF;
END $check$;
GRANT USAGE ON SCHEMA netflix_clean TO netflix_reader;
GRANT SELECT ON netflix_clean.netflix_cleaned, netflix_clean.title_genres,
    netflix_clean.title_countries, netflix_clean.title_cast, netflix_clean.title_directors
TO netflix_reader;
COMMIT;

SELECT current_database() AS database_name,
       has_schema_privilege('netflix_reader','netflix_clean','USAGE') AS schema_access,
       count(*) FILTER (WHERE has_table_privilege('netflix_reader', relation,'SELECT')) AS readable_tables,
       count(*) FILTER (WHERE has_table_privilege('netflix_reader', relation,'INSERT,UPDATE,DELETE,TRUNCATE')) AS writable_tables
FROM (VALUES ('netflix_clean.netflix_cleaned'),('netflix_clean.title_genres'),
             ('netflix_clean.title_countries'),('netflix_clean.title_cast'),
             ('netflix_clean.title_directors')) AS required(relation);
