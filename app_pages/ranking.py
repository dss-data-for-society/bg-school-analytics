"""Display rankings of schools based on education statistics."""

import streamlit as st
import pandas as pd
import plotly.express as px

from utils.data import get_filtered_rank_nvo_data

state = st.session_state

rank_groups = {
    "top10": "Най-добри 10 училища",
    "increase10": "Най-подобряващи се 10 училища",
    "bottom10": "Най-слаби 10 училища",
    "decrease10": "Най-влошаващи се 10 училища",
}

with st.card("Класации", border=False):
    with st.container(
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
        width="stretch",
    ):
        rank = st.segmented_control(
            None,
            list(rank_groups.keys()),
            default="top10",
            format_func=lambda x: rank_groups.get(x, x),
        )

        exclude_small = st.toggle("Изключи училища с под 10 ученика", value=False)

    df_rank = get_filtered_rank_nvo_data(
        state.year,
        state.grade,
        state.subject,
        state.district,
        10 if exclude_small else 0,
    )
    if rank == "top10":
        df_table = df_rank.sort_values(by=["rank"])
    elif rank == "increase10":
        df_table = df_rank.sort_values(by=["rank_rank"])
    elif rank == "bottom10":
        df_table = df_rank.sort_values(by=["rank"], ascending=False)
    else:
        df_table = df_rank.sort_values(by=["rank_rank"], ascending=False)

    df_table = df_table[
        [
            "rank",
            "rank_diff",
            "school_name",
            "district",
            "minicipality",
            "settlement",
            "numb",
            "score",
        ]
    ].head(10)

    st.dataframe(
        df_table,
        column_config={
            "rank": st.column_config.NumberColumn("Позиция", format="%d", pinned=True),
            "rank_diff": st.column_config.NumberColumn(
                "Промяна", format="%+d", pinned=True
            ),
            "school_name": st.column_config.TextColumn("Училище", pinned=True),
            "district": st.column_config.TextColumn("Област"),
            "minicipality": st.column_config.TextColumn("Община"),
            "settlement": st.column_config.TextColumn("Населено място"),
            "numb": st.column_config.NumberColumn("# ученици", format="%d"),
            "score": st.column_config.NumberColumn("Резултат", format="%.2f"),
        },
        hide_index=True,
    )

df_rank["quintile"] = pd.qcut(df_rank["rank"], q=5, labels=False) + 1
df_rank["quintile_prev"] = pd.qcut(df_rank["rank_prev"], q=5, labels=False) + 1

sameq_numb = df_rank[df_rank["quintile"] == df_rank["quintile_prev"]][
    "school_id"
].count()
betterq_numb = df_rank[df_rank["quintile"] < df_rank["quintile_prev"]][
    "school_id"
].count()
worseq_numb = df_rank[df_rank["quintile"] > df_rank["quintile_prev"]][
    "school_id"
].count()

total_numb = sameq_numb + betterq_numb + worseq_numb

matrix = (
    pd.crosstab(
        df_rank["quintile"],
        df_rank["quintile_prev"],
        normalize="index",
    )
    * 100
)

with st.card("Устойчивост на представянето", border=False):
    trans_columns = st.columns([3, 2, 1])
    with trans_columns[2]:
        st.metric(
            "Запазили квинтила си",
            sameq_numb / total_numb,
            format="percent",
            border=True,
        )
        # with trans_columns[1]:
        st.metric(
            "Подобрили квинтила си",
            betterq_numb / total_numb,
            format="percent",
            border=True,
        )
        # with trans_columns[2]:
        st.metric(
            "Влошили квинтила си",
            worseq_numb / total_numb,
            format="percent",
            border=True,
        )

    with trans_columns[1].container(border=True):
        st.caption("Матрица на преходите")
        fig = px.imshow(
            matrix,
            text_auto=".1f",
            color_continuous_scale=st.get_option("theme.chartSequentialColors"),
            zmin=0,
            zmax=100,
            labels={
                "x": f"Квинтил през {state.year -1} г.",
                "y": f"Квинтил през {state.year} г.",
                "color": "Дял (%)",
            },
        )
        fig.update_layout(
            margin={"r": 0, "t": 0, "l": 0, "b": 0, "pad": 4, "autoexpand": True},
            height=240,
        )
        fig.update_xaxes(tickmode="linear", dtick=1)
        fig.update_yaxes(tickmode="linear", dtick=1)

        st.plotly_chart(
            fig,
            width="stretch",
            config={"displayModeBar": False},
        )

    with trans_columns[0]:
        st.markdown("""
За целите на анализа училищата се подреждат в низходящ ред според средния си резултат от съответния изпит и се разделят на пет приблизително равни по брой училища групи, наречени квинтилни групи:

- Q1 – 20% от училищата с най-високи резултати;
- Q2 – следващите 20% от училищата;
- Q3 – средните 20% от училищата;
- Q4 – следващите 20% от училищата;
- Q5 – 20% от училищата с най-ниски резултати.

Квинтилните групи се определят за всяка година поотделно. По този начин принадлежността към дадена група отразява относителното представяне на училището спрямо останалите училища, независимо от общото равнище на резултатите през съответната година.
""")
