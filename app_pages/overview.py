"""Overview page with school performance metrics and score distributions."""

import math
import pandas as pd
import streamlit as st
from utils.data import get_nvo_data

from utils.charts import plot_distribution, quantile

df_nvo_data = get_nvo_data()

state = st.session_state


def calc_overview_stats(group_df):
    """Aggregate student and school performance statistics for a data group.

    Args:
        group_df: DataFrame containing school student counts and scores.

    Returns:
        A Series containing school counts, score statistics, and student averages.
    """
    cnt = group_df["numb"].count()
    numb = group_df["numb"].sum()
    median_students = group_df["numb"].median()
    mean = (group_df["numb"] * group_df["score"]).sum() / numb
    median = quantile(group_df, [0.5], "score", "numb")[0]
    min_score = group_df["score"].min()
    max_score = group_df["score"].max()
    std = math.sqrt(
        (((group_df["score"] - mean) ** 2) * group_df["numb"]).sum() / (numb - 1)
    )
    return pd.Series(
        {
            "numb_schools": cnt,
            "numb_students": numb,
            "avg_score": mean,
            "min_score": min_score,
            "max_score": max_score,
            "median_score": median,
            "std_score": std,
            "avg_students_per_school": numb / cnt,
            "median_students_per_school": median_students,
        }
    )


df_filtered = df_nvo_data[
    (df_nvo_data["year"] == state.year)
    & (df_nvo_data["grade"] == state.grade)
    & (df_nvo_data["subject"] == state.subject)
]

df_filtered_prev = df_nvo_data[
    (df_nvo_data["year"] == (state.year - 1))
    & (df_nvo_data["grade"] == state.grade)
    & (df_nvo_data["subject"] == state.subject)
]

if state.district != "ВСИЧКИ":
    df_filtered = df_filtered[df_filtered["district"] == state.district]
    df_filtered_prev = df_filtered_prev[df_filtered_prev["district"] == state.district]

stats = calc_overview_stats(df_filtered)
stats_prev = calc_overview_stats(df_filtered_prev)

metric_columns = st.columns(4, gap="small")
with metric_columns[0].container():
    st.metric(
        "Брой ученици",
        int(stats["numb_students"]),
        border=True,
        delta=int(stats["numb_students"]) - int(stats_prev["numb_students"]),
        format="accounting",
    )
    st.metric(
        "Среден резултат",
        round(stats["avg_score"], 2),
        border=True,
        delta=round(stats["avg_score"] - stats_prev["avg_score"], 2),
    )
with metric_columns[1].container():
    st.metric(
        "Брой училища",
        int(stats["numb_schools"]),
        border=True,
        delta=int(stats["numb_schools"]) - int(stats_prev["numb_schools"]),
        format="accounting",
    )

    st.metric(
        "Медианен резултат на училище",
        round(stats["median_score"], 2),
        border=True,
        delta=round(stats["median_score"] - stats_prev["median_score"], 2),
    )

with metric_columns[2].container():
    st.metric(
        "Среден брой ученици на училище",
        round(
            stats["avg_students_per_school"],
            2,
        ),
        border=True,
        delta=round(
            stats["avg_students_per_school"] - stats_prev["avg_students_per_school"],
            2,
        ),
    )
    st.metric(
        "Минимален резултат на училище",
        round(stats["min_score"], 2),
        border=True,
        delta=round(stats["min_score"] - stats_prev["min_score"], 2),
    )

with metric_columns[3].container():
    st.metric(
        "Медианен брой ученици на училище",
        round(
            stats["median_students_per_school"],
            0,
        ),
        border=True,
        delta=round(
            stats["median_students_per_school"]
            - stats_prev["median_students_per_school"],
            0,
        ),
        format="accounting",
    )

    st.metric(
        "Максимален резултат на училище",
        round(stats["max_score"], 2),
        border=True,
        delta=round(stats["max_score"] - stats_prev["max_score"], 2),
    )

metric_columns_2 = st.columns(2, gap="small")

with metric_columns_2[0].container():
    with st.card("Разпределение на резултатите"):
        st.plotly_chart(
            plot_distribution(df_filtered, "score", "numb"),
            width="stretch",
            config={"displayModeBar": False},
        )

with metric_columns_2[1].container():
    with st.card("Разпределение на броя ученици по училища"):
        st.plotly_chart(
            plot_distribution(df_filtered, "numb"),
            width="stretch",
            config={"displayModeBar": False},
        )
