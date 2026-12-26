import streamlit as st
from src import analytics as bi
from dashboard.ui import selection

data=selection()
a,b,c=st.columns(3)
spec=bi.Filters(title=a.text_input("Title",key="search_title",placeholder="Search titles"),
                director=b.text_input("Director",key="search_director",placeholder="Search directors"),
                actor=c.text_input("Actor",key="search_actor",placeholder="Search actors"))
rows=bi.apply_filters(data,spec).titles
st.caption("Use the sidebar for genre and country. Search terms match literal text and must all apply to the same title.")
if rows.empty:
    st.info("No matching titles. Clear a search field or reset the filters.")
    st.stop()
a,b,c=st.columns([1,1,1],vertical_alignment="bottom")
options={"Title":"title","Year released":"release_year","Date added":"date_added","Format":"type"}
order=a.selectbox("Sort by",list(options),index=2,key="focus_sort")
descending=b.selectbox("Order",["Descending","Ascending"],key="focus_order")=="Descending"
rows=rows.sort_values([options[order],"show_id"],ascending=[not descending,True],na_position="last")
columns=["title","type","release_year","country","listed_in","rating","duration","director","cast","date_added","description"]
results=rows[columns].rename(columns={"listed_in":"Genres",**{k:k.replace("_"," ").title() for k in columns if k!="listed_in"}})
c.download_button("Download CSV",data=results.to_csv(index=False,date_format="%Y-%m-%d").encode("utf-8-sig"),
                  file_name="netflix_selection.csv",mime="text/csv",type="primary",icon=":material/download:",width="stretch",on_click="ignore")
st.subheader(f"{len(rows):,} matching title{'s' if len(rows)!=1 else ''}")
st.dataframe(results,hide_index=True,height=min(425,40+35*len(rows)),column_config={"Title":st.column_config.TextColumn(width="medium"),
    "Release Year":st.column_config.NumberColumn(format="%d"),"Date Added":st.column_config.DateColumn(format="D MMM YYYY")})
st.caption("Choose a record below to read its full description. The download follows the sort controls above.")
labels={r.show_id:f"{r.title} ({r.release_year}) · {r.show_id}" for r in rows.itertuples()}
item=st.selectbox("Title details",rows.show_id,format_func=labels.get,key="focus_record")
record=results.loc[rows.show_id.eq(item)].iloc[0]
st.write(record["Description"])
st.write("**Director**",record.fillna("Unknown")["Director"])
st.write("**Cast**",record.fillna("Unknown")["Cast"])
