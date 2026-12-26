import streamlit as st
import plotly.graph_objects as go
from src import analytics as bi, visualizations as viz
from dashboard.ui import selection, cards, fmt, panel, plot, rank, chart, bars, finding, RED, TEAL, COLORS

data=selection()
df=data.titles
annual=bi.annual_additions(df)
k=bi.kpis(df,data.genres,data.countries,annual.index.max() if len(annual) else 0)
cards([
 ("Total titles",f"{len(df):,}","All formats","total",RED),
 ("Movies",f"{k['movies']:,}",fmt(k['movie_share_pct'],1,"% of titles"),"film",RED),
 ("TV shows",f"{k['tv_shows']:,}",fmt(k['tv_share_pct'],1,"% of titles"),"tv",TEAL),
 ("Countries",f"{k['countries']:,}","Production origins","world",COLORS[4]),
 ("Genres",f"{k['genres']:,}","Distinct labels","genre",COLORS[3]),
 ("Avg. runtime",fmt(k['avg_movie_minutes'],1," min"),"Movies only","time",COLORS[2])])

left,right=st.columns([1.65,1],gap="small")
with left, panel("annual","Content additions","Titles added by year · 2021 is partial"):
    fig=viz.trend(annual,"")
    for i,trace in enumerate(fig.data):
        trace.update(name=["Movies","TV shows"][i],line=dict(color=[RED,TEAL][i],width=3),
                     marker=dict(size=6),fill="tozeroy",fillcolor=["rgba(255,57,70,.12)","rgba(82,206,194,.09)"][i])
    fig.update_xaxes(dtick=2 if len(annual)>9 else 1,showgrid=False,ticklabelstandoff=7)
    fig.update_yaxes(tickformat=",d",nticks=6)
    plot(fig,"annual",238)
    st.html(f'<div class="legend"><span><i style="background:{RED}"></i>Movies</span><span><i style="background:{TEAL}"></i>TV shows</span></div>')
with right, panel("mix","Content mix","Share of selected titles"):
    mix=df.type.value_counts().reindex(["Movie","TV Show"],fill_value=0)
    fig=viz.donut(mix,"")
    fig.update_traces(marker_colors=[RED,TEAL],hole=.74)
    fig.layout.annotations[0].update(text=f"<b>{len(df):,}</b><br><span style='font-size:12px;color:#b3b3b3'>Titles</span>",font_size=24)
    plot(fig,"mix",238)
    st.html('<div class="legend">'+''.join(f'<span><i style="background:{color}"></i>{name}<strong>{v/len(df):.1%}</strong></span>'
            for color,name,v in zip([RED,TEAL],["Movies","TV shows"],mix))+'</div>')
genres=bi.label_ranking(data,"genre")
countries=bi.label_ranking(data,"country")
left,right=st.columns(2)
with left:
    rank(genres,"genre","genres","Top 10 genres","Titles per genre · overlapping labels")
with right:
    rank(countries,"country","countries","Top 10 production countries","Titles per country · shared credits",TEAL)
chart(bars(bi.distribution(df,"rating")[["titles"]]),"rating","Maturity ratings","Number of titles per rating code",250)
st.subheader("Key findings")
for item in bi.strategic_insights(data):
    finding(f"{item['label']} leads by {item['dimension']} with {item['titles']:,} titles ({item['share_pct']:.1f}% of this selection).")
st.caption(f"Release years {df.release_year.min()}–{df.release_year.max()} · {df.date_added.isna().sum():,} undated titles excluded from additions. Counts describe supply, not popularity.")
