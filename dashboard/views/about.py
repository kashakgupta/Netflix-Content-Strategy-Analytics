import streamlit as st
from dashboard.ui import panel
from src.database import ROOT
import csv

full=st.session_state["_full"]
df=full.titles
with panel("about","Netflix Content Intelligence","An independent portfolio project by Kashak Gupta"):
    st.write("This project examines how the historical catalogue changed across formats, countries and genres. It identifies questions for licensing and audience research.")
    st.markdown("[Netflix Movies and TV Shows · Shivam Bansal, Kaggle](https://www.kaggle.com/datasets/shivamb/netflix-shows)")
    path=ROOT/"data/raw/netflix_titles.csv"
    if path.exists():
        with path.open(encoding="utf-8-sig",newline="") as f:
            fields=len(next(csv.reader(f)))
        st.write(f"The original file contains {len(df):,} verified records and {fields} fields. Cleaning produced {len(df.columns)} fields and four relationship tables.")
    else:
        st.write(f"The processed catalogue contains {len(df):,} records and {len(df.columns)} fields.")
    st.write(f"Release years range from {df.release_year.min()} to {df.release_year.max()}. Recorded additions span {df.date_added.min():%d %B %Y} to {df.date_added.max():%d %B %Y}. This page describes the full dataset regardless of filters.")
st.subheader("From CSV to dashboard")
st.code("CSV → PostgreSQL → SQL validation\nPython & Jupyter → Cleaned tables\nPortfolio analysis → Streamlit",
        language=None,wrap_lines=True)
st.markdown("""
**Database.** PostgreSQL stores the original import. SQL views restore lost quotation marks and calculate source summaries. SQLAlchemy and psycopg2 read a consistent snapshot. Composite keys prevent duplicate title credits.

**Preparation.** Pandas and NumPy normalize text and dates, recover explicit movie runtimes and separate minutes from seasons. Missing countries and people remain unknown. Negative year gaps are flagged and excluded from delay statistics.

**Analysis.** Matplotlib and Seaborn support exploratory work. Plotly powers the interactive charts. Counts use unique catalogue IDs. Multi-country and multi-genre entries count once per applicable label. Phase 5 compares adjacent two-year windows with all months observed.

**Scope.** This is a historical catalogue. Production origin does not measure regional availability. Maturity codes cannot identify actual viewers. Missing titles, expiry history, costs, revenue and viewing behaviour limit commercial conclusions.
""")
