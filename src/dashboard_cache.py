"""Cache only validated data. Filter changes never become cache keys."""
import streamlit as st

from src.data_loader import DATA, FILES, source_mode, load_catalogue


@st.cache_data(ttl=900, max_entries=2, show_spinner=False)
def _cached(mode, revision):
    return load_catalogue(mode)


def dashboard_data(source=None):
    mode = source_mode(source)
    revision = ()
    if mode == "csv":
        try:
            revision = tuple((DATA / name).stat().st_mtime_ns for name in FILES.values())
        except OSError:
            from src.data_loader import CatalogueError
            raise CatalogueError("Check that all five processed CSV files are available.") from None
    return _cached(mode, revision)


def refresh_data():
    _cached.clear()
