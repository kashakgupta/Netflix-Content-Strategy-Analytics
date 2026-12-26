"""Catalogue metrics at title grain. All percentages are in percentage points of 100."""
from dataclasses import dataclass
from numbers import Integral
import numpy as np
import pandas as pd


def percent(part, total):
    return float(100 * part / total) if pd.notna(total) and total > 0 else np.nan


def pairs(titles, links, label):
    use = links.loc[links.show_id.isin(titles.show_id), ["show_id", label]].dropna().copy()
    use[label] = use[label].str.strip() if len(use) else use[label]
    return use.loc[~use[label].isin(["", "Unknown"])].drop_duplicates()


def annual_additions(titles):
    dated = titles.drop_duplicates("show_id").dropna(subset=["date_added"]).copy()
    dt = pd.to_datetime(dated.date_added)
    dated["year"] = dt.dt.year
    dated["month"] = dt.dt.month
    dated["movies"] = dated.type.eq("Movie")
    dated["series"] = dated.type.eq("TV Show")
    result = dated.groupby("year").agg(titles=("show_id","size"), movies=("movies","sum"),
                                       series=("series","sum"), months=("month","nunique"))
    result["movie_pct"] = result.movies.div(result.titles).mul(100)
    result["series_pct"] = result.series.div(result.titles).mul(100)
    complete = result.months.eq(12)
    adjacent = result.index.to_series().diff().eq(1)
    prior = result.titles.shift().replace(0, np.nan)
    result["yoy_pct"] = ((result.titles-prior)/prior*100).where(
        complete & complete.shift(fill_value=False) & adjacent)
    return result


def kpis(titles, genres, countries, year):
    """Return counts or NaN for undefined rates and means. Select whole titles before joining."""
    df = titles.drop_duplicates("show_id")
    n = len(df)
    movies = df.type.eq("Movie")
    shows = df.type.eq("TV Show")
    c = pairs(df, countries, "country")
    g = pairs(df, genres, "genre")
    annual = annual_additions(df)
    def mean(col, mask):
        values = pd.to_numeric(df.loc[mask, col], errors="coerce").dropna()
        return float(values.mean()) if len(values) else np.nan
    return {
        "total_titles": n, "movies": int(movies.sum()), "tv_shows": int(shows.sum()),
        "movie_share_pct": percent(movies.sum(), n), "tv_share_pct": percent(shows.sum(), n),
        "countries": c.country.nunique(), "genres": g.genre.nunique(),
        "avg_movie_minutes": mean("movie_duration_minutes", movies & df.movie_duration_minutes.gt(0)),
        "avg_tv_seasons": mean("tv_show_seasons", shows & df.tv_show_seasons.gt(0)),
        "annual_additions": int(annual.at[year,"titles"]) if year in annual.index else 0,
        "yoy_pct": annual.at[year,"yoy_pct"] if year in annual.index else np.nan,
        "international_coproductions": int(c.groupby("show_id").size().gt(1).sum()),
        "avg_delay_years": mean("content_age_at_addition", df.content_age_at_addition.ge(0))
    }


def concentration(counts):
    """Use assignments as the denominator. A multi-label title contributes to each label."""
    positive = counts[counts > 0]
    weights = positive / positive.sum()
    return {"labels": len(positive), "assignments": int(positive.sum()),
            "top5_pct": percent(positive.nlargest(5).sum(), positive.sum()),
            "hhi": float((weights**2).sum()) if len(weights) else np.nan}


def country_profile(titles, genres, countries):
    c = pairs(titles, countries, "country")
    g = pairs(titles, genres, "genre")
    joined = c.merge(g, on="show_id")
    result = c.groupby("country").show_id.nunique().to_frame("titles")
    counts = joined.groupby(["country", "genre"]).show_id.nunique().rename("n").reset_index()
    counts = counts.sort_values(["n", "genre"], ascending=[False,True])
    groups = counts.groupby("country")
    result["genre_labels"] = groups.size().reindex(result.index,fill_value=0)
    result["leading_genre"] = groups.genre.first()
    result["leading_genre_pct"] = 100 * groups.n.first() / result.titles
    weights = counts.n / groups.n.transform("sum")
    result["genre_hhi"] = weights.pow(2).groupby(counts.country).sum()
    return result.sort_values("titles", ascending=False, kind="stable")


