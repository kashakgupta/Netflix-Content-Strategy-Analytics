"""Chart styling and offline exports for the descriptive analysis notebook."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, StrMethodFormatter
import numpy as np
import seaborn as sns

GRAPHS = Path(__file__).resolve().parents[1] / "results/graphs"
GRAPHS.mkdir(parents=True, exist_ok=True)
INK, RED, BLUE, GOLD, GREY = "#14263D", "#C52645", "#147C83", "#EDAD46", "#51647B"
COLORS = [RED, BLUE, GOLD, "#585C9E", "#8397A8", "#BE6751"]
sns.set_theme(style="white", rc={"font.family":"DejaVu Sans", "text.color":INK,
    "axes.labelcolor":GREY, "xtick.color":GREY, "ytick.color":GREY,
    "axes.spines.top":False, "axes.spines.right":False,"axes.spines.left":False,
    "axes.edgecolor":"#CFD9DF", "axes.titleweight":"bold","font.size":11})
plt.rcParams["axes.prop_cycle"] = plt.cycler(color=COLORS)


def panel(title, note, n=1, height=5.6, widths=None):
    fig, axes = plt.subplots(1,n,figsize=(13,height),squeeze=False,
                             gridspec_kw={"width_ratios": widths or [1]*n})
    fig.text(.035,1-.32/height,"NETFLIX   /   CATALOGUE RESEARCH     •     HISTORICAL SNAPSHOT",color=RED,
             weight="bold",size=9)
    fig.text(.035,1-.72/height,title,size=19,weight="bold")
    fig.text(.035,.18/height,note,size=9,color=GREY)
    return axes[0] if n>1 else axes[0,0]


def save(name):
    fig=plt.gcf()
    fig.tight_layout(rect=(.023,.43/fig.get_figheight(),.98,1-.85/fig.get_figheight()),w_pad=2.4)
    fig.savefig(GRAPHS / (name+".png"),dpi=165,facecolor="white")
    plt.show()
    plt.close(fig)


def grid(ax, label="Titles", integer=True):
    ax.set_axisbelow(True)
    ax.grid(axis="y",color="#E6EBF1")
    ax.set_ylabel(label)
    ax.set_xlabel("")
    if integer:
        ax.yaxis.set_major_locator(MaxNLocator(integer=True,nbins=6))
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))


def ranks(data, title, name, note, label="Titles", color=BLUE):
    ax=panel(title,note,height=6)
    data=data.iloc[::-1]
    bars=ax.barh(data.index,data.values,color=color,height=.64)
    bars[-1].set_color(RED)
    ax.bar_label(bars,labels=[f"{v:,.1f}".removesuffix(".0") for v in data],padding=5,size=10)
    ax.set_xlim(0,data.max()*1.15)
    ax.set_xlabel(label)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True,nbins=5))
    ax.grid(axis="x",color="#E6EBF1")
    ax.set_axisbelow(True)
    save(name)


def donut(ax, data):
    wedges,_=ax.pie(data,colors=COLORS,startangle=90,counterclock=False,
                    wedgeprops={"width":.28,"edgecolor":"white","linewidth":2})
    ax.text(0,0,f"{data.sum():,}\ntitles",ha="center",va="center",weight="bold",size=14)
    ax.legend(wedges,[f"{i}   {v/data.sum():.1%}" for i,v in data.items()],
              loc="center left",bbox_to_anchor=(.96,.5),frameon=False,fontsize=10)


def heat(data,title,name,note,fmt=".0f",height=6):
    ax=panel(title,note,height=height)
    sns.heatmap(data,annot=True,fmt=fmt,cmap=sns.light_palette(BLUE,as_cmap=True),
                linewidths=1,linecolor="white",cbar=False,annot_kws={"size":9},ax=ax)
    ax.set(xlabel="",ylabel="")
    ax.tick_params(axis="x",rotation=25,labelsize=9)
    ax.tick_params(axis="y",rotation=0,labelsize=10)
    save(name)


def stacked(frame,title,name,note,percent=False):
    ax=panel(title,note,height=6.4)
    frame.plot.barh(stacked=True,ax=ax,color=COLORS,width=.71)
    ax.invert_yaxis()
    ax.legend(loc="lower center",bbox_to_anchor=(.5,1),ncol=5,frameon=False,fontsize=10)
    ax.set(ylabel="",xlabel="Share of titles (%)" if percent else "Titles")
    if percent:
        ax.set_xlim(0,100)
    save(name)


def offline(fig,name,geo=None):
    html=fig.to_html(include_plotlyjs=True,full_html=True,config={"displaylogo":False,"responsive":True})
    if geo:
        asset=json.dumps(geo,ensure_ascii=True,separators=(",",":")).replace("</","<\\/")
        script="<script>window.PlotlyGeoAssets={topojson:{world_50m:"+asset+"}};</script>"
        html=html.replace("<head>","<head>"+script,1)
    html=html.replace("<head>", "<head><style>html,body{height:100%;margin:0}body>div{height:100%}</style>",1)
    (GRAPHS / (name+".html")).write_text(html,encoding="utf8")
