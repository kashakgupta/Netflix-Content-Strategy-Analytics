"""Run with python -m streamlit run dashboard/app.py from the project root."""
import sys
from html import escape
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analytics import Filters, apply_filters
from src.dashboard_cache import dashboard_data, refresh_data
from src.data_loader import CatalogueError
from dashboard.ui import icon

st.set_page_config(page_title="Netflix Content Intelligence", page_icon=":material/movie:",
                   layout="wide", initial_sidebar_state="auto")
st.html(ROOT / "dashboard/assets/styles.css")

routes = [
    ("overview","Executive Overview","space_dashboard","Content Strategy & Business Analytics Dashboard"),
    ("trends","Content Trends","trending_up","Compare catalogue additions, release dates and the mix of formats."),
    ("genres","Genre Intelligence","category","Explore how genre labels overlap and change over time."),
    ("global_content","Global Content Analysis","public","Explore production origins, shared credits and country profiles."),
    ("profile","Audience and Content Profile","tune","Explore maturity classifications, movie runtimes and series length."),
    ("talent","Talent Analytics","groups","Find directors and actors by their credited titles."),
    ("explorer","Content Explorer","search","Search the catalogue, inspect records and download your selection."),
    ("strategy","Strategic Insights","lightbulb","Identify shifts in supply and questions for further research."),
    ("about","About the Project","info","Netflix Content Strategy & Business Analytics Dashboard"),
]
pages = [st.Page(f"views/{slug}.py",title=name,icon=f":material/{symbol}:",default=i==0,url_path=slug)
         for i,(slug,name,symbol,_) in enumerate(routes)]
current=st.navigation(pages,position="hidden")
subtitle=next(r[3] for r in routes if r[1]==current.title)

def reset():
    # Send explicit values back to mounted widgets. Deleting a key alone can
    # leave the browser's old selection active on the next interaction.
    titles = st.session_state["_full"].titles
    periods = {"flt_release": titles.release_year, "flt_added": titles.year_added}
    for key in list(st.session_state):
        if key in periods:
            years = periods[key].dropna()
            if not years.empty:
                st.session_state[key] = (int(years.min()), int(years.max()))
        elif key.startswith("flt_"):
            st.session_state[key] = []
        elif key.startswith("search_"):
            st.session_state[key] = ""
        elif key.startswith("focus_"):
            del st.session_state[key]

with st.sidebar:
    st.html('<div class="brand"><b>NETFLIX</b><span>Content<br>Intelligence</span></div>')
    with st.container(key="menu",gap="xxsmall"):
        for i,page in enumerate(pages):
            if i in (0,6):
                section="ANALYSIS" if i==0 else "WORKSPACE"
                st.html(f'<div class="section-label">{section}</div>')
            label="Audience & profile" if i==4 else page.title
            with st.container(key="active_page" if current.title==page.title else "nav_"+str(i)):
                st.page_link(page,label=label,icon=page.icon,width="stretch")
try:
    full=dashboard_data()
except CatalogueError as exc:
    st.error(str(exc))
    st.button("Retry connection",on_click=refresh_data)
    st.stop()

df=full.titles
def choices(label,series,key,unknown=False):
    options=sorted(series.dropna().unique())
    if unknown or series.isna().any():
        options.append("Unknown")
    return tuple(st.multiselect(label,options,key="flt_"+key,placeholder="All"))

def period(label,series,key):
    years=series.dropna()
    if years.nunique()<2:
        return None
    bounds=int(years.min()),int(years.max())
    picked=st.slider(label,*bounds,bounds,key="flt_"+key,format="%d")
    return None if picked==bounds else picked

with st.sidebar:
    with st.expander("Catalogue filters", icon=":material/filter_list:",expanded=True):
        st.button("Reset filters",key="reset",icon=":material/restart_alt:",on_click=reset,width="stretch")
        filters=Filters(types=choices("Content type",df.type,"type"),
            countries=choices("Production country",full.countries.country,"country",df.country_count.eq(0).any()),
            genres=choices("Genre",full.genres.genre,"genre"),
            release_years=period("Release year",df.release_year,"release"),
            addition_years=period("Year added",df.year_added,"added"),
            ratings=choices("Maturity rating",df.rating,"rating"),
            maturity=choices("Classification group",df.maturity_group,"group"))
        st.caption("Match any selection within a filter and all filters together. Narrowing year added excludes undated titles.")
    st.caption("Independent educational portfolio project. No affiliation with Netflix.")

data=apply_filters(full,filters) if filters!=Filters() else full
st.session_state["_selection"]=data
st.session_state["_full"]=full
dates=df.date_added.dropna()
coverage=f"{dates.min():%b %Y} – {dates.max():%b %Y}" if len(dates) else "Dates unavailable"
source="PostgreSQL" if full.source=="postgres" else "Processed CSV"
st.html(f"""<div class="headline"><div><h1>{current.title}</h1><div class="subtle">{subtitle}</div></div>
<div class="context"><span class="pill">{icon('calendar')} {coverage}</span>
<span class="pill"><i class="light"></i>{source}</span></div></div>""")
tags=[]
for field,label in zip(vars(filters),("Type","Country","Genre","Rating","Group","Released","Added")):
    picked=getattr(filters,field)
    if picked:
        sep=" – " if field.endswith("years") else ", "
        tags.append(f"<span>{label} · {escape(sep.join(map(str,picked)))}</span>")
if tags:
    st.html(f'<div class="tags"><b>{len(data.titles):,} of {len(df):,} titles</b>{"".join(tags)}</div>')
if data.titles.empty and current.title!="About the Project":
    st.info("No titles match these filters. Remove a selection or reset the filters.")
    st.button("Show all titles",on_click=reset)
else:
    current.run()
st.caption("Historical catalogue snapshot · Independent educational project by Kashak Gupta · Not affiliated with Netflix.")
