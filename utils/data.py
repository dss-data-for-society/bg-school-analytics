"""Load and cache the application's education data."""

from pathlib import Path

import streamlit as st
import pandas as pd


@st.cache_data
def get_nvo_data():
    """Load NVO results from the compressed CSV data file."""
    data_path = Path(__file__).resolve().parent.parent / "data" / "nvo_data.csv.gz"
    return pd.read_csv(data_path)
