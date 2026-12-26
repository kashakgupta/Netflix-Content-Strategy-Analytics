-- Phase 0. Run the whole statement in the netflix_db Query Tool.
-- Count readable ordinary tables only. Views are listed without running them.
WITH inventory AS (
    SELECT c.oid, n.nspname AS schema_name, c.relname AS object_name,
           CASE c.relkind WHEN 'r' THEN 'table' WHEN 'p' THEN 'partitioned table'
                WHEN 'v' THEN 'view' WHEN 'm' THEN 'materialized view' END AS kind,
           CASE WHEN c.relkind = 'r' AND has_table_privilege(c.oid, 'SELECT')
                THEN (xpath('/row/total/text()', query_to_xml(
                    format('SELECT count(*) AS total FROM ONLY %I.%I', n.nspname, c.relname),
                    false, true, '')))[1]::text::bigint END AS visible_rows
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'v', 'm')
)
SELECT current_database() AS database_name, current_setting('server_version') AS version,
       i.schema_name, i.object_name, i.kind, i.visible_rows,
       (SELECT string_agg(format('%I %s', a.attname, format_type(a.atttypid, a.atttypmod)),
                          ', ' ORDER BY a.attnum)
        FROM pg_attribute a
        WHERE a.attrelid = i.oid AND a.attnum > 0 AND NOT a.attisdropped) AS columns
FROM (VALUES (1)) AS anchor(id)
LEFT JOIN inventory i ON true
ORDER BY i.kind, i.object_name;
