"""Responsive Plotly builders. Pass filtered DataFrames, never a connection."""
import plotly.graph_objects as go
import plotly.express as px
from src.opportunity_chart import matrix_figure

RED = "#E50914"
COLORS = [RED,"#59C8BD","#FCB562","#A7A2FF","#80B8FF","#ED86B2"]
TEXT = "#FFFFFF"
MUTED = "#B3B3B3"
GRID = "#333333"


def style(fig, title, height=360):
    fig.update_layout(template="plotly_dark", autosize=True, height=height,
        paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
        colorway=COLORS,font=dict(family="Arial, sans-serif",size=13,color=TEXT),
        title=dict(text=title,x=0,xanchor="left",font=dict(size=17)),
        margin=dict(l=15,r=22,b=25,t=60),hoverlabel=dict(bgcolor="#222222",font_color=TEXT),
        legend=dict(orientation="h",y=-.2,x=0,title_text="",font=dict(size=12)),
        separators=".,")
    for update in (fig.update_xaxes,fig.update_yaxes):
        update(automargin=True,gridcolor=GRID,zerolinecolor=GRID,tickfont_color=MUTED)
    return fig


def empty_chart(title):
    fig = style(go.Figure(),title,250)
    fig.add_annotation(x=.5,y=.5,xref="paper",yref="paper",text="No matching data. Adjust filters.",
                       showarrow=False,font_color=MUTED)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


def ranking(frame, label, title, value="titles", limit=10):
    if frame.empty:
        return empty_chart(title)
    rows = frame.nlargest(limit,value).iloc[::-1]
    fig = go.Figure(go.Bar(y=rows[label],x=rows[value],orientation="h",
        marker_color=[COLORS[1]]*(len(rows)-1)+[RED],texttemplate="%{x:,}",textposition="outside",
        cliponaxis=False,hovertemplate="%{y}<br>%{x:,} "+value+"<extra></extra>"))
    fig.update_xaxes(range=[0,max(1,rows[value].max()*1.22)],title=value.replace("_"," ").title())
    fig.update_yaxes(showgrid=False,type="category")
    return style(fig,title,max(280,33*len(rows)+85))


def donut(counts,title):
    if counts.empty or counts.sum()<=0:
        return empty_chart(title)
    fig = go.Figure(go.Pie(labels=counts.index,values=counts.values,hole=.68,sort=False,
        marker=dict(colors=COLORS,line=dict(width=2,color="#222222")),textinfo="none",
        hovertemplate="%{label}<br>%{value:,} · %{percent:.1%}<extra></extra>"))
    fig.add_annotation(text=f"<b>{counts.sum():,}</b>",x=.5,y=.5,showarrow=False,font_size=22)
    return style(fig,title)


def trend(frame, title, fields=("movies","series"), stacked=False):
    if frame.empty:
        return empty_chart(title)
    fig = go.Figure()
    for field in fields:
        fig.add_scatter(x=frame.index,y=frame[field],mode="lines+markers",
                        stackgroup="format" if stacked else None,name=field.replace("_"," ").title(),
                        hovertemplate="%{x} · %{y:,}<extra>%{fullData.name}</extra>")
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(tickformat="d")
    fig.update_yaxes(rangemode="tozero")
    return style(fig,title)


def histogram(values, title, unit, step=10):
    valid = values.dropna()
    if valid.empty:
        return empty_chart(title)
    fig = go.Figure(go.Histogram(x=valid,xbins=dict(start=0 if step!=1 else .5,size=step),
                                  marker_color=COLORS[1],hovertemplate="%{x}<br>%{y:,} titles<extra></extra>"))
    fig.update_layout(bargap=.06,xaxis_title=unit,yaxis_title="Titles")
    return style(fig,title)


def heatmap(matrix,title):
    if matrix.empty:
        return empty_chart(title)
    fig = go.Figure(go.Heatmap(z=matrix.values,x=matrix.columns,y=matrix.index,
        colorscale=["#252528","#832236",RED],xgap=2,ygap=2,
        hovertemplate="%{y} · %{x}<br>%{z:,}<extra></extra>"))
    return style(fig,title,max(340,len(matrix)*30+110))


def world_map(mapped,title="Production countries"):
    rows = mapped.dropna(subset=["iso3"])
    if rows.empty:
        return empty_chart(title)
    fig = px.choropleth(rows,locations="iso3",locationmode="ISO-3",color="titles",
                         hover_name="country",color_continuous_scale=["#F7B1B1","#E50914","#8C0015"])
    fig.update_geos(resolution=50,projection_type="natural earth",projection_rotation_lon=0,
                    showframe=False,showcoastlines=False,showland=True,landcolor=GRID,bgcolor="rgba(0,0,0,0)")
    return style(fig,title,460)


def opportunity_chart(matrix,title="Catalogue size and growth"):
    if matrix.empty or not matrix.exclusion.eq("").any():
        return empty_chart(title)
    fig = matrix_figure(matrix)
    fig.update_layout(showlegend=True)
    for trace,color in zip(fig.data,COLORS):
        trace.marker.color=color
    return style(fig,title,510)
