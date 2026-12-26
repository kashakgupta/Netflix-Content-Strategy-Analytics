from pathlib import PurePosixPath
from unittest.mock import patch

import pandas as pd
import pytest

from src import analytics as bi
from src import visualizations as charts
from src import data_loader as dl
from src.dashboard_cache import dashboard_data, refresh_data


@pytest.fixture(scope="module")
def data():
    return dl.load_catalogue("csv")


def test_combined_filters(data):
    selection = bi.apply_filters(data,bi.Filters(countries=("India","Canada"),genres=("Dramas","Comedies"),
        types=("Movie",),release_years=(1990,2019),addition_years=(2016,2020),
        ratings=("TV-MA","TV-14"),maturity=("Adult","Teen")))
    expected = data.titles.loc[data.titles.type.eq("Movie") & data.titles.release_year.between(1990,2019)
        & data.titles.year_added.between(2016,2020) & data.titles.rating.isin(["TV-MA","TV-14"])
        & data.titles.maturity_group.isin(["Adult","Teen"])]
    countries = data.countries.query("country in ['India','Canada']").show_id
    genres = data.genres.query("genre in ['Dramas','Comedies']").show_id
    assert set(selection.titles.show_id)==set(expected.show_id)&set(countries)&set(genres)
    assert len(selection.titles)>0 and selection.titles.show_id.is_unique
    assert selection.cast.show_id.isin(selection.titles.show_id).all()
    assert bi.apply_filters(data).titles.equals(data.titles)
    assert bi.apply_filters(data,bi.Filters(countries=("Unknown",))).titles.country.isna().all()
    assert bi.apply_filters(data,bi.Filters(ratings=("Unknown",))).titles.rating.isna().all()


def test_search(data):
    for key,field in (("actor","cast"),("director","director"),("title","title")):
        pick = data.titles.dropna(subset=[field]).iloc[0]
        label = pick[field].split(",")[0]
        result = bi.apply_filters(data,bi.Filters(**{key:label.swapcase()}))
        assert pick.show_id in result.titles.show_id.to_list()
    assert bi.apply_filters(data,bi.Filters(title=".*")).titles.empty
    with pytest.raises(dl.CatalogueError):
        bi.apply_filters(data,bi.Filters(release_years=(2000,1900)))


def test_metrics(data):
    assert bi.numeric_profile(data,"minutes")["count"]==len(data.titles.query('type=="Movie"'))
    assert bi.numeric_profile(data,"seasons")["median"]==1
    assert bi.numeric_profile(data,"delay","country")["mean"].min()>=0
    for dimension, by in [("actor","country"),("director","genre"),("genre","type")]:
        ranks=bi.label_ranking(data,dimension,by)
        assert ranks.titles.gt(0).all() and not ranks.duplicated([dimension,by]).any()
    assert len(bi.strategic_insights(data))==2


def test_empty(data):
    empty=bi.apply_filters(data,bi.Filters(title="definitely unmatched ***"))
    assert not bi.strategic_insights(empty)
    assert bi.distribution(empty.titles).empty
    assert bi.label_ranking(empty,"actor").empty
    assert bi.numeric_profile(empty,"seasons","genre").empty
    assert bi.kpis(empty.titles,empty.genres,empty.countries,2020)["total_titles"]==0
    assert charts.ranking(pd.DataFrame(),"country","Countries").layout.annotations


def test_charts(data):
    country=bi.label_ranking(data,"country")
    mapped=country.merge(pd.read_csv(dl.ROOT/"src/country_codes.csv"),on="country")
    matrix=bi.opportunity_matrix(data.titles,data.genres,2020)
    for fig in [charts.ranking(country,"country","Countries"),
                charts.donut(bi.distribution(data.titles).titles,"Mix"),
                charts.trend(bi.annual_additions(data.titles),"Additions",stacked=True),
                charts.histogram(data.titles.movie_duration_minutes,"Films","Minutes"),
                charts.heatmap(pd.DataFrame([[2,4],[3,1]]),"Comparison"),
                charts.world_map(mapped), charts.opportunity_chart(matrix)]:
        assert fig.data and fig.layout.autosize and fig.to_json()


