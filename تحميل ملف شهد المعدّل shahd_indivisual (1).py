"""Shahd Zughair individual Streamlit component.
Use in a team app: import shahd_indivisual; shahd_indivisual.render(df)
Standalone: streamlit run shahd_indivisual.py (requires food_clean.csv beside this file).
"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

AUTHOR = "Shahd Zughair - 202211162"
GRADES = ["A", "B", "C", "D", "E"]
GRADE_COLORS = {"A": "#038141", "B": "#85BB2F", "C": "#FECB02", "D": "#EE8100", "E": "#E63E11"}
NOVA_NAMES = {1: "1: Unprocessed", 2: "2: Cooking ingredients", 3: "3: Processed", 4: "4: Ultra-processed"}
NOVA_ORDER = list(NOVA_NAMES.values())
NUTRIENTS = {
    "Sugars (g)": "sugars_100g", "Fat (g)": "fat_100g",
    "Saturated fat (g)": "saturated-fat_100g", "Salt (g)": "salt_100g",
    "Proteins (g)": "proteins_100g", "Fiber (g)": "fiber_100g",
}
REQUIRED = ["nova_group", "nutriscore_grade", "main_country", "energy-kcal_100g"]


def prepare(df):
    data = df.copy()
    for col in ["nova_group", "energy-kcal_100g", *NUTRIENTS.values()]:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.dropna(subset=["nova_group"])
    data["nova"] = data["nova_group"].map(NOVA_NAMES)
    data = data.dropna(subset=["nova"])
    data["grade"] = data["nutriscore_grade"].astype("string").str.upper().str.strip()
    return data


def share(data, group, grades):
    graded = data[(data["nova"] == NOVA_NAMES[group]) & data["grade"].isin(GRADES)]
    return None if graded.empty else 100 * graded["grade"].isin(grades).mean()


def percent(value):
    return "no data" if value is None else f"{value:.0f}%"


def render(df):
    st.header("Does more processing mean a worse Nutri-Score?")
    st.caption(f"Individual component by {AUTHOR}")
    if not isinstance(df, pd.DataFrame):
        st.error("Expected a pandas DataFrame.")
        return
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        st.error(f"Missing required columns: {missing}")
        return
    data = prepare(df)
    if data.empty:
        st.warning("No products have a valid NOVA group (1-4).")
        return

    available_nutrients = {label: col for label, col in NUTRIENTS.items() if col in data.columns}
    if not available_nutrients:
        st.error("No nutrient columns available for comparison.")
        return
    col1, col2, col3 = st.columns(3)
    countries = data["main_country"].dropna().astype(str).value_counts().head(10).index.tolist()
    country = col1.selectbox("Country", ["All countries"] + countries, key="sz_country")
    nutrient_label = col2.selectbox("Nutrient to compare (per 100 g)", list(available_nutrients), key="sz_nutrient")
    low, high = col3.slider("Energy (kcal per 100 g)", 0, 900, (0, 900), step=10, key="sz_energy")
    nutrient = available_nutrients[nutrient_label]
    if country != "All countries":
        data = data[data["main_country"].astype(str) == country]
    if (low, high) != (0, 900):
        data = data[data["energy-kcal_100g"].between(low, high)]
    if data.empty:
        st.warning("No products match these filters.")
        return

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Products shown", f"{len(data):,}")
    k2.metric("Ultra-processed", percent(100 * (data["nova"] == NOVA_NAMES[4]).mean()))
    k3.metric("Unprocessed scoring D or E", percent(share(data, 1, ["D", "E"])))
    k4.metric("Ultra-processed scoring D or E", percent(share(data, 4, ["D", "E"])))

    left, right = st.columns(2)
    graded = data[data["grade"].isin(GRADES)]
    mix = graded.groupby(["nova", "grade"]).size().reset_index(name="products")
    selected = NOVA_NAMES[4]
    if not mix.empty:
        mix["percent"] = 100 * mix["products"] / mix.groupby("nova")["products"].transform("sum")
        fig_mix = px.bar(mix, x="nova", y="percent", color="grade",
            category_orders={"nova": NOVA_ORDER, "grade": GRADES},
            color_discrete_map=GRADE_COLORS,
            hover_data={"products": ":,", "percent": ":.1f"},
            labels={"nova": "NOVA group", "percent": "% of products", "grade": "Nutri-Score"},
            title=f"Nutri-Score mix by processing level<br><sup>{AUTHOR}</sup>")
        # Use standard Plotly rendering for compatibility with older Streamlit versions.
        left.plotly_chart(fig_mix, use_container_width=True, key="sz_mix")
        selected = left.selectbox("Choose NOVA group for product chart", NOVA_ORDER,
            index=3, key="sz_selected_nova")
    else:
        left.info("No valid Nutri-Score grades available.")

    typical = data.groupby("nova")[nutrient].agg(["median", "count"]).reset_index()
    if typical["median"].notna().any():
        fig_nutrient = px.bar(typical, x="nova", y="median",
            category_orders={"nova": NOVA_ORDER}, hover_data={"count": ":,"},
            labels={"nova": "NOVA group", "median": f"Median {nutrient_label}", "count": "Products"},
            title=f"Median {nutrient_label} per 100 g<br><sup>{AUTHOR}</sup>")
        fig_nutrient.update_traces(marker_color="#4C78A8")
        right.plotly_chart(fig_nutrient, use_container_width=True, key="sz_bar")
    else:
        right.info("No valid values for the selected nutrient.")

    group = data[(data["nova"] == selected) & data["grade"].isin(GRADES)].dropna(
        subset=["energy-kcal_100g", nutrient]).copy()
    st.subheader(f"Products in group {selected}")
    if group.empty:
        st.info("No products in this group for the current filters.")
        return
    if "product_name" not in group.columns:
        group["product_name"] = "Unknown product"
    if "brands" not in group.columns:
        group["brands"] = "Unknown brand"
    fig_products = px.scatter(group, x="energy-kcal_100g", y=nutrient, color="grade",
        category_orders={"grade": GRADES}, color_discrete_map=GRADE_COLORS,
        hover_name="product_name", hover_data={"brands": True, "main_country": True},
        labels={"energy-kcal_100g": "Energy (kcal per 100 g)", nutrient: nutrient_label,
                "grade": "Nutri-Score", "brands": "Brand", "main_country": "Country"},
        title=f"{len(group):,} products: energy vs {nutrient_label}<br><sup>{AUTHOR}</sup>",
        opacity=0.6)
    st.plotly_chart(fig_products, use_container_width=True, key="sz_scatter")


if __name__ == "__main__":
    st.set_page_config(page_title="Processing vs Nutri-Score", layout="wide")
    csv_path = Path(__file__).with_name("food_clean.csv")
    if csv_path.exists():
        render(pd.read_csv(csv_path, low_memory=False))
    else:
        st.error(f"Dataset not found: {csv_path.name}. Place it next to this script, or import render(df) into your main app.")
