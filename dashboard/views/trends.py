import calendar
import streamlit as st
from src import analytics as bi, visualizations as viz
from dashboard.ui import selection, chart, bars, years_note, fmt, finding

df=selection().titles
annual=bi.annual_additions(df)
years_note(df)
if not annual.empty:
    chart(viz.trend(annual,"",("titles",)),"annual","Annual additions","Observed catalogue titles by year added")
    a,b=st.columns(2)
    with a:
        chart(viz.trend(annual,"",stacked=True),"formats","Format mix over time","Stacked annual additions",300,True)
    with b:
        growth=annual.yoy_pct.dropna()
        fig=bars(growth.rename("Growth").to_frame())
        if fig.data:
            fig.update_yaxes(ticksuffix="%")
            fig.update_traces(hovertemplate="%{x} · %{y:+.2f}%<extra></extra>")
        chart(fig,"growth","Year-over-year growth","Requires all months in adjacent years")
    dated=df[df.date_added.notna()].copy()
    labels=["All observed dates","Years with all months"]
    scope=st.radio("Calendar comparison",labels,index=int(annual.months.eq(12).any()),horizontal=True)
    if scope==labels[1]:
        dated=dated[dated.year_added.isin(annual.index[annual.months.eq(12)])]
    a,b=st.columns(2)
    for col,field,title in [(a,"month_number","Month"),(b,"quarter_added","Quarter")]:
        with col:
            frame=dated.groupby([field,"type"]).show_id.nunique().unstack(fill_value=0)
            frame.index=[calendar.month_abbr[x] if field=="month_number" else f"Q{x}" for x in frame.index]
            chart(bars(frame),field,f"{title} of addition",f"{len(dated):,} dated titles",300,True)
    with st.expander("Annual figures and month coverage"):
        st.dataframe(annual.round(2))
else:
    st.info("No addition dates available for this selection.")
a,b=st.columns(2)
with a:
    chart(bars(df.groupby("release_year").size().to_frame("Titles")),"released","Original release year","Counts by first release year")
with b:
    frame=df.groupby(["release_decade","type"]).show_id.nunique().unstack(fill_value=0)
    frame.index=[f"{y}s" for y in frame.index]
    chart(bars(frame),"decade","Release decade","Original release, grouped by format",300,True)
stats=bi.numeric_profile(selection(),"delay")
finding(f"Median release-to-addition delay · {fmt(stats['median'],1,' years')} across {df.content_age_at_addition.count():,} valid observations.")
delay=viz.histogram(df.content_age_at_addition,"","Approximate years",1)
# Center the first bin on zero for titles added in their release year.
delay.update_traces(xbins_start=-0.5,selector=dict(type="histogram"))
chart(delay,"delay","Release-to-addition delay",
      "Addition year minus release year. Missing and negative gaps are excluded.")
