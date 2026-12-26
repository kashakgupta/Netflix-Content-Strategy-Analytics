"""Run with python -m database.validate_phase8 from the project root."""
from math import isclose
from datetime import datetime

import pandas as pd
from sqlalchemy import text

from src import analytics as bi
from src.data_loader import TABLES, load_catalogue
from src.database import ROOT, get_engine
from src.preprocessing import LINKS


def check_source(cat):
    path = ROOT / "data/raw/netflix_titles.csv"
    assert path.read_bytes() == (ROOT / "netflix_titles.csv").read_bytes()
    raw = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df = cat.titles
    assert len(raw) == raw.show_id.nunique() == len(df) == df.show_id.nunique() == 8807
    assert not raw.duplicated().any() and not raw.show_id.str.strip().eq("").any()
    raw = raw.set_index("show_id").loc[df.show_id].reset_index()
    for name, (field, label) in LINKS.items():
        expected = {(key, " ".join(part.split()))
                    for key, value in zip(raw.show_id, raw[field])
                    for part in value.split(",") if part.strip().lower() not in ("", "unknown")}
        pairs = getattr(cat, name)
        assert len(pairs) == len(expected)
        assert set(pairs[["show_id", label]].itertuples(index=False, name=None)) == expected, name
        assert set(df.loc[df[field].isna(), "show_id"]) == set(df.show_id) - set(pairs.show_id)
        print(name, len(expected), "distinct pairs")
    dates = raw.date_added.map(lambda s: datetime.strptime(s.strip(), "%B %d, %Y") if s.strip() else pd.NaT)
    assert dates.equals(df.date_added) and dates.isna().sum() == 10
    gap = dates.dt.year - raw.release_year.astype(int)
    pd.testing.assert_series_equal(gap.where(gap >= 0).astype("Int64"), df.content_age_at_addition,
                                   check_names=False)
    assert (gap < 0).equals(df.negative_delay.fillna(False).astype(bool))
    recovered = raw.duration.eq("")
    assert recovered.sum() == 3 and recovered.equals(df.runtime_recovered.astype(bool))
    assert raw.rating.mask(recovered, "").eq(df.rating.fillna("")).all()
    for row, clean in zip(raw.itertuples(), df.itertuples()):
        value, unit = (row.duration or row.rating).split()
        if row.type == "Movie":
            assert unit == "min" and clean.movie_duration_minutes == int(value)
        else:
            assert unit == ("Season" if value == "1" else "Seasons")
            assert clean.tv_show_seasons == int(value)
    print("Undated, negative gaps, same year, repaired runtimes:",
          dates.isna().sum(), (gap < 0).sum(), (gap == 0).sum(), recovered.sum())


def check_sql(conn, cat):
    assert conn.scalar(text("SHOW transaction_read_only")) == "on"
    for name, (_, label) in LINKS.items():
        query = f"SELECT {label}, count(DISTINCT show_id) FROM netflix_clean.{TABLES[name]} GROUP BY 1"
        counts = dict(conn.execute(text(query)).all())
        ranking = bi.label_ranking(cat, label).set_index(label).titles
        assert ranking.is_monotonic_decreasing and ranking.to_dict() == counts, label
        print(label, len(counts), "ranked labels matched")
    years = conn.execute(text("""
        SELECT extract(year FROM date_added)::int, count(DISTINCT show_id),
               count(DISTINCT show_id) FILTER (WHERE type='Movie'),
               count(DISTINCT show_id) FILTER (WHERE type='TV Show'),
               count(DISTINCT extract(month FROM date_added))
        FROM netflix_clean.netflix_cleaned WHERE date_added IS NOT NULL
        GROUP BY 1 ORDER BY 1""")).all()
    annual = bi.annual_additions(cat.titles)
    assert years == list(annual[["titles","movies","series","months"]].itertuples(name=None))
    print(len(years), "annual groups matched")
    metrics = conn.execute(text("""
        WITH totals AS (
          SELECT count(DISTINCT show_id) total_titles,
                 count(DISTINCT show_id) FILTER (WHERE type='Movie') movies,
                 count(DISTINCT show_id) FILTER (WHERE type='TV Show') tv_shows,
                 avg(movie_duration_minutes) avg_movie_minutes, avg(tv_show_seasons) avg_tv_seasons,
                 avg(content_age_at_addition) avg_delay_years,
                 count(DISTINCT show_id) FILTER (WHERE year_added=2020) annual_additions,
                 count(DISTINCT show_id) FILTER (WHERE year_added=2019) prior
          FROM netflix_clean.netflix_cleaned)
        SELECT total_titles, movies, tv_shows, avg_movie_minutes, avg_tv_seasons,
               avg_delay_years, annual_additions, 100.0*(annual_additions-prior)/nullif(prior,0) yoy_pct,
               100.0*movies/total_titles movie_share_pct, 100.0*tv_shows/total_titles tv_share_pct,
               (SELECT count(DISTINCT genre) FROM netflix_clean.title_genres) genres,
               (SELECT count(DISTINCT country) FROM netflix_clean.title_countries) countries,
               (SELECT count(*) FROM (SELECT show_id FROM netflix_clean.title_countries
                 GROUP BY show_id HAVING count(DISTINCT country)>1) multi) international_coproductions
        FROM totals""")).mappings().one()
    scores = bi.kpis(cat.titles, cat.genres, cat.countries, 2020)
    saved = pd.read_csv(ROOT / "results/tables/phase5/kpis.csv").set_index("metric").value
    assert set(metrics) == set(scores) == set(saved.index)
    for key, value in scores.items():
        assert isclose(value, float(metrics[key]), rel_tol=1e-12), key
        assert isclose(value, saved[key], abs_tol=0.00000051), key
    print(len(scores), "KPIs match SQL and the notebook scorecard")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run validation without Python optimization.")
    csv = load_catalogue("csv")
    check_source(csv)
    live = load_catalogue("postgres")
    for table in TABLES:
        pd.testing.assert_frame_equal(getattr(csv, table), getattr(live, table))
    with get_engine().connect().execution_options(isolation_level="REPEATABLE READ") as connection:
        check_sql(connection, csv)
