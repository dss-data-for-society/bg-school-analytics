"""Weighted statistical helpers and Plotly chart builders."""

import math
import uuid
import json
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


def plot_bb(df_plot, aggr_by, value_col, weight_col=None):
    """Create a box plot for score distributions grouped by a category.

    Args:
        df_plot: DataFrame containing categories, scores, and student counts.
        aggr_by: Name of the column used to group the distributions.
        value_col: Name of the column containing the values to plot.
        weight_col: Optional name of the column containing row weights.

    Returns:
        A Plotly figure containing one box plot per category.
    """
    aggr_by_values = df_plot[aggr_by].unique()
    data = []
    for value in aggr_by_values:
        data += prepare_box_data(
            df_plot[df_plot[aggr_by] == value],
            str(value),
            value_col,
            weight_col,
            orientation="v",
        )

    fig = go.Figure(data=data)
    fig.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0}, height=250)
    fig.update_xaxes(type="category", tickangle=-90)
    return fig


def plot_bars(df_plot, value_column, cat_column):
    """Create a vertical bar chart from value and category columns.

    Args:
        df_plot: DataFrame containing the values and categories to plot.
        value_column: Name of the column containing bar heights.
        cat_column: Name of the column containing category labels.

    Returns:
        A Plotly figure containing one vertical bar per category.
    """
    data = [
        go.Bar(
            name="",
            y=df_plot[value_column],
            x=df_plot[cat_column],
            orientation="v",
            marker_color=st.get_option("theme.primaryColor"),
            hovertemplate="%{x}: %{y:d}",
        ),
    ]
    fig = go.Figure(data=data)
    fig.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0}, height=250)
    fig.update_xaxes(type="category", tickangle=-90)
    return fig


def plot_region_map(df_plot, value, grade):
    """Create a choropleth map colored by a value for each region.

    Args:
        df_plot: GeoDataFrame containing region geometries and names.
        value: Name of the column used to color each region.
        grade: Grade level, used to select the color scale range.

    Returns:
        A Plotly choropleth figure.
    """
    if grade == 12:
        zmin = 2
        zmax = 6
    else:
        zmin = 0
        zmax = 100

    fig = go.Figure(
        data=go.Choropleth(
            geojson=json.loads(df_plot.to_json()),
            locations=df_plot.index,
            z=df_plot[value],
            locationmode="geojson-id",
            zmin=zmin,
            zmax=zmax,
            colorscale=st.get_option("theme.chartSequentialColors"),
            # showscale=False,
            autocolorscale=False,
            text=df_plot["name"],  # hover text
            # marker_line_color="white",  # line markers between states
        )
    )
    fig.update_geos(
        visible=False,
        fitbounds="geojson",
        showcountries=False,
        # scope="europe",
        # showframe=True,
    )
    fig.update_layout(
        margin={"r": 0, "t": 0, "l": 0, "b": 0, "pad": 4, "autoexpand": True},
        height=180,
        geo={"projection": {"type": "natural earth"}},
    )
    return fig


def plot_var_distr(data):
    """Create a stacked bar chart of variance components as percentages.

    Args:
        data: Series containing total variance and its component values.

    Returns:
        A Plotly figure showing each component's share of total variance.
    """
    fig = go.Figure(
        data=[
            go.Bar(
                name="Дисперсия между училищата в едно населено място",
                y=[0],
                x=[data["var_stl"] / data["var_total"]],
                orientation="h",
                width=0.25,
            ),
            go.Bar(
                name="Дисперсия между населените места в една община",
                y=[0],
                x=[data["var_mncpl"] / data["var_total"]],
                orientation="h",
                width=0.25,
            ),
            go.Bar(
                name="Дисперсия между общините в една област",
                y=[0],
                x=[data["var_dstr"] / data["var_total"]],
                orientation="h",
                width=0.25,
            ),
            go.Bar(
                name="Дисперсия между областите в страната",
                y=[0],
                x=[data["var_nat"] / data["var_total"]],
                orientation="h",
                width=0.25,
            ),
        ]
    )
    # Change the bar mode
    fig.update_layout(
        barmode="stack",
        barnorm="percent",
        legend={
            "yanchor": "top",
            "y": 0.3,
            "xanchor": "center",
            "x": 0.5,
        },
        margin={"r": 0, "t": 0, "l": 0, "b": 0},
        yaxis={"visible": False, "showticklabels": False},
        xaxis={"visible": False, "showticklabels": False, "ticksuffix": "%"},
        height=150,
    )
    fig.update_traces(texttemplate="%{x:.0%}", textposition="inside", hoverinfo="skip")
    return fig
