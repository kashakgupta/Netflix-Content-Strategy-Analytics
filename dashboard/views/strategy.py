import streamlit as st
from src import analytics as bi
from dashboard.ui import selection, finding, matrix, chart, cards, fmt, RED, TEAL, COLORS
from src import visualizations as viz

data=selection()
df=data.titles
genre=bi.label_ranking(data,"genre")
country=bi.label_ranking(data,"country")
annual=bi.annual_additions(df)
full=annual[annual.months==12]
cards([("Genre concentration",fmt(bi.concentration(genre.titles)["top5_pct"],1,"%"),"Top five · genre credits","genre",RED),
       ("Country concentration",fmt(bi.concentration(country.titles)["top5_pct"],1,"%"),"Top five · country credits","world",TEAL),
       ("Co-productions",f"{df.country_count.gt(1).sum():,}","Multiple known countries","total",COLORS[4])])
st.caption("Each percentage divides the five largest label counts by all label assignments in the selected titles.")
if len(full)>=2:
    first,last=full.iloc[0],full.iloc[-1]
    finding(f"Among years with all months represented, the series share moved from {first.series_pct:.1f}% in {full.index[0]} to {last.series_pct:.1f}% in {full.index[-1]}. Review acquisition and expiry records before attributing the change to strategy.")
    chart(viz.trend(full,"",["movie_pct","series_pct"]),"mix_history","Format share of additions","Percent of additions in each year with twelve observed months",310,True)
else:
    st.caption("Too few years with all twelve months to compare historical mix.")
matrix(data)
st.subheader("Research priorities")
for insight in bi.strategic_insights(data):
    finding(f"{insight['label']} appears on {insight['titles']:,} of {len(df):,} selected titles ({insight['share_pct']:.1f}%). {insight['question']}")
for values,label,advice in [(genre,"genre","Review label coverage and search activity before interpreting low counts."),
                           (country,"country","Verify missing credits, language needs and local licensing options.")]:
    if len(values)>1:
        limited=values[values.titles.eq(values.titles.min())]
        st.write(f"The smallest {label} count is {int(limited.titles.iloc[0]):,} titles across {len(limited)} label(s), including {limited[label].iloc[0]}. {advice}")
st.caption("Filtering changes these rankings. Shared credits overlap. The snapshot lacks removals, engagement, cost and revenue data. These comparisons cannot predict demand or profitability.")
