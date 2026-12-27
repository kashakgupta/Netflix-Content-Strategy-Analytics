"""Functional checks using CSV by default, or set DASHBOARD_TEST_SOURCE=postgres."""
import json
import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def app():
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("DATA_SOURCE",os.getenv("DASHBOARD_TEST_SOURCE","csv"))
        yield AppTest.from_file(str(ROOT/"dashboard/app.py"),default_timeout=60).run()


def check(app):
    assert not app.exception, [e.message for e in app.exception]
    assert not app.error, [e.value for e in app.error]


def test_all_pages(app):
    check(app)
    assert len(app.get("plotly_chart"))==5
    for page in sorted((ROOT/"dashboard/views").glob("*.py")):
        app.switch_page("views/"+page.name).run()
        check(app)
        if page.stem=="trends":
            delay=json.loads(app.get("plotly_chart")[-1].proto.spec)["data"][0]
            assert delay["xbins"]["start"]==-0.5 and delay["xbins"]["size"]==1
        if page.stem not in ("explorer","about"):
            assert app.get("plotly_chart"),page.name
    app.switch_page("views/overview.py").run()


def test_filters_and_search(app):
    app.multiselect(key="flt_country").select("India").run()
    app.multiselect(key="flt_genre").select("Dramas").run()
    check(app)
    assert len(app.session_state["_selection"].titles)==662
    app.switch_page("views/explorer.py").run()
    check(app)
    assert len(app.dataframe[0].value)==662
    app.text_input(key="search_actor").set_value("kher").run()
    check(app)
    matches=app.dataframe[0].value
    assert 0<len(matches)<662 and matches["Cast"].str.contains("kher",case=False).all()
    assert len(app.get("download_button"))==1
    app.text_input(key="search_title").set_value("nothing --- 0000").run()
    check(app)
    assert not app.get("download_button") and app.info
    app.button(key="reset").click().run()
    check(app)
    assert len(app.dataframe[0].value)==len(app.session_state["_full"].titles)
    app.text_input(key="search_title").set_value("Dick Johnson Is Dead").run()
    check(app)
    assert not app.multiselect(key="flt_country").value
    assert not app.multiselect(key="flt_genre").value
    assert not app.text_input(key="search_actor").value
    assert app.dataframe[0].value.Title.tolist()==["Dick Johnson Is Dead"]
    app.button(key="reset").click().run()
    app.multiselect(key="flt_type").select("Movie").run()
    app.multiselect(key="flt_genre").select("TV Dramas").run()
    check(app)
    assert app.session_state["_selection"].titles.empty and app.info
    app.button(key="reset").click().run()
    check(app)


def test_single_format_and_unknowns(app):
    app.switch_page("views/profile.py").run()
    app.multiselect(key="flt_type").select("TV Show").run()
    check(app)
    app.button(key="reset").click().run()
    app.multiselect(key="flt_country").select("Unknown").run()
    for page in ("global_content","strategy","genres","talent","trends","overview"):
        app.switch_page(f"views/{page}.py").run()
        check(app)
    app.button(key="reset").click().run()
    check(app)


def test_all_sidebar_controls_and_director(app):
    app.switch_page("views/overview.py").run()
    app.button(key="reset").click().run()
    full=app.session_state["_full"]
    assert full.source==os.getenv("DASHBOARD_TEST_SOURCE","csv")
    df=full.titles
    wanted=df.type.eq("Movie")
    for key,values in [("type",["Movie"]),("country",["Canada","India"]),
                       ("genre",["Dramas","Comedies"]),("rating",["TV-14","TV-MA"]),
                       ("group",["Teen"])]:
        app.multiselect(key="flt_"+key).set_value(values)
    app.slider(key="flt_release").set_value((1990,2019))
    app.slider(key="flt_added").set_value((2016,2020)).run()
    check(app)
    wanted &= df.release_year.between(1990,2019) & df.year_added.between(2016,2020)
    wanted &= df.rating.isin(["TV-14","TV-MA"]) & df.maturity_group.eq("Teen")
    wanted &= df.show_id.isin(full.countries.query("country in ['Canada','India']").show_id)
    wanted &= df.show_id.isin(full.genres.query("genre in ['Dramas','Comedies']").show_id)
    ids=set(df.loc[wanted,"show_id"])
    assert ids and set(app.session_state["_selection"].titles.show_id)==ids
    mix=json.loads(app.get("plotly_chart")[1].proto.spec)
    assert f"<b>{len(ids):,}</b>" in mix["layout"]["annotations"][0]["text"]
    app.button(key="reset").click().run()
    check(app)
    assert len(app.session_state["_selection"].titles)==len(df)
    app.switch_page("views/explorer.py").run()
    app.text_input(key="search_director").set_value("kirsten johnson").run()
    check(app)
    rows=app.dataframe[0].value
    assert "Dick Johnson Is Dead" in rows.Title.tolist()
    assert rows.Director.str.contains("Kirsten Johnson",case=False).all()
    app.button(key="reset").click().run()
    app.switch_page("views/overview.py").run()
    check(app)
