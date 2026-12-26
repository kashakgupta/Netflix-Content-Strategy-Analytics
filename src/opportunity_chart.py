"""Interactive and print versions of the Phase 5 comparison."""
import html
import json

import numpy as np
import plotly.graph_objects as go

PALETTE = {"Large / gaining share": "#087A71", "Small / gaining share": "#335EC0",
           "Large / flat or losing share": "#C32949", "Small / flat or losing share": "#945622"}


def matrix_figure(matrix):
    rows = matrix[matrix.exclusion.eq("")]
    if rows.empty:
        raise ValueError("No genres meet the baseline requirement")
    cutoff, benchmark = rows.iloc[0][["size_cutoff","benchmark_pct"]]
    fig = go.Figure()
    for label, color in PALETTE.items():
        subset = rows[rows.segment.eq(label)]
        fig.add_scatter(x=subset.snapshot_titles, y=subset.growth_pct, name=label,
            text=subset.index, mode="markers", marker=dict(size=14,color=color,line=dict(color="white",width=1.3)),
            customdata=subset[["baseline","recent","share_change_pp","snapshot_pct"]].values,
            hovertemplate=("<b>%{text}</b><br>%{x:,} titles · %{customdata[3]:.2f}% of catalogue"
                           "<br>Additions: %{customdata[0]:,.0f} → %{customdata[1]:,.0f}"
                           "<br>Growth: %{y:+.2f}%<br>Share change: %{customdata[2]:+.2f} pp<extra></extra>"))
    fig.add_vline(x=cutoff,line_dash="dash",line_color="#64748B",line_width=1.3,layer="below")
    fig.add_hline(y=benchmark,line_dash="dash",line_color="#64748B",line_width=1.3,layer="below")
    fig.update_xaxes(type="log",title="Titles in snapshot · log scale",gridcolor="#E3E9F1",
                     tickvals=[50,100,200,400,800,1600,3200],range=[np.log10(rows.snapshot_titles.min()/1.25),
                                                                np.log10(rows.snapshot_titles.max()*1.25)])
    fig.update_yaxes(title="Change in additions",ticksuffix="%",gridcolor="#E3E9F1",zerolinecolor="#94A3B8")
    fig.update_layout(template="plotly_white",height=485,margin=dict(l=78,r=22,t=14,b=62),
                      hovermode="closest", showlegend=False, font=dict(family="Arial",color="#172942",size=13))
    return fig


def write_interactive(matrix, years, path):
    eligible = matrix[matrix.exclusion.eq("")].sort_index()
    fig = matrix_figure(matrix)
    plot = fig.to_html(full_html=False,include_plotlyjs=True,div_id="matrix",
                       config={"responsive":True,"displaylogo":False,"scrollZoom":False})
    options = "".join(f'<option>{html.escape(name)}</option>' for name in eligible.index)
    legend = "".join(f'<span style="color:{color}">● {label}</span>' for label,color in PALETTE.items())
    data = eligible.to_json(orient="index").replace("</","<\\/")
    page = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Netflix Content Intelligence | Genre matrix</title>
<style>
*{box-sizing:border-box}body{background:#eff3f7;color:#14263d;margin:0;font:15px/1.5 Arial,sans-serif}
main{max-width:1160px;margin:22px auto;padding:24px 32px;background:white;border-radius:16px}
header{color:#b71f41;font-size:12px;letter-spacing:1.6px;font-weight:bold}h1{font-size:clamp(24px,4vw,34px);margin:7px 0}
p{margin:5px 0 14px;color:#415672}.legend,section{display:flex;gap:12px 24px;flex-wrap:wrap;align-items:center}
.legend{font-size:13px;font-weight:bold}section{padding:14px;background:#f2f6fa;border-radius:10px}
select{padding:8px;max-width:100%;font:inherit;color:inherit;border:1px solid #a7b5c8;border-radius:6px}
small{display:block;color:#43566f;margin-top:12px}#stats{font-size:15px} @media(max-width:700px){main{padding:14px;margin:0}}
</style><main><header>NETFLIX CONTENT INTELLIGENCE &nbsp; / &nbsp; PORTFOLIO RESEARCH</header>
<h1>Which genres gained share of additions?</h1>"""
    first = eligible.iloc[0]
    page += f"""<p>{years[0]}–{years[1]} compared with {years[2]}–{years[3]}. Dashed lines mark the median size
({first.size_cutoff:,.0f} titles) and overall growth ({first.benchmark_pct:+.2f}%). Above that line, a genre gained share.</p>
<div class="legend">{legend}</div>{plot}
<section><label for="pick">Inspect a genre</label><select id="pick">{options}</select>
<output aria-live="polite" id="stats"></output></section>
<small>Click a dot or select a label. {len(eligible)} of {len(matrix)} labels qualify. Each title can carry several labels.
Growth compares title counts. Share change uses all additions in each window. The chart measures historical supply only.</small>
</main><script>const rows={data};"""
    page += """
const graph=document.getElementById('matrix'), menu=document.getElementById('pick');
function show(name){
 const row=rows[name];menu.value=name;
 document.getElementById('stats').textContent= row.snapshot_titles.toLocaleString('en-US')+' titles • '+
 row.baseline+' → '+row.recent+' additions • '+row.growth_pct.toFixed(2)+'% growth • '+
 row.share_change_pp.toFixed(2)+' pp share change';
 Plotly.restyle(graph,{'marker.line.width':graph.data.map(t=>t.text.map(x=>x===name?3:1.3)),
 'marker.line.color':graph.data.map(t=>t.text.map(x=>x===name?'#14263d':'white'))});
}
menu.onchange=()=>show(menu.value); graph.on('plotly_click',e=>show(e.points[0].text)); show(menu.value);
</script></html>"""
    path.write_text(page,encoding="utf8")
