"""Single source boundary for the Streamlit dashboard. No implicit fallback."""
from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import dotenv_values
import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.database import ROOT, get_engine
from src.preprocessing import LINKS

DATA = ROOT / "data/processed"
TABLES = {"titles":"netflix_cleaned", **{k:f"title_{k}" for k in LINKS}}
FILES = {key: ("netflix_cleaned.csv" if key == "titles" else f"netflix_{key}.csv") for key in TABLES}
INTEGER = """release_year release_decade genre_count country_count year_added month_number
quarter_added day_added addition_delay_years content_age_at_addition duration_value
movie_duration_minutes tv_show_seasons""".split()
BOOLEAN = """international_coproduction invalid_date negative_delay runtime_recovered
invalid_duration possible_duplicate""".split()
TEXT = """show_id type title director cast country rating duration listed_in description
month_added maturity_group duration_unit movie_duration_category tv_show_season_category""".split()
COLUMNS = TEXT + INTEGER + BOOLEAN + ["date_added"]


class CatalogueError(ValueError):
    """A safe message that can be shown directly to a dashboard user."""


@dataclass
class Catalogue:
    source: str
    titles: pd.DataFrame
    genres: pd.DataFrame
    countries: pd.DataFrame
    cast: pd.DataFrame
    directors: pd.DataFrame


def source_mode(source=None):
    """Explicit settings win. Community Cloud checks out repos under /mount/src."""
    if source is None:
        source = os.getenv("DATA_SOURCE")
    if source is None:
        default = "csv" if ROOT.as_posix().startswith("/mount/src/") else "postgres"
        source = dotenv_values(ROOT / ".env", interpolate=False).get("DATA_SOURCE", default)
    if not isinstance(source,str) or source.strip().lower() not in ("postgres","csv"):
        raise CatalogueError("Set DATA_SOURCE to postgres or csv.")
    return source.strip().lower()


def _postgres():
    try:
        engine = get_engine()
    except ValueError as error:
        raise CatalogueError(str(error)) from None
    except (RuntimeError, OSError, ImportError):
        raise CatalogueError("The local database credential could not be loaded.") from None
    try:
        with engine.connect().execution_options(isolation_level="REPEATABLE READ") as conn:
            if conn.scalar(text("SHOW transaction_read_only")) != "on":
                raise CatalogueError("A read-only PostgreSQL session is required.")
            frames = {key: pd.read_sql_query(text(f"SELECT * FROM netflix_clean.{name}"),conn)
                      for key,name in TABLES.items()}
            summary = conn.execute(text("SELECT titles,movies,shows FROM netflix_bi.summary")).one()
            return frames, tuple(summary)
    except SQLAlchemyError:
        raise CatalogueError("PostgreSQL load failed. Check the service, reader login and access to netflix_clean and netflix_bi.summary.") from None
    finally:
        engine.dispose()


def _csv(folder):
    frames = {}
    for key, file in FILES.items():
        try:
            frames[key] = pd.read_csv(Path(folder)/file, dtype="string", keep_default_na=False, na_values=[""])
        except (OSError, UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError):
            raise CatalogueError(f"Cannot read {file}. Check the Phase 3 CSV exports and UTF-8 encoding.") from None
    return frames


def normalize(frames, mode, summary=None):
    for key, file in FILES.items():
        required = COLUMNS if key == "titles" else ["show_id", LINKS[key][1]]
        if key not in frames or not set(required).issubset(frames[key]):
            raise CatalogueError(f"Missing required columns in {file}. Regenerate the Phase 3 tables.")
        if frames[key].empty:
            raise CatalogueError(f"Empty source table for {key}. Check the selected data source.")
    df = frames["titles"][COLUMNS].copy()
    df[TEXT] = df[TEXT].astype("string")
    for field in ("show_id","title","type","maturity_group"):
        if df[field].fillna("").str.strip().eq("").any():
            raise CatalogueError(f"Missing values in {field}.")
    if not df.show_id.is_unique or not df.type.isin(["Movie","TV Show"]).all():
        raise CatalogueError("Repeated catalogue ID or invalid content type.")
    for field in INTEGER:
        try:
            numeric = pd.to_numeric(df[field], errors="raise")
            if not numeric.dropna().mod(1).eq(0).all():
                raise ValueError
            values = numeric.astype("Int64")
            if not values.isna().equals(df[field].isna()):
                raise ValueError
            df[field] = values
        except (TypeError, ValueError, OverflowError):
            raise CatalogueError(f"Invalid integer in {field}.") from None
    for field in BOOLEAN:
        raw = df[field].astype("string").str.lower()
        if not raw.dropna().isin(["true","false"]).all():
            raise CatalogueError(f"Invalid boolean in {field}.")
        df[field] = raw.map({"true":True,"false":False}).astype("boolean")
    dates = pd.to_datetime(df.date_added, format="%Y-%m-%d",errors="coerce")
    if not dates.isna().equals(df.date_added.isna()):
        raise CatalogueError("Invalid date_added. Expected ISO dates or nulls.")
    df["date_added"] = dates
    for field,expected in [("year_added",dates.dt.year),("month_number",dates.dt.month),
                           ("day_added",dates.dt.day),("quarter_added",dates.dt.quarter)]:
        if not df[field].equals(expected.astype("Int64")):
            raise CatalogueError(f"Inconsistent date field {field}.")
    movie = df.type.eq("Movie")
    length = df.movie_duration_minutes.combine_first(df.tv_show_seasons)
    if (not df.release_year.between(1000,9999).fillna(False).all() or
            not length.dropna().gt(0).all() or not df.duration_value.equals(length) or
            df.loc[movie,"tv_show_seasons"].notna().any() or df.loc[~movie,"movie_duration_minutes"].notna().any()
            or not df.duration_unit[length.notna() & movie].eq("minutes").fillna(False).all()
            or not df.duration_unit[length.notna() & ~movie].eq("seasons").fillna(False).all()
            or df.content_age_at_addition.dropna().lt(0).any()):
        raise CatalogueError("Check release years, duration units and addition delays.")
    if summary is not None and summary != (len(df),int(movie.sum()),int((~movie).sum())):
        raise CatalogueError("The PostgreSQL summary and cleaned titles disagree.")
    result = {"titles":df.sort_values("show_id",ignore_index=True)}
    for key, (_,label) in LINKS.items():
        pairs = frames[key][["show_id",label]].astype("string")
        if (pairs.isna().any().any() or pairs[label].str.strip().isin(["","Unknown"]).any()
                or pairs.duplicated().any() or not pairs.show_id.isin(df.show_id).all()):
            raise CatalogueError(f"Invalid, orphaned or repeated {key} relationship.")
        if key in ("genres","countries"):
            counts = df.show_id.map(pairs.show_id.value_counts()).fillna(0).astype("Int64")
            if not counts.equals(df[label+"_count"]):
                raise CatalogueError(f"Inconsistent {key} counts.")
        result[key] = pairs.sort_values(["show_id",label],ignore_index=True)
    return Catalogue(mode, **result)


def load_catalogue(source=None, folder=DATA):
    mode = source_mode(source)
    if mode == "csv":
        return normalize(_csv(folder),mode)
    frames, summary = _postgres()
    return normalize(frames, mode, summary)
