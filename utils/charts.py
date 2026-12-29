"""Weighted statistical helpers and Plotly chart builders."""

import math
import uuid
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def aggr_func(group_df, value_col="score", weight_col=None):
    """Compute the weighted average of a value column.

    Args:
        group_df: DataFrame containing the values and optional weights.
        value_col: Name of the column containing the values to aggregate.
        weight_col: Optional name of the column containing row weights.

    Returns:
        A Series containing the weighted average under the ``avg_{value_col}`` key.
    """
    if weight_col is None:
        weight_col = f"_weight_{uuid.uuid4().hex}"
    if weight_col not in group_df.columns:
        df_aggr = group_df[[value_col]].copy()
        df_aggr[weight_col] = 1
    else:
        df_aggr = group_df[[weight_col, value_col]]
    numb = df_aggr[weight_col].sum()
    mean = (df_aggr[weight_col] * df_aggr[value_col]).sum() / numb
    return pd.Series(
        {
            f"avg_{value_col}": mean,
        }
    )


def quantile(df, qtl, value_col="score", weight_col=None):
    """Return weighted quantiles for the requested probabilities.

    Args:
        df: DataFrame containing the values and optional weights.
        qtl: Iterable of probabilities between zero and one.
        value_col: Name of the column containing the values to quantify.
        weight_col: Optional name of the column containing row weights.

    Returns:
        A list of interpolated weighted quantile values.
    """
    if weight_col is None:
        weight_col = f"_weight_{uuid.uuid4().hex}"
    cum_col = "cum_" + weight_col
    if weight_col not in df.columns:
        df_q = df[[value_col]].sort_values(value_col)
        df_q[weight_col] = 1
    else:
        df_q = df[[weight_col, value_col]].sort_values(value_col)

    df_q[cum_col] = df_q[weight_col].cumsum()
    total = df_q[weight_col].sum()

    def process_q(numb):
        numb_f = math.floor(numb)
        numb_c = math.ceil(numb)
        score_f = df_q[df_q[cum_col] >= numb_f][value_col].iloc[0]
        score_c = df_q[df_q[cum_col] >= numb_c][value_col].iloc[0]
        if numb_f == numb_c:
            score = score_f
        else:
            score = score_f * (numb - numb_f) + score_c * (numb_c - numb)
        return score

    q_numb = [process_q(q * total) for q in qtl]
    return q_numb


def prepare_box_data(
    df_plot,
    name,
    value_col,
    weight_col=None,
    orientation="h",
):
    """Build Plotly traces for a weighted box plot and its outliers.

    Args:
        df_plot: DataFrame containing the values and optional weights.
        name: Label used for the box plot category.
        value_col: Name of the column containing the values to plot.
        weight_col: Optional name of the column containing row weights.
        orientation: Box plot orientation, either ``"h"`` or ``"v"``.

    Returns:
        A list of Plotly traces containing the box plot and outlier markers.
    """
    qntl = quantile(
        df_plot,
        [0.25, 0.5, 0.75],
        value_col=value_col,
        weight_col=weight_col,
    )
    lowerfence = qntl[0] - (qntl[2] - qntl[0]) * 1.5
    lowerfence = df_plot[df_plot[value_col] >= lowerfence][value_col].min()
    upperfence = qntl[1] + (qntl[2] - qntl[0]) * 1.5
    upperfence = df_plot[df_plot[value_col] <= upperfence][value_col].max()
    df_outlier = df_plot[
        (df_plot[value_col] < lowerfence) | (df_plot[value_col] > upperfence)
    ]

    aggr_data = aggr_func(df_plot, value_col=value_col, weight_col=weight_col)

    box_data = [
        lowerfence,
        qntl[0],
        qntl[1],
        qntl[2],
        upperfence,
        aggr_data[f"avg_{value_col}"],
    ]

    box_params = {
        "marker_color": st.get_option("theme.primaryColor"),
        "name": str(name),
        "q1": [qntl[0]],
        "q3": [qntl[2]],
        "median": [qntl[1]],
        "mean": [aggr_data[f"avg_{value_col}"]],
        "lowerfence": [lowerfence],
        "upperfence": [upperfence],
        "hovertemplate": None,
        "orientation": orientation,
        "hoverinfo": "skip",
        "showlegend": False,
        "boxmean": True,
    }
    if orientation == "h":
        box_params["y"] = [name]
    else:
        box_params["x"] = [name]

    data = [
        go.Box(**box_params),
        go.Scatter(
            x=(
                df_outlier[value_col]
                if orientation == "h"
                else [name] * df_outlier.shape[0]
            ),
            y=(
                [name] * df_outlier.shape[0]
                if orientation == "h"
                else df_outlier[value_col]
            ),
            text=df_outlier["school_name"],
            hovertemplate=(
                "%{text}: %{x:.2f}" if orientation == "h" else "%{text}: %{y:.2f}"
            ),
            mode="markers",
            showlegend=False,
            name="",
            marker={
                "color": st.get_option("theme.primaryColor"),
                "size": 2,
            },
        ),
        go.Scatter(
            x=box_data if orientation == "h" else [name] * 6,
            y=[name] * 6 if orientation == "h" else box_data,
            text=["долна граница", "q1", "медиана", "q3", "горна граница", "средно"],
            hovertemplate=(
                "%{text}: %{x:.2f}" if orientation == "h" else "%{text}: %{y:.2f}"
            ),
            mode="markers",
            showlegend=False,
            name="",
            marker={
                "opacity": 0,
                "color": st.get_option("theme.primaryColor"),
            },
        ),
    ]
    return data


def plot_distribution(df_plot, value_col, weight_col=None):
    """Create a compact Plotly box plot for a score distribution.

    Args:
        df_plot: DataFrame containing the values and optional weights.
        value_col: Name of the column containing the values to plot.
        weight_col: Optional name of the column containing row weights.

    Returns:
        A Plotly figure with a compact weighted box plot and outliers.
    """
    data = prepare_box_data(df_plot, 0, value_col, weight_col)
    layout = go.Layout(
        height=40,
        margin={"r": 0, "t": 0, "l": 0, "b": 0},
        yaxis={"visible": False, "showticklabels": False},
    )
    fig = go.Figure(data=data, layout=layout)

    return fig
