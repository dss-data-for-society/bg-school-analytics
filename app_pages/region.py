"""Display regional education statistics and visualizations."""

import streamlit as st
import pandas as pd

from utils.charts import plot_bb, aggr_func, plot_region_map, plot_var_distr, plot_bars
from utils.data import get_filtered_nvo_data, get_geo_shapes, get_filtered_prev_nvo_data

state = st.session_state


def calc_variance_stats(group_df):
    """Calculate total and hierarchical variance components for grouped results.

    Args:
        group_df: DataFrame with district, municipality, settlement, score, and
            student-count columns.

    Returns:
        A Series containing total variance and its settlement-to-national
        components.
    """
    df = group_df.copy()
    df_stl_mean = (
        df.groupby(["district", "minicipality", "settlement"])[
            ["score", "numb", "district", "minicipality", "settlement"]
        ]
        .apply(lambda x: aggr_func(x, "score", "numb"))
        .reset_index()
    )
    df = df.merge(
        df_stl_mean[["district", "minicipality", "settlement", "avg_score"]].rename(
            columns={"avg_score": "avg_stl_score"}
        ),
        on=["district", "minicipality", "settlement"],
    )
    df_mncpl_mean = (
        df.groupby(["district", "minicipality"])[
            ["score", "numb", "district", "minicipality"]
        ]
        .apply(lambda x: aggr_func(x, "score", "numb"))
        .reset_index()
    )
    df = df.merge(
        df_mncpl_mean[["district", "minicipality", "avg_score"]].rename(
            columns={"avg_score": "avg_mncpl_score"}
        ),
        on=["district", "minicipality"],
    )
    df_dstr_mean = (
        df.groupby(["district"])[["score", "numb", "district"]]
        .apply(lambda x: aggr_func(x, "score", "numb"))
        .reset_index()
    )
    df = df.merge(
        df_dstr_mean[["district", "avg_score"]].rename(
            columns={"avg_score": "avg_dstr_score"}
        ),
        on=["district"],
    )
    numb = df["numb"].sum()
    mean = (df["numb"] * df["score"]).sum() / numb
    var_total = (((df["score"] - mean) ** 2) * df["numb"]).sum() / (numb - 1)

    var_stl = (((df["score"] - df["avg_stl_score"]) ** 2) * df["numb"]).sum() / (
        numb - 1
    )
    var_mncpl = (
        ((df["avg_stl_score"] - df["avg_mncpl_score"]) ** 2) * df["numb"]
    ).sum() / (numb - 1)
    var_dstr = (
        ((df["avg_mncpl_score"] - df["avg_dstr_score"]) ** 2) * df["numb"]
    ).sum() / (numb - 1)
    var_nat = (((df["avg_dstr_score"] - mean) ** 2) * df["numb"]).sum() / (numb - 1)

    return pd.Series(
        {
            "var_total": var_total,
            "var_stl": var_stl,
            "var_mncpl": var_mncpl,
            "var_dstr": var_dstr,
            "var_nat": var_nat,
        }
    )


df_filtered = get_filtered_nvo_data(
    state.year, state.grade, state.subject, state.district
)
df_filtered_prev = get_filtered_prev_nvo_data(
    state.year, state.grade, state.subject, state.district
)

df_shape_district = get_geo_shapes(state.district)


if state.district != "ВСИЧКИ":
    DISTRICT_LABEL = "общини"
    GROUP_BY_COL = "minicipality"
else:
    DISTRICT_LABEL = "области"
    GROUP_BY_COL = "district"

metric_columns = st.columns(5, gap="small")

stat = calc_variance_stats(df_filtered)
stat_prev = calc_variance_stats(df_filtered_prev)

with metric_columns[0].container():
    st.metric(
        "Обща дисперсия",
        f"{stat['var_total']:.2f}",
        border=True,
        help="Обща дисперсия между училищата",
        delta=f"{stat['var_total'] - stat_prev['var_total']:.2f}",
        delta_color="inverse",
    )
with metric_columns[4].container():
    st.metric(
        "Дисперсия училища",
        f"{stat['var_stl']:.2f}",
        border=True,
        help="Дисперсия между училищата в едно населено място",
        delta=f"{stat['var_stl'] - stat_prev['var_stl']:.2f}",
        delta_color="inverse",
    )
with metric_columns[3].container():
    st.metric(
        "Дисперсия населени места",
        f"{stat['var_mncpl']:.2f}",
        border=True,
        help="Дисперсия между населените места в една община",
        delta=f"{stat['var_mncpl'] - stat_prev['var_mncpl']:.2f}",
        delta_color="inverse",
    )

    # metric_columns3 = st.columns(3, gap="small")
with metric_columns[2].container():
    st.metric(
        "Дисперсия общини",
        f"{stat['var_dstr']:.2f}",
        border=True,
        help="Дисперсия между общините в една област",
        delta=f"{stat['var_dstr'] - stat_prev['var_dstr']:.2f}",
        delta_color="inverse",
    )

with metric_columns[1].container():
    st.metric(
        "Дисперсия области",
        f"{stat['var_nat']:.2f}",
        border=True,
        help="Дисперсия между областите в страната",
        delta=f"{stat['var_nat'] - stat_prev['var_nat']:.2f}",
        delta_color="inverse",
    )

chart_columns = st.columns(2, gap="small")

with chart_columns[0].container(border=False):
    with st.card("Принос на отделните видове дисперсия към общата дисперсия"):
        st.plotly_chart(
            plot_var_distr(stat),
            width="stretch",
            config={"displayModeBar": False},
        )

with chart_columns[1].container(border=True):
    df_aggr_district = (
        df_filtered.groupby([GROUP_BY_COL])[[GROUP_BY_COL, "score", "numb"]]
        .apply(lambda x: aggr_func(x, "score", "numb"))
        .reset_index()
    )

    df_plot = df_shape_district.merge(
        df_aggr_district,
        left_on="name",
        right_on=GROUP_BY_COL,
    )
    st.plotly_chart(
        plot_region_map(df_plot, "avg_score", state.grade),
        width="stretch",
        config={"displayModeBar": False},
    )


with st.card(f"Разпределение на резултата по {DISTRICT_LABEL}"):
    st.plotly_chart(
        plot_bb(
            df_filtered,
            "minicipality" if state.district != "ВСИЧКИ" else "district",
            "score",
            "numb",
        ),
        width="stretch",
        config={"displayModeBar": False},
    )

with st.card(f"Брой училища по {DISTRICT_LABEL}"):
    df_group = (
        df_filtered[[GROUP_BY_COL, "school_id"]]
        .groupby([GROUP_BY_COL])
        .count()
        .reset_index()
    )
    st.plotly_chart(
        plot_bars(df_group, "school_id", GROUP_BY_COL),
        width="stretch",
        config={"displayModeBar": False},
    )

with st.card(f"Брой ученици по {DISTRICT_LABEL}"):
    df_group = (
        df_filtered[[GROUP_BY_COL, "numb"]].groupby([GROUP_BY_COL]).sum().reset_index()
    )
    st.plotly_chart(
        plot_bars(df_group, "numb", GROUP_BY_COL),
        width="stretch",
        config={"displayModeBar": False},
    )

with st.card(f"Разпределение на броя ученици по {DISTRICT_LABEL}"):
    st.plotly_chart(
        plot_bb(
            df_filtered,
            "minicipality" if state.district != "ВСИЧКИ" else "district",
            "numb",
        ),
        width="stretch",
        config={"displayModeBar": False},
    )