def test_source_defaults_and_precedence(monkeypatch):
    monkeypatch.delenv("DATA_SOURCE", raising=False)
    with patch.object(dl, "dotenv_values", return_value={}) as config:
        for root in ("/home/dev/project", "/mount/src-other/project"):
            monkeypatch.setattr(dl, "ROOT", PurePosixPath(root))
            assert dl.source_mode() == "postgres"
        monkeypatch.setattr(dl, "ROOT", PurePosixPath("/mount/src/netflix-content-strategy-analytics"))
        assert dl.source_mode() == "csv"
        config.return_value = {"DATA_SOURCE": "postgres"}
        assert dl.source_mode() == "postgres"
        monkeypatch.setenv("DATA_SOURCE", " CSV ")
        assert dl.source_mode() == "csv"
        assert dl.source_mode("postgres") == "postgres"


def test_cloud_csv_without_credentials(monkeypatch):
    monkeypatch.delenv("DATA_SOURCE", raising=False)
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    monkeypatch.setattr(dl, "ROOT", PurePosixPath("/mount/src/netflix-content-strategy-analytics"))
    refresh_data()
    with patch.object(dl, "dotenv_values", return_value={}), patch.object(
        dl, "get_engine", side_effect=AssertionError("CSV must never access PostgreSQL")
    ):
        catalogue = dashboard_data()
        assert catalogue.source == "csv"
        assert len(catalogue.titles) == catalogue.titles.show_id.nunique() == 8807
    refresh_data()


def test_config(monkeypatch):
    monkeypatch.setenv("DATA_SOURCE","CSV")
    assert dl.source_mode()=="csv"
    with pytest.raises(dl.CatalogueError):
        dl.load_catalogue("automatic")
    with patch.object(pd,"read_csv",side_effect=FileNotFoundError):
        with pytest.raises(dl.CatalogueError,match="Cannot read"):
            dl.load_catalogue("csv")
    monkeypatch.setenv("DB_PASSWORD","")
    monkeypatch.setenv("DB_USER","missing_reader")
    with pytest.raises(dl.CatalogueError,match="DB_PASSWORD"):
        dl.load_catalogue("postgres")


@pytest.mark.parametrize("col,value", [("date_added","2022-02-30"),("year_added","bad"),
                                        ("release_year","2020.5"),("invalid_date","not a bool")])
def test_invalid_values(col,value):
    frames=dl._csv(dl.DATA)
    frames["titles"].loc[0,col]=value
    with pytest.raises(dl.CatalogueError):
        dl.normalize(frames,"csv")


def test_invalid_tables():
    frames=dl._csv(dl.DATA)
    for broken in [frames["titles"].iloc[:0],frames["titles"].drop(columns="title")]:
        with pytest.raises(dl.CatalogueError):
            dl.normalize(dict(frames,titles=broken),"csv")
    frames["countries"].loc[0,"show_id"]="missing"
    with pytest.raises(dl.CatalogueError,match="relationship"):
        dl.normalize(frames,"csv")


def test_no_fallback_and_cache(data):
    refresh_data()
    with patch("src.dashboard_cache.load_catalogue",return_value=data) as loader:
        first=dashboard_data("csv")
        first.titles.loc[0,"title"]="changed"
        assert dashboard_data("csv").titles.loc[0,"title"]!="changed"
        loader.assert_called_once_with("csv")
    refresh_data()
    with patch("src.data_loader.get_engine") as engine,patch("src.data_loader._csv") as csv:
        engine.return_value.connect.side_effect=dl.SQLAlchemyError("secret-for-test")
        with pytest.raises(dl.CatalogueError) as exc:
            dl.load_catalogue("postgres")
        assert "secret-for-test" not in str(exc.value)
        csv.assert_not_called()