def opportunity_matrix(titles, genres, end_year, min_base=20):
    """Two adjacent two-year windows. Return all labels, including excluded rows and reasons."""
    if min_base < 1:
        raise ValueError("A positive baseline is required")
    df = titles.drop_duplicates("show_id")
    annual = annual_additions(df)
    years = list(range(end_year - 3, end_year + 1))
    if not annual.months.reindex(years).eq(12).all():
        raise ValueError("Each comparison year needs all twelve observed months")
    base_n, recent_n = annual.loc[years, "titles"].to_numpy().reshape(2,2).sum(axis=1)
    benchmark = percent(recent_n - base_n, base_n)
    g = pairs(df, genres, "genre")
    matches = g.merge(df[["show_id","date_added"]], on="show_id", validate="many_to_one")
    matches["year"] = pd.to_datetime(matches.date_added).dt.year
    result = g.groupby("genre").show_id.nunique().to_frame("snapshot_titles")
    result["snapshot_pct"] = 100 * result.snapshot_titles / len(df)
    annual_g = matches.groupby(["genre","year"]).size().unstack(fill_value=0).reindex(
        index=result.index, columns=years, fill_value=0)
    base = result["baseline"] = annual_g.iloc[:,:2].sum(axis=1)
    recent = result["recent"] = annual_g.iloc[:,2:].sum(axis=1)
    result["growth_pct"] = (recent-base)*100/base.where(base>0)
    result["share_change_pp"] = 100*(recent/recent_n - base/base_n)
    result["exclusion"] = np.select([base.eq(0),base.lt(min_base),annual_g.iloc[:,:2].eq(0).any(axis=1)],
                                    ["Zero baseline","Below minimum","Missing baseline year"],default="")
    eligible = result.exclusion.eq("")
    cutoff = result.loc[eligible,"snapshot_titles"].median()
    large = result.snapshot_titles.ge(cutoff)
    fast = result.growth_pct.gt(benchmark)
    result["segment"] = np.select([~eligible,large & fast,fast,large],
        ["Excluded","Large / gaining share","Small / gaining share","Large / flat or losing share"],
        default="Small / flat or losing share")
    result["size_cutoff"] = cutoff
    result["benchmark_pct"] = benchmark
    return result.sort_values("snapshot_titles",ascending=False,kind="stable")


@dataclass(frozen=True)
class Filters:
    types: tuple = ()
    countries: tuple = ()
    genres: tuple = ()
    ratings: tuple = ()
    maturity: tuple = ()
    release_years: tuple | None = None
    addition_years: tuple | None = None
    title: str = ""
    actor: str = ""
    director: str = ""


def apply_filters(data, filters=Filters()):
    """OR within each list, AND across fields. None means no year restriction."""
    from src.data_loader import Catalogue, CatalogueError
    if not isinstance(filters, Filters):
        raise CatalogueError("Use a Filters object.")
    df = data.titles
    keep = pd.Series(True,index=df.index)
    for key in ("types","ratings","maturity","countries","genres"):
        items = getattr(filters,key)
        if not isinstance(items,(list,tuple,set)) or not all(isinstance(s,str) for s in items):
            raise CatalogueError(f"Invalid {key} selection.")
    for column,items in (("type",filters.types),("rating",filters.ratings),("maturity_group",filters.maturity)):
        if items:
            keep &= df[column].fillna("Unknown").isin(items)
    for column,bounds in (("release_year",filters.release_years),("year_added",filters.addition_years)):
        if bounds is None:
            continue
        if (not isinstance(bounds,(tuple,list)) or len(bounds)!=2 or
                not all(isinstance(n,Integral) and not isinstance(n,bool) for n in bounds) or bounds[0]>bounds[1]):
            raise CatalogueError(f"Invalid {column} range. Select a start and end year in order.")
        keep &= df[column].between(*bounds).fillna(False)
    for rel,label,items in ((data.genres,"genre",filters.genres),(data.countries,"country",filters.countries)):
        if items:
            match = df.show_id.isin(rel.loc[rel[label].isin(items),"show_id"])
            if "Unknown" in items:
                match |= ~df.show_id.isin(rel.show_id)
            keep &= match
    for field,query,rel in (("title",filters.title,df),("actor",filters.actor,data.cast),
                            ("director",filters.director,data.directors)):
        if not isinstance(query,str):
            raise CatalogueError("Enter a text search.")
        if query.strip():
            matches = rel[field].str.casefold().str.contains(query.strip().casefold(),regex=False,na=False)
            keep &= df.show_id.isin(rel.loc[matches,"show_id"])
    subset = df.loc[keep].copy()
    # Retain every credit and genre of selected titles, including co-producers.
    return Catalogue(data.source,subset,*(rel[rel.show_id.isin(subset.show_id)].copy()
                     for rel in (data.genres,data.countries,data.cast,data.directors)))


