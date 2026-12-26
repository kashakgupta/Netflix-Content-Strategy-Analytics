"""Execute directly with --live for the existing reader, or without flags for an isolated grant test."""
import os
import secrets
import sys
from time import perf_counter
from unittest.mock import patch

import pandas as pd
import psycopg2.extensions
from test_phase1 import ROOT, SQL, run

sys.path.insert(0, str(ROOT))
from src import analytics as bi
from src.data_loader import TABLES, CatalogueError, load_catalogue
from src.database import get_engine, test_connection as connection_status, read_query
from src import dashboard_cache


def verify():
    engine = get_engine()
    try:
        status = connection_status(engine)
        assert status == dict(database="netflix_db",login="netflix_reader",read_only="on")
        privileges = read_query(engine, """SELECT current_database(),
            has_schema_privilege(current_user,'netflix_clean','USAGE'),
            count(*) FILTER (WHERE has_table_privilege(oid,'SELECT')),
            count(*) FILTER (WHERE has_table_privilege(oid,'INSERT,UPDATE,DELETE,TRUNCATE'))
            FROM pg_class WHERE relnamespace='netflix_clean'::regnamespace
            AND relname IN ('netflix_cleaned','title_genres','title_countries','title_cast','title_directors')""")
        print("Live or replica access", tuple(privileges.iloc[0]))
        assert tuple(privileges.iloc[0]) == ("netflix_db",True,5,0)
        print("Verified reader, five readable and zero writable tables")
    finally:
        engine.dispose()
    dashboard_cache.refresh_data()
    with patch.object(dashboard_cache,"load_catalogue",wraps=load_catalogue) as loader:
        def timed(mode):
            start = perf_counter()
            cat = dashboard_cache.dashboard_data(mode)
            print(mode, "load seconds", round(perf_counter()-start,3))
            return cat
        ref = timed("csv")
        db = timed("postgres")
        warm = timed("postgres")
        assert loader.call_count == 2
    for name in TABLES:
        actual = getattr(db,name)
        pd.testing.assert_frame_equal(actual,getattr(ref,name))
        pd.testing.assert_frame_equal(actual,getattr(warm,name))
        print(name,actual.shape,"equal")
    start = perf_counter()
    for spec in [bi.Filters(),bi.Filters(countries=("India",),genres=("Dramas",)),
                 bi.Filters(types=("TV Show",),ratings=("TV-MA","TV-14"),addition_years=(2017,2020)),
                 bi.Filters(actor="kher"),bi.Filters(countries=("Unknown",)),bi.Filters(title="no-match-000")]:
        x,y = [bi.apply_filters(cat,spec) for cat in (db,ref)]
        for key in TABLES:
            pd.testing.assert_frame_equal(getattr(x,key),getattr(y,key))
        pd.testing.assert_series_equal(*[pd.Series(bi.kpis(z.titles,z.genres,z.countries,2020)) for z in (x,y)])
        print("Selection count",len(x.titles))
    print("Six paired filter and KPI checks in seconds",round(perf_counter()-start,3))


def isolated(conn,port):
    password = secrets.token_urlsafe(32)
    token = psycopg2.extensions.encrypt_password(password,"netflix_reader",conn,algorithm="scram-sha-256")
    conn.commit()
    with conn.cursor() as cur:
        cur.execute((SQL/"load_cleaned.sql").read_text())
        cur.execute((SQL/"reader.sql.in").read_text().replace("__VERIFIER__",token))
        os.environ.update(DB_USER="netflix_reader",DB_PASSWORD=password,DB_NAME="netflix_db",
                          DB_HOST="127.0.0.1",DB_PORT=str(port))
        try:
            load_catalogue("postgres")
        except CatalogueError as exc:
            assert password not in str(exc) and "PostgreSQL" in str(exc)
        else:
            raise AssertionError("Failure expected before grant")
        for _ in range(2):
            cur.execute((SQL/"grant_dashboard_read.sql").read_text())
            assert cur.fetchone()==("netflix_db",True,5,0)
    verify()


if __name__=="__main__":
    if "--live" in sys.argv:
        verify()
    else:
        run(isolated)
