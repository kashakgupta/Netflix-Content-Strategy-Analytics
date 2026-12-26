import pandas as pd
import pytest
from src.preprocessing import clean_titles


def example(**changes):
    return dict(dict(show_id="one", title="Café", type="Movie", director=None,
                     cast="A, A, B", country="India, , India, Canada", date_added=" March 3, 2020 ",
                     release_year=2019, rating="88 min", duration=None,
                     listed_in="Drama, Drama", description="Example"), **changes)


def test_cleanup_and_relationships():
    raw = pd.DataFrame([example(), example()])
    data, links = clean_titles(raw)
    row = data.iloc[0]
    assert len(data) == 1 and raw.duration.isna().all()
    assert row.title == "Café" and row.day_added == 3 and row.month_number == 3
    assert row.content_age_at_addition == 1 and row.quarter_added == 1
    assert row.movie_duration_minutes == 88 and pd.isna(row.tv_show_seasons)
    assert row.runtime_recovered and pd.isna(row.rating)
    assert row.country_count == 2 and row.international_coproduction
    assert links["cast"].actor.tolist() == ["A", "B"]
    assert links["directors"].empty and links["genres"].genre.tolist() == ["Drama"]


def test_series_and_bad_units():
    data, _ = clean_titles(pd.DataFrame([
        example(type="TV Show", duration="2 Seasons", rating="TV-14", release_year=2021),
        example(show_id="two", duration="2 Seasons", rating="PG", country=None, date_added="bad date"),
        example(show_id="three", type="TV Show", duration="95 min", rating=None, date_added=None)
    ]))
    assert data.tv_show_seasons.iloc[0] == 2 and data.movie_duration_minutes.isna().all()
    assert data.invalid_duration.tolist() == [False, True, True]
    assert data.invalid_date.tolist() == [False, True, False]
    assert data.negative_delay.iloc[0] and data.content_age_at_addition.isna().all()
    assert pd.isna(data.international_coproduction.iloc[1])
    assert data.maturity_group.tolist() == ["Teen", "Family", "Unclassified"]


def test_conflicts_and_repeated_names():
    with pytest.raises(ValueError, match="conflicting"):
        clean_titles(pd.DataFrame([example(), example(title="Other")]))
    data, _ = clean_titles(pd.DataFrame([example(), example(show_id="two", title="Café ")]))
    assert len(data) == 2 and data.possible_duplicate.all()
