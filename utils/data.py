"""Load and cache the application's education data."""

from pathlib import Path

import streamlit as st
import pandas as pd
import geopandas as gpd


@st.cache_data
def get_nvo_data():
    """Load NVO results from the compressed CSV data file.

    Returns:
        A DataFrame containing the NVO results.
    """
    data_path = Path(__file__).resolve().parent.parent / "data" / "nvo_data.csv.gz"
    return pd.read_csv(data_path)


@st.cache_data
def get_geo_shapes(district):
    """Load geographic boundaries for the selected district or all districts.

    Args:
        district: Selected district name, or ``"ВСИЧКИ"`` for all districts.

    Returns:
        A GeoDataFrame of geographic boundaries with a ``name`` column.
    """
    data_path = Path(__file__).resolve().parent.parent / "data"
    if district != "ВСИЧКИ":
        df_shape_district = gpd.read_file(data_path / "obshtini.json")
    else:

        repl_dict = {
            "София-град": "София-Град",
            "Кърджалийска": "Кърджали",
            "Плевенска": "Плевен",
            "Русенска": "Русе",
            "Sofija": "София-Област",
            "Търговищка": "Търговище",
        }
        df_shape_district = gpd.read_file(data_path / "BGR_adm1.shp")
        df_shape_district["NL_NAME_1"].replace(repl_dict, inplace=True)
        df_shape_district = df_shape_district.rename(
            columns={"NL_NAME_1": "name"}, inplace=False
        )
    return df_shape_district
