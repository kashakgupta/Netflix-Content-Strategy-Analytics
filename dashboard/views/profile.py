import streamlit as st
from src import analytics as bi, visualizations as viz
from dashboard.ui import selection, chart, bars, pivot, cards, fmt, RED, TEAL, COLORS

data=selection()
df=data.titles
st.caption("Maturity classifications describe the content. They cannot establish viewer demographics.")
minutes=df.movie_duration_minutes.dropna()
seasons=df.tv_show_seasons.dropna()
cards([("Movie runtime",fmt(minutes.mean(),1," min"),"Mean duration","film",RED),
       ("Series length",fmt(seasons.mean(),2),"Mean seasons","tv",TEAL),
       ("Single season",f"{seasons.eq(1).sum():,}","TV shows","total",COLORS[2]),
       ("Multiple seasons",f"{seasons.gt(1).sum():,}","TV shows","total",COLORS[3])])
a,b=st.columns(2)
with a:
    chart(bars(bi.distribution(df,"rating")[["titles"]]),"codes","Rating distribution","Titles per code")
    chart(viz.histogram(minutes,"","Minutes"),"minutes","Movie runtimes","Ten-minute intervals")
with b:
    chart(viz.donut(bi.distribution(df,"maturity_group").titles,""),"groups","Classification groups","Broad maturity categories",305,True)
    chart(viz.histogram(seasons,"","Seasons",1),"seasons","Season distribution","TV shows only")
med=bi.numeric_profile(data,"minutes","genre").head(10)
chart(bars(med[["median"]],horizontal=True),"runtime","Movie duration by genre","Median minutes for the ten most represented movie genres",360)
chart(viz.heatmap(pivot(data,"country","rating"),""),"country_rating","Rating by country","Distinct titles · leading country and rating labels",430)
