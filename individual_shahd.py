"""Individual component - Shahd Zughair (202211162).

Question: do more processed foods have worse Nutri-Scores?

Run on its own:        streamlit run individual_shahd.py
Use inside a team app: from individual_shahd import render; render(df)
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

AUTHOR = "Shahd Zughair - 202211162"
TITLE = f"{AUTHOR} | Processing vs Nutri-Score"

GRADES = ["A", "B", "C", "D", "E"]
# Official Nutri-Score colours, so the chart reads like the label on a package
GRADE_COLORS = {"A": "#038141", "B": "#85BB2F", "C": "#FECB02", "D": "#EE8100", "E": "#E63E11"}
NOVA_NAMES = {
    1: "1: Unprocessed",
    2: "2: Cooking ingredients",
    3: "3: Processed",
    4: "4: Ultra-processed",
}
NOVA_ORDER = list(NOVA_NAMES.values())
NUTRIENTS = {
    "Sugars (g)": "sugars_100g",
    "Fat (g)": "fat_100g",
    "Saturated fat (g)": "saturated-fat_100g",
    "Salt (g)": "salt_100g",
    "Proteins (g)": "proteins_100g",
    "Fiber (g)": "fiber_100g",
}


def prepare(df):
    """Keep products that have a NOVA group and add readable labels."""
    data = df.dropna(subset=["nova_group"]).copy()
    data["nova"] = data["nova_group"].astype(float).astype(int).map(NOVA_NAMES)
    data["grade"] = data["nutriscore_grade"].str.upper()
    return data


def share(data, group, grades):
    """Percentage of a NOVA group's graded products that have one of these grades."""
    graded = data[(data["nova"] == NOVA_NAMES[group]) & data["grade"].isin(GRADES)]
    if graded.empty:
        return None
    return 100 * graded["grade"].isin(grades).mean()


def percent(value):
    return "no data" if value is None else f"{value:.0f}%"


