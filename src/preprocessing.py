"""Transform corrected catalogue records without modifying the input."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LINKS = {"genres": ("listed_in", "genre"), "countries": ("country", "country"),
         "cast": ("cast", "actor"), "directors": ("director", "director")}
GROUPS = {"Children": ("TV-Y", "TV-Y7", "TV-Y7-FV"),
          "Family": ("G", "PG", "TV-G", "TV-PG"),
          "Teen": ("TV-14", "PG-13"), "Adult": ("TV-MA", "R", "NC-17")}
RATINGS = {code: label for label, codes in GROUPS.items() for code in codes}


def tokens(value):
    if pd.isna(value):
        return []
    values = (" ".join(part.split()) for part in value.split(","))
    return list(dict.fromkeys(x for x in values if x and x.casefold() != "unknown"))


def clean_titles(raw):
    # Collapse only identical rows. A conflicting ID requires human review.
    df = raw.drop_duplicates().copy().reset_index(drop=True)
    for col in df.columns.difference(["release_year"]):
        df[col] = df[col].astype("string").str.strip().replace("", pd.NA)
    if df.show_id.isna().any() or not df.show_id.is_unique:
        raise ValueError("Blank or conflicting show IDs")
    df["type"] = df.type.str.casefold().map({"movie": "Movie", "tv show": "TV Show"})
    if df.type.isna().any():
        raise ValueError("Unexpected content type")
    df["release_year"] = pd.to_numeric(df.release_year).astype("Int64")
    df["release_decade"] = df.release_year // 10 * 10
    links = {}
    for name, (source, target) in LINKS.items():
        lists = df[source].map(tokens)
        df[source] = lists.str.join(", ").replace("", pd.NA).astype("string")
        links[name] = (df[["show_id"]].assign(**{target: lists}).explode(target)
                       .dropna().drop_duplicates().reset_index(drop=True))
        if name in ("genres", "countries"):
            df[target + "_count"] = lists.str.len().astype("Int64")
    df["international_coproduction"] = df.country_count.gt(1).mask(df.country_count.eq(0))

    dates = pd.to_datetime(df.date_added, format="%B %d, %Y", errors="coerce")
    df["invalid_date"] = df.date_added.notna() & dates.isna()
    df["date_added"] = dates
    df["year_added"] = dates.dt.year.astype("Int64")
    df["month_added"] = dates.dt.month_name().astype("string")
    df["month_number"] = dates.dt.month.astype("Int64")
    df["quarter_added"] = dates.dt.quarter.astype("Int64")
    df["day_added"] = dates.dt.day.astype("Int64")
    df["addition_delay_years"] = df.year_added - df.release_year
    df["negative_delay"] = df.addition_delay_years.lt(0)
    df["content_age_at_addition"] = df.addition_delay_years.mask(df.negative_delay)

    movie = df.type.eq("Movie")
    fix = movie & df.duration.isna() & df.rating.str.fullmatch(r"[1-9]\d* min", na=False)
    df["runtime_recovered"] = fix
    df.loc[fix, "duration"] = df.loc[fix, "rating"]
    df.loc[fix, "rating"] = pd.NA
    df["rating"] = df.rating.str.upper()
    df["maturity_group"] = df.rating.map(RATINGS).fillna("Unclassified")
    mins = df.duration.str.fullmatch(r"[1-9]\d* min", na=False)
    seasons = df.duration.str.fullmatch(r"1 Season|(?:[2-9]|[1-9]\d+) Seasons", na=False)
    valid = (movie & mins) | (~movie & seasons)
    df["invalid_duration"] = df.duration.notna() & ~valid
    value = df.duration.where(valid).str.extract(r"^(\d+)", expand=False).astype("Int64")
    df["duration_value"] = value
    df["duration_unit"] = df.type.map({"Movie": "minutes", "TV Show": "seasons"}).where(valid)
    df["movie_duration_minutes"] = value.where(movie)
    df["tv_show_seasons"] = value.where(~movie)
    df["movie_duration_category"] = pd.cut(df.movie_duration_minutes, [0, 89, 119, float("inf")],
                                              labels=["<90", "90-119", "120+"]).astype("string")
    df["tv_show_season_category"] = pd.cut(df.tv_show_seasons, [0, 1, 3, float("inf")],
                                              labels=["1", "2-3", "4+"]).astype("string")
    df["possible_duplicate"] = df.duplicated(subset=list(raw.columns.drop("show_id")), keep=False)
    validate(raw, df, links)
    return df, links


def validate(raw, df, links):
    if len(raw.drop_duplicates()) != len(df) or not df.show_id.is_unique or df.title.isna().any():
        raise ValueError("Title integrity failure")
    if not df.release_year.dropna().between(1000, 9999).all():
        raise ValueError("Invalid release year")
    if not pd.api.types.is_datetime64_any_dtype(df.date_added):
        raise ValueError("Date conversion failed")
    movie = df.type.eq("Movie")
    if (df.loc[movie, "tv_show_seasons"].notna().any() or
            df.loc[~movie, "movie_duration_minutes"].notna().any() or
            df.duration_value.dropna().le(0).any() or df.content_age_at_addition.dropna().lt(0).any()):
        raise ValueError("Invalid units or age")
    for name, (source, target) in LINKS.items():
        pairs = links[name]
        if pairs.duplicated().any() or not pairs.show_id.isin(df.show_id).all() or pairs.isna().any().any():
            raise ValueError(f"Invalid {name} relationship")
        actual = pairs.groupby("show_id")[target].agg(list).to_dict()
        if any(tokens(val) != actual.get(key, []) for key, val in zip(df.show_id, df[source])):
            raise ValueError(f"Relationship mismatch for {name}")


def quality_report(raw, df):
    result = pd.DataFrame(index=raw.columns)
    for prefix, frame in (("before", raw), ("after", df[raw.columns])):
        result[prefix + "_dtype"] = frame.dtypes.astype(str)
        result[prefix + "_missing"] = frame.isna().sum()
        result[prefix + "_missing_pct"] = frame.isna().mean().mul(100).round(2)
    return result.rename_axis("column")


def save_outputs(raw, df, links, root=ROOT):
    validate(raw, df, links)
    data = Path(root) / "data/processed"
    reports = Path(root) / "results/tables/phase3"
    for folder in (data, reports):
        folder.mkdir(parents=True, exist_ok=True)
    for key, table in {"cleaned": df, **links}.items():
        table.to_csv(data / f"netflix_{key}.csv", index=False, date_format="%Y-%m-%d")
    quality_report(raw, df).to_csv(reports / "quality_comparison.csv")
    flags = ["invalid_date", "invalid_duration", "negative_delay", "runtime_recovered", "possible_duplicate"]
    df.loc[df[flags].fillna(False).any(axis=1),
           ["show_id", "type", "release_year", "date_added", "addition_delay_years"] + flags
           ].to_csv(reports / "review_flags.csv", index=False)
    df.isna().sum().rename("missing").to_csv(reports / "all_fields_missing.csv", index_label="column")
