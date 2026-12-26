import pandas as pd
import pytest
from src.analytics import kpis, annual_additions, opportunity_matrix, concentration


def test_cross_filter_preserves_other_credits_and_counts_once():
    from src.analytics import Filters, apply_filters, label_ranking
    from src.data_loader import Catalogue

    titles = sample().iloc[:3].copy()
    countries = pd.DataFrame({"show_id":[0,0,1,2], "country":["India","Canada","UK","India"]})
    genres = pd.DataFrame({"show_id":[0,0,1,2], "genre":["Drama","Action","Drama","Comedy"]})
    cast = pd.DataFrame(columns=["show_id","actor"])
    directors = pd.DataFrame(columns=["show_id","director"])
    cat = Catalogue("csv",titles,genres,countries,cast,directors)
    chosen = apply_filters(cat,Filters(countries=("India","Canada"), genres=("Drama",)))
    assert chosen.titles.show_id.tolist() == [0]
    assert set(chosen.countries.country) == {"India","Canada"}
    assert label_ranking(chosen,"genre").set_index("genre").titles.to_dict() == {"Action":1,"Drama":1}
    scores = kpis(chosen.titles,chosen.genres,chosen.countries,2017)
    assert scores["total_titles"] == scores["international_coproductions"] == 1


def sample():
    dates = pd.date_range("2017-01-01", periods=48, freq="MS")
    return pd.DataFrame(dict(show_id=range(48), type="Movie", date_added=dates,
                             movie_duration_minutes=90, tv_show_seasons=None,
                             content_age_at_addition=1))


def test_kpis_deduplicate_relationships_and_ids():
    data = sample().iloc[:2]
    genres = pd.DataFrame({"show_id":[0,0,1,3], "genre":["A","A","B","C"]})
    countries = pd.DataFrame({"show_id":[0,0,0,1], "country":["A","B","A","Unknown"]})
    result = kpis(pd.concat([data,data]),genres,countries,2017)
    assert result["international_coproductions"] == 1
    assert result["total_titles"] == result["countries"] == result["genres"] == 2
    assert result["movie_share_pct"] == 100 and result["avg_movie_minutes"] == 90
    assert pd.isna(result["avg_tv_seasons"]) and pd.isna(result["yoy_pct"])
    empty = kpis(data.iloc[:0],genres,countries,2020)
    assert empty["total_titles"] == 0 and pd.isna(empty["movie_share_pct"])
    assert pd.isna(concentration(pd.Series(dtype=int))["hhi"])


def test_exclusions_and_zero_growth():
    df = sample()
    pairs = pd.concat([df[["show_id"]].assign(genre="All"),
                       df.iloc[:24][["show_id"]].assign(genre="Earlier"),
                       df.iloc[24:][["show_id"]].assign(genre="Later")])
    matrix = opportunity_matrix(df,pairs,2020)
    assert matrix.loc["Earlier","growth_pct"] == -100
    assert matrix.loc["All","growth_pct"] == 0
    assert matrix.loc["Later","exclusion"] == "Zero baseline"
    assert pd.isna(matrix.loc["Later","growth_pct"])
    assert opportunity_matrix(df,pairs,2020,25).loc["Earlier","exclusion"] == "Below minimum"


def test_incomplete_and_nonadjacent_periods():
    df = sample().iloc[1:]
    assert pd.isna(annual_additions(df).loc[2018,"yoy_pct"])
    with pytest.raises(ValueError,match="twelve"):
        opportunity_matrix(df,df[["show_id"]].assign(genre="A"),2020)
    assert pd.isna(annual_additions(df[df.date_added.dt.year!=2019]).loc[2020,"yoy_pct"])
