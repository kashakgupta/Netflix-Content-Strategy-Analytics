import streamlit as st
from src import analytics as bi
from dashboard.ui import selection, rank, chart, bars, pivot, TEAL

data=selection()
st.caption("Counts use distinct catalogue IDs. A shared name can identify multiple people. Frequency of credits does not measure popularity.")
for column,field,color in zip(st.columns(2),["director","actor"],["#FF3946",TEAL]):
    with column:
        query=st.text_input(f"Search {field}s",key="search_"+field+"_rank",placeholder=f"Enter a {field} name")
        scores=bi.label_ranking(data,field)
        if query.strip():
            scores=scores[scores[field].str.casefold().str.contains(query.strip().casefold(),regex=False)]
        if scores.empty:
            st.info(f"No matching {field} credits.")
            continue
        rank(scores,field,field,"Top "+field+"s",f"{len(scores):,} matching names",color)
        split=bi.label_ranking(data,field,"type").pivot(index=field,columns="type",values="titles").fillna(0)
        table=scores.set_index(field).join(split).astype(int)
        st.dataframe(table,height=240)
        person=st.selectbox(f"Inspect {field}",scores[field],key="focus_"+field)
        ids=getattr(data,"directors" if field=="director" else "cast")
        filmography=data.genres[data.genres.show_id.isin(ids.loc[ids[field].eq(person),"show_id"])]
        genre=filmography.groupby("genre").show_id.nunique().nlargest(8)
        chart(bars(genre.to_frame("Titles"),horizontal=True),field+"_genres",person,"Leading genres across credited titles")
