import json
import pandas as pd
import streamlit as st
from src.database import ROOT
from src import analytics as bi, visualizations as viz
from dashboard.ui import selection, panel, rank, chart, bars, pivot, finding, years_note

data=selection()
df=data.titles
countries=bi.label_ranking(data,"country")
missing=int(df.country_count.eq(0).sum())
known=len(df)-missing
multi=int(df.country_count.gt(1).sum())
if not known:
    st.info("No recorded country for this selection. Try another country or reset filters.")
    st.stop()
finding(f"{multi:,} of {known:,} titles with country credits list multiple production countries ({multi/known:.1%}). Another {missing:,} have no country recorded.")
codes=pd.read_csv(ROOT/"src/country_codes.csv")
mapped=countries.merge(codes,on="country",how="left")
with panel("geo","Production footprint","Unique titles by production country · shared credits count in each country"):
    if mapped.iso3.notna().any():
        # Use only curated local boundaries, verified labels and numeric counts inside the iframe.
        fig=viz.world_map(mapped[mapped.iso3.notna()][["country","iso3","titles"]],"")
        fig.update_layout(margin=dict(t=0,b=0,l=0,r=0),height=390,
                          coloraxis_colorbar=dict(orientation="h",x=.5,xanchor="center",
                                                 y=0,yanchor="bottom",len=.9,thickness=12,
                                                 title=dict(text="Titles",side="top"),nticks=5))
        fig.update_geos(domain_y=[.2,1])
        boundaries=json.dumps(json.loads((ROOT/"results/graphs/world_50m.json").read_text(encoding="utf8"))).replace("</","<\\/")
        html=fig.to_html(full_html=True,include_plotlyjs=True,config={"responsive":True,"displayModeBar":False,"scrollZoom":False})
        html=html.replace("<head>","<head><style>body{margin:0;background:#1c1c1c}</style><script>window.PlotlyGeoAssets={topojson:{world_50m:"+boundaries+"}};</script>",1)
        st.iframe(html,height=395)
    omitted=mapped.loc[mapped.iso3.isna(),"country"]
    st.caption("Historical labels outside the map · "+", ".join(omitted) if len(omitted) else "All selected country labels are mapped.")
a,b=st.columns(2)
with a:
    rank(countries,"country","countries","Leading production countries")
with b:
    chart(bars(pivot(data,"country","type"),horizontal=True),"format","Country by format","Ten largest country groups",330,True)
country=st.selectbox("Explore a production country",countries.country,key="focus_country")
local=bi.apply_filters(data,bi.Filters(countries=(country,)))
rank(bi.label_ranking(local,"genre"),"genre","country_genres",f"Genre profile · {country}",f"{len(local.titles):,} titles · shared genre credits")
years=bi.label_ranking(data,"country","year_added")
breadth=years.groupby("year_added").country.nunique().to_frame("Countries")
chart(viz.trend(breadth,"",["Countries"]),"breadth","Geographical breadth over time","Distinct production countries per addition year")
years_note(df)
st.subheader("All production countries")
st.dataframe(bi.country_profile(df,data.genres,data.countries).round(3))
