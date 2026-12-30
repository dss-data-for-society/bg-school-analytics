"""Configure and run the Streamlit application."""

import streamlit as st
import numpy as np

from utils.data import get_nvo_data

subject_dict = {
    "МАТ": "Математика",
    "БЕЛ": "Български език и литература",
    "ЧО": "Човек и общество",
    "ЧП": "Човек и природа",
    "ИСТ": "История и цивилизации",
    "ФА": "Физика и астрономия",
    "ГЕО": "География и икономика",
    "ХООС": "Химия и опазване на околната среда",
    "ФИЛ": "Философия",
    "БЗО": "Биология и здравно образование",
    "АЕ": "Английски език",
    "РЕ": "Руски език",
    "НЕ": "Немски език",
    "ИспЕ": "Испански език",
    "ФрЕ": "Френски език",
    "ИтЕ": "Италиански език",
    "Инф": "Информатика",
    "ИТ": "Информационни технологии",
    "МУЗ": "Музика",
    "ИИ": "Изобразително изкуство",
    "Пр": "Предприемачество",
}


st.set_page_config(
    page_title="Българското училище в данни",
    page_icon="assets/bg-school-logo.svg",
    layout="wide",
)

st.logo(
    "assets/bg-school-logo-horizontal.svg",
    icon_image="assets/bg-school-logo.svg",
    size=50,
)

# st.title("Анализ на НВО резултати")
# st.caption("Анализирайте резултатите от НВО по клас, година и предмет")


with st.container(horizontal=True, vertical_alignment="center"):
    with st.container(gap=None):
        # st.title(page.title, icon=page.icon, anchor=False)
        summary = st.empty()

df_nvo_data = get_nvo_data()

with st.sidebar:
    st.markdown("Анализирайте резултатите от НВО по клас, година и предмет")

    grade = st.segmented_control(
        "Клас",
        [4, 7, 10, 12],
        default=7,
        key="grade",
    )
    years = df_nvo_data[df_nvo_data["grade"] == grade]["year"].unique()
    year = st.selectbox(
        "Година",
        years,
        index=int(np.argmax(years)),
        key="year",
    )

    subject = st.selectbox(
        "Предмет",
        df_nvo_data[(df_nvo_data["grade"] == grade) & (df_nvo_data["year"] == year)][
            "subject"
        ].unique(),
        format_func=lambda x: subject_dict.get(x, x),
        key="subject",
    )

    district = st.selectbox(
        "Област",
        ["ВСИЧКИ"]
        + list(
            df_nvo_data[
                (df_nvo_data["grade"] == grade) & (df_nvo_data["year"] == year)
            ]["district"].unique()
        ),
        key="district",
    )

page = st.navigation(
    [
        st.Page(
            "app_pages/overview.py",
            title="Общ преглед",
            icon=":material/dashboard:",
            default=True,
        ),
        st.Page(
            "app_pages/region.py",
            title=f"Анализ по  {'общини' if district != 'ВСИЧКИ' else 'области'}",
            icon=":material/map:",
        ),
        st.Page(
            "app_pages/ranking.py",
            title="Класации",
            icon=":material/leaderboard:",
        ),
        st.Page(
            "app_pages/about.py",
            title="За проекта",
            icon=":material/info:",
        ),
    ],
    position="top",
)

page.run()
