import streamlit as st
import plotly.express as px
from src import analytics as bi, visualizations as viz
from dashboard.ui import selection, rank, chart, bars, pivot, matrix, finding, years_note

data=selection()
top=bi.label_ranking(data,"genre")
if top.empty:
    st.info("No genre credits for these titles.")
    st.stop()
share=bi.concentration(top.titles)
finding(f"{top.genre.iloc[0]} leads with {top.titles.iloc[0]:,} titles. The top {min(5,len(top))} labels account for {share['top5_pct']:.1f}% of {share['assignments']:,} genre assignments.")
a,b=st.columns(2)
with a:
    rank(top,"genre","genres","Most represented genres")
with b:
    tree=px.treemap(top,path=["genre"],values="titles",color="titles",color_continuous_scale=["#344057","#18656B","#9E172B"])
    tree.update_layout(coloraxis_showscale=False,uniformtext=dict(minsize=11,mode="hide"))
    chart(viz.style(tree,""),"tree","Genre treemap","Area represents title–genre pairs",330)
chart(bars(pivot(data,"genre","type"),horizontal=True),"format","Genre by format","Top ten labels",390,True)
history=bi.label_ranking(data,"genre","year_added")
history=history[history.genre.isin(top.genre.head(5))].pivot(index="year_added",columns="genre",values="titles").fillna(0)
chart(viz.trend(history,"",history.columns),"history","Genre additions over time","Five leading labels · distinct titles per year",385,True)
years_note(data.titles)
for by,name in [("country","production country"),("rating","maturity rating")]:
    chart(viz.heatmap(pivot(data,"genre",by),""),by,"Genre by "+name,"Top labels by representation · hover for counts",465)
matrix(data)