def render(df):
    st.header("Processing vs Nutri-Score")
    st.caption("Individual Analysis | Shahd Zughair | 202211162")
    st.markdown(
        "Do more processed foods have worse Nutri-Scores? Use the filters to compare "
        "countries, NOVA groups, Nutri-Score grades and energy levels."
    )
    data = prepare(df)

    # ---- Sidebar filters: they apply to every number, chart and table below ----
    st.sidebar.subheader("Shahd's Interactive Filters")
    countries = data["main_country"].value_counts().head(10).index.tolist()
    country = st.sidebar.selectbox("Country", ["All countries"] + countries, key="sz_country")
    groups = st.sidebar.multiselect("NOVA Group", NOVA_ORDER, default=NOVA_ORDER, key="sz_nova")
    grades = st.sidebar.multiselect("Nutri-Score", GRADES, default=GRADES, key="sz_grades")
    nutrient_label = st.sidebar.selectbox(
        "Nutrient to compare (per 100 g)", list(NUTRIENTS), key="sz_nutrient"
    )
    low, high = st.sidebar.slider(
        "Energy (kcal per 100 g)", 0, 900, (0, 900), step=10, key="sz_energy"
    )
    nutrient = NUTRIENTS[nutrient_label]

    # A filter left at its default removes nothing, so products with missing values stay
    if country != "All countries":
        data = data[data["main_country"] == country]
    if len(groups) < len(NOVA_ORDER):
        data = data[data["nova"].isin(groups)]
    if len(grades) < len(GRADES):
        data = data[data["grade"].isin(grades)]
    if (low, high) != (0, 900):
        data = data[data["energy-kcal_100g"].between(low, high)]
    if data.empty:
        st.warning("No products match the selected filters. Adjust the filters in the sidebar.")
        return

    # ---- Headline numbers ----
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Products shown", f"{len(data):,}")
    k2.metric("Ultra-processed", percent(100 * (data["nova"] == NOVA_NAMES[4]).mean()))
    k3.metric("Unprocessed scoring D or E", percent(share(data, 1, ["D", "E"])))
    k4.metric("Ultra-processed scoring D or E", percent(share(data, 4, ["D", "E"])))

    # ---- Chart 1: Nutri-Score mix inside each NOVA group (click to select) ----
    graded = data[data["grade"].isin(GRADES)]
    mix = graded.groupby(["nova", "grade"]).size().reset_index(name="products")
    mix["percent"] = 100 * mix["products"] / mix.groupby("nova")["products"].transform("sum")

    st.subheader("Nutri-Score by Processing Level")
    st.write("Each bar is one NOVA group, split by the Nutri-Score grades of its products.")
    fig_mix = px.bar(
        mix, x="nova", y="percent", color="grade",
        category_orders={"nova": NOVA_ORDER, "grade": GRADES},
        color_discrete_map=GRADE_COLORS,
        hover_data={"products": ":,", "percent": ":.1f"},
        labels={"nova": "NOVA group", "percent": "% of products", "grade": "Nutri-Score"},
        title="Nutri-Score mix by processing level<br><sup>" + AUTHOR + "</sup>",
    )
    event = st.plotly_chart(fig_mix, on_select="rerun", selection_mode="points", key="sz_mix")
    st.caption("Click a bar to list that group's products below.")

    # ---- Chart 2: typical amount of the chosen nutrient ----
    typical = data.groupby("nova")[nutrient].agg(["median", "count"]).reset_index()
    st.subheader(f"Median {nutrient_label} by Processing Level")
    st.write("The median is the typical value for a product in each NOVA group.")
    fig_nutrient = px.bar(
        typical, x="nova", y="median", text_auto=".1f",
        category_orders={"nova": NOVA_ORDER},
        hover_data={"count": ":,"},
        labels={"nova": "NOVA group", "median": f"Median {nutrient_label}", "count": "Products"},
        title=f"Median {nutrient_label} per 100 g<br><sup>{AUTHOR}</sup>",
    )
    fig_nutrient.update_traces(marker_color="#4C78A8")
    st.plotly_chart(fig_nutrient, key="sz_bar")

    # ---- Chart 3: the products inside the selected group (linked to chart 1) ----
    points = event.selection.points
    selected = points[0]["x"] if points else NOVA_NAMES[4]
    group = data[(data["nova"] == selected) & data["grade"].isin(GRADES)]
    group = group.dropna(subset=["energy-kcal_100g", nutrient])

    st.subheader(f"Products in group {selected}")
    if group.empty:
        st.info("No products in this group for the current filters.")
    else:
        show_products(group, nutrient, nutrient_label)

    with st.expander("View Filtered Data"):
        columns = ["product_name", "brands", "main_country", "grade", "nova",
                   "energy-kcal_100g", nutrient]
        st.dataframe(data[[c for c in columns if c in data.columns]])

    st.caption(
        "Individual component developed by Shahd Zughair (202211162). "
        "Source: Open Food Facts."
    )


def show_products(group, nutrient, nutrient_label):
    fig_products = px.scatter(
        group, x="energy-kcal_100g", y=nutrient, color="grade",
        category_orders={"grade": GRADES},
        color_discrete_map=GRADE_COLORS,
        hover_name="product_name",
        hover_data={"brands": True, "main_country": True},
        labels={
            "energy-kcal_100g": "Energy (kcal per 100 g)", nutrient: nutrient_label,
            "grade": "Nutri-Score", "brands": "Brand", "main_country": "Country",
        },
        title=f"{len(group):,} products: energy vs {nutrient_label}<br><sup>{AUTHOR}</sup>",
        opacity=0.6,
    )
    st.plotly_chart(fig_products, key="sz_scatter")


if __name__ == "__main__":
    st.set_page_config(page_title="Processing vs Nutri-Score", layout="wide")
    render(pd.read_csv(Path(__file__).with_name("food_clean.csv"), low_memory=False))
