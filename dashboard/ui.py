"""Shared formatting and chart components for the nine catalogue views."""
from base64 import b64encode
from html import escape
from contextlib import contextmanager
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from src import analytics as bi, visualizations as viz

RED, TEAL = "#FF3946", "#52CEC2"
COLORS=[RED,TEAL,"#FFB967","#B39BFF","#7FB5FF","#FD91C9"]
ICONS={
 "calendar":"M4 5h16v16H4z M8 3v4m8-4v4M4 10h16",
 "total":"M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
 "film":"M3 4h18v16H3z M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4M7 12h10",
 "tv":"M2 5h20v13H2z M8 21h8",
 "world":"M12 2a10 10 0 1 0 .01 0 M2 12h20 M12 2q-9 10 0 20q9-10 0-20",
 "genre":"M3 4h10l8 8-9 9-9-9z M8 8h.1",
 "time":"M12 2a10 10 0 1 0 .01 0 M12 6v6l4 2",
}

def icon(name):
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="{ICONS[name]}"/></svg>'
    mask=b64encode(svg.encode()).decode()
    return f'<i class="glyph" aria-hidden="true" style="mask-image:url(data:image/svg+xml;base64,{mask})"></i>'


def selection():
    return st.session_state["_selection"]


def fmt(value, precision=1, unit=""):
    return "—" if pd.isna(value) else f"{value:,.{precision}f}{unit}"


def cards(items):
    markup=[]
    for label,value,hint,symbol,color in items:
        markup.append(f"""<div class="stat" style="--accent:{color}">
        <div class="key">{icon(symbol)}{escape(label)}</div><div class="num">{escape(str(value))}</div>
        <div class="hint">{escape(hint)}</div></div>""")
    st.html(f'<div class="cards" style="--cols:{len(items)}">{"".join(markup)}</div>')


def finding(text):
    st.html(f'<div class="summary-note">{escape(text)}</div>')


@contextmanager
def panel(key,title,subtitle=""):
    with st.container(key="panel_"+key,gap="small"):
        st.html(f'<div class="chart-title">{escape(title)}</div><div class="chart-note">{escape(subtitle)}</div>')
        yield


def plot(fig,key,height=305,legend=False):
    fig.update_layout(title=None,height=height,margin=dict(l=4,t=12,r=10,b=5),
                      font_size=12,showlegend=legend,
                      legend=dict(orientation="h",x=0,y=-.19,font_color="#ddd"),
                      hoverlabel=dict(bgcolor="#272727",font_color="white"))
    st.plotly_chart(fig,theme=None,width="stretch",key="plot_"+key,
                    config={"displayModeBar":False,"responsive":True,"scrollZoom":False})


def chart(fig,key,title,caption="",height=305,legend=False):
    with panel(key,title,caption):
        plot(fig,key,height,legend)


def rank(frame,label,key,title,caption="Distinct titles",color=RED,limit=10):
    fig=viz.ranking(frame,label,"",limit=limit)
    if fig.data:
        fig.update_traces(marker_color=color,width=.58,textfont_color="#eee")
        fig.update_xaxes(title=None,visible=False)
        fig.update_yaxes(tickfont_color="#e6e6e6",tickfont_size=12)
    chart(fig,key,title,caption,height=330)


def bars(values,title="",horizontal=False):
    if values.empty:
        return viz.empty_chart(title)
    fig=go.Figure()
    for i,col in enumerate(values):
        labels=values.index.astype(str)
        nums=values[col]
        fig.add_bar(x=nums if horizontal else labels,y=labels if horizontal else nums,name=str(col),
                    marker_color=COLORS[i%len(COLORS)],orientation="h" if horizontal else "v",
                    hovertemplate=("%{y} · %{x:,}" if horizontal else "%{x} · %{y:,}")+"<extra>%{fullData.name}</extra>")
    if horizontal:
        fig.update_yaxes(autorange="reversed",type="category")
    fig.update_layout(barmode="stack",bargap=.32)
    return viz.style(fig,title)


def matrix(data):
    annual=bi.annual_additions(data.titles)
    available=set(annual.index[annual.months.eq(12)])
    ends=[y for y in available if set(range(y-3,y+1))<=available]
    if not ends or data.genres.empty:
        st.info("The opportunity matrix requires four consecutive years with additions in every month. Broaden the selection.")
        return
    end=max(ends)
    result=bi.opportunity_matrix(data.titles,data.genres,end)
    valid=result[result.exclusion.eq("")]
    if valid.empty:
        st.info("No genre has at least 20 additions across the two baseline years and a presence in both.")
        return
    first=valid.iloc[0]
    chart(viz.opportunity_chart(result),"matrix","Content opportunity matrix",
          f"{end-3}–{end-2} vs {end-1}–{end} · median {first.size_cutoff:,.0f} titles · growth benchmark {first.benchmark_pct:+.1f}%",490,True)
    st.caption("A genre gains share when it grows faster than all additions in this selection. A minimum of 20 baseline titles and activity in both earlier years are required. Size uses the eligible median. This describes supply only.")
    with st.expander("Inspect genre counts and exclusions"):
        st.dataframe(result[["snapshot_titles","baseline","recent","growth_pct","share_change_pp","segment","exclusion"]].round(2))


def pivot(data,field,by,n=10,m=8):
    raw=bi.label_ranking(data,field,by)
    if raw.empty:
        return pd.DataFrame()
    result=raw.pivot(index=field,columns=by,values="titles").fillna(0)
    order=bi.label_ranking(data,field)[field].head(n)
    cols=result.sum().nlargest(m).index
    return result.reindex(index=order,columns=cols,fill_value=0)


def years_note(df):
    annual=bi.annual_additions(df)
    sparse=", ".join(map(str,annual.index[annual.months.lt(12)]))
    if sparse:
        st.caption(f"Fewer than 12 months represented in {sparse}. The snapshot ends in September 2021. Avoid full-year comparisons for these periods.")
    if df.date_added.isna().any():
        st.caption(f"{df.date_added.isna().sum():,} undated titles are excluded from addition trends.")
