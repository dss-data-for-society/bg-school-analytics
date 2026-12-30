"""Display rankings of schools based on education statistics."""

import streamlit as st

from utils.data import get_filtered_rank_nvo_data

state = st.session_state

rank_groups = {
    "top10": "Най-добри 10 училища",
    "increase10": "Най-подобряващи се 10 училища",
    "bottom10": "Най-слаби 10 училища",
    "decrease10": "Най-влошаващи се 10 училища",
}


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
    state.year, state.grade, state.subject, state.district, 10 if exclude_small else 0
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