def distribution(titles, field="type"):
    """Unique titles per format, maturity, rating or season count."""
    df = titles.drop_duplicates("show_id")
    labels = df[field].astype("string").fillna("Unknown")
    counts = labels.value_counts().rename("titles").rename_axis(field).to_frame()
    counts["share_pct"] = counts.titles * 100 / len(df) if len(df) else np.nan
    return counts


def label_ranking(data, dimension, by=None):
    """Count distinct IDs per genre, country, actor or director and optional second dimension."""
    relations = {"genre":data.genres,"country":data.countries,"actor":data.cast,"director":data.directors}
    if dimension not in relations or by == dimension:
        raise ValueError("Choose distinct catalogue dimensions.")
    frame = pairs(data.titles,relations[dimension],dimension)
    keys = [dimension]
    if by:
        if by in relations:
            secondary = pairs(data.titles,relations[by],by)
        elif by in ("type","rating","maturity_group","year_added"):
            secondary = data.titles[["show_id",by]].copy()
            if by=="rating":
                secondary[by] = secondary[by].fillna("Unknown")
        else:
            raise ValueError("Unsupported breakdown.")
        frame = frame.merge(secondary,on="show_id")
        keys.append(by)
    result = frame.groupby(keys).show_id.nunique().rename("titles").reset_index()
    return result.sort_values(["titles",*keys],ascending=[False]+[True]*len(keys),ignore_index=True)


def numeric_profile(data, measure, by=None):
    """Return valid observation counts, mean and median in a single unit."""
    rules = {"minutes":("movie_duration_minutes","Movie"),"seasons":("tv_show_seasons","TV Show"),
             "delay":("content_age_at_addition",None)}
    if measure not in rules:
        raise ValueError("Choose minutes, seasons or delay.")
    col, kind = rules[measure]
    frame = data.titles.drop_duplicates("show_id")
    if kind:
        frame = frame[frame.type.eq(kind)]
    frame = frame[frame[col].ge(0 if kind is None else 1)]
    if by is None:
        return frame[col].agg(["count","mean","median"])
    if by in ("country","genre"):
        labels = data.countries if by=="country" else data.genres
        frame = frame[["show_id",col]].merge(pairs(frame,labels,by),on="show_id")
    elif by not in ("type","year_added","maturity_group"):
        raise ValueError("Unsupported numeric breakdown.")
    return frame.groupby(by)[col].agg(["count","mean","median"]).sort_values("count",ascending=False)


def strategic_insights(data):
    """Return evidence and research questions for the current selection."""
    n = data.titles.show_id.nunique()
    if not n:
        return []
    insights = []
    for field in ("genre","country"):
        ranking = label_ranking(data,field)
        if not ranking.empty:
            top = ranking.iloc[0]
            insights.append({"dimension":field, "label":top[field], "titles":int(top.titles),
                "base":n,"share_pct":percent(top.titles,n),
                "question":("Compare genre coverage with completion rates by market." if field=="genre"
                            else "Check production credits and regional rights before comparing markets."),
                "limitation":"Shares overlap and describe the filtered catalogue, not audience demand."})
    return insights
