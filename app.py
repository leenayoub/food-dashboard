"""Food Nutrition Explorer - Stage 2 interactive app (Streamlit + Plotly).

Dataset: Global Food Nutrition Database (10k Products), Open Food Facts snapshot
(December 2025), cleaned in Stage 1 (9,396 products x 25 columns).

Run locally:  streamlit run app.py
"""
import glob
import importlib.util
import os

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard_style import apply_style

st.set_page_config(page_title="Food Nutrition Explorer", page_icon="🥗", layout="wide")
apply_style()  # one shared look (fonts, colours, charts) for the whole app

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE, "data", "food_clean.csv")
if not os.path.exists(DATA_PATH):
    DATA_PATH = os.path.join(BASE, "food_clean.csv")

NUTRIENTS = {
    "Energy (kcal/100g)": "energy-kcal_100g",
    "Fat (g/100g)": "fat_100g",
    "Saturated fat (g/100g)": "saturated-fat_100g",
    "Carbohydrates (g/100g)": "carbohydrates_100g",
    "Sugars (g/100g)": "sugars_100g",
    "Fiber (g/100g)": "fiber_100g",
    "Proteins (g/100g)": "proteins_100g",
    "Salt (g/100g)": "salt_100g",
}
GROUPS = {
    "Nutri-Score": "nutri",
    "NOVA group": "nova",
    "Country": "country_group",
    "Product type": "product_type",
}
GRADE_ORDER = ["A", "B", "C", "D", "E", "Unknown"]
NOVA_ORDER = ["1", "2", "3", "4", "Unknown"]
GRADE_COLORS = {
    "A": "#038141", "B": "#85BB2F", "C": "#FECB02",
    "D": "#EE8100", "E": "#E63E11", "Unknown": "#9AA0A6",
}
CATEGORY_ORDERS = {"nutri": GRADE_ORDER, "nova": NOVA_ORDER}


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH)
    df["product_name"] = df["product_name"].fillna("(no name)")
    df["brands"] = df["brands"].fillna("Unknown")
    # Display versions of the categorical scores (missing -> "Unknown")
    df["nutri"] = df["nutriscore_grade"].str.upper().where(
        df["nutriscore_grade"].isin(list("abcde")), "Unknown"
    )
    df["nova"] = df["nova_group"].map(lambda v: str(int(v)) if pd.notna(v) else "Unknown")
    # Top 8 countries, everything else grouped as "Other" (same rule as Stage 1)
    top = df["main_country"].value_counts().head(8).index
    df["country_group"] = df["main_country"].where(df["main_country"].isin(top), "Other")
    df["product_type"] = df["is_beverage"].map({True: "Beverage", False: "Food"})
    return df


df_all = load_data()

st.title("🥗 Food Nutrition Explorer")
st.caption(
    "Interactive dashboard on packaged food products (Open Food Facts, Dec 2025 snapshot). "
    "Use the sidebar filters, and click bars in the country chart to cross-filter every other view."
)

# ----------------------------------------------------------------------------
# Sidebar filters
# ----------------------------------------------------------------------------
st.sidebar.header("Filters")

country_options = df_all["country_group"].value_counts().index.tolist()
countries = st.sidebar.multiselect("Country", country_options, default=country_options)
nutri_sel = st.sidebar.multiselect("Nutri-Score", GRADE_ORDER, default=GRADE_ORDER)
nova_sel = st.sidebar.multiselect("NOVA group", NOVA_ORDER, default=NOVA_ORDER)
ptype = st.sidebar.radio("Product type", ["All", "Food", "Beverage"], horizontal=True)

sug_lo, sug_hi = float(df_all["sugars_100g"].min()), float(df_all["sugars_100g"].max())
sugar_range = st.sidebar.slider("Sugars (g/100g)", sug_lo, sug_hi, (sug_lo, sug_hi))
en_lo, en_hi = float(df_all["energy-kcal_100g"].min()), float(df_all["energy-kcal_100g"].max())
energy_range = st.sidebar.slider("Energy (kcal/100g)", en_lo, en_hi, (en_lo, en_hi))
search = st.sidebar.text_input("Search product or brand")

base = df_all[
    df_all["country_group"].isin(countries)
    & df_all["nutri"].isin(nutri_sel)
    & df_all["nova"].isin(nova_sel)
]
if ptype != "All":
    base = base[base["product_type"] == ptype]
# Range sliders only exclude missing values once the user narrows the range
if (sugar_range[0], sugar_range[1]) != (sug_lo, sug_hi):
    base = base[base["sugars_100g"].between(*sugar_range)]
if (energy_range[0], energy_range[1]) != (en_lo, en_hi):
    base = base[base["energy-kcal_100g"].between(*energy_range)]
if search.strip():
    q = search.strip()
    base = base[
        base["product_name"].str.contains(q, case=False, na=False, regex=False)
        | base["brands"].str.contains(q, case=False, na=False, regex=False)
    ]

# Cross-filter: countries clicked in the Overview bar chart (selection from last run)
picked = []
state = st.session_state.get("country_chart")
if state:
    picked = [p.get("x") for p in state.get("selection", {}).get("points", []) if p.get("x")]
df = base[base["country_group"].isin(picked)] if picked else base

if picked:
    st.info(f"Cross-filter active from the chart: {', '.join(picked)} "
            "(click an empty area of the country chart to clear).")

if df.empty:
    st.warning("No products match the current filters. Relax a filter in the sidebar.")
    st.stop()

# ----------------------------------------------------------------------------
# KPIs
# ----------------------------------------------------------------------------
valid_nutri = df[df["nutri"] != "Unknown"]
valid_nova = df[df["nova"] != "Unknown"]
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Products", f"{len(df):,}")
k2.metric("Median energy", f"{df['energy-kcal_100g'].median():.0f} kcal")
k3.metric("Median sugars", f"{df['sugars_100g'].median():.1f} g")
k4.metric(
    "Nutri-Score D/E",
    f"{valid_nutri['nutri'].isin(['D', 'E']).mean() * 100:.1f}%" if len(valid_nutri) else "n/a",
)
k5.metric(
    "Ultra-processed (NOVA 4)",
    f"{(valid_nova['nova'] == '4').mean() * 100:.1f}%" if len(valid_nova) else "n/a",
)

# Individual components: any file named individual_*.py with TITLE and render(df)
individual = []
for path in sorted(glob.glob(os.path.join(BASE, "individual_*.py"))):
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        individual.append(module)
    except Exception as exc:  # keep the app alive if one member's file has a bug
        st.sidebar.error(f"Could not load {os.path.basename(path)}: {exc}")

tab_names = ["Overview", "Distributions", "Relationships", "Product explorer"]
tab_names += [
    f"👤 {getattr(m, 'TITLE', m.__name__.replace('individual_', '').title())}"
    for m in individual
]
tabs = st.tabs(tab_names)

# ----------------------------------------------------------------------------
# Tab 1: Overview (country bar = cross-filter source)
# ----------------------------------------------------------------------------
with tabs[0]:
    c1, c2 = st.columns(2)
    with c1:
        counts = base["country_group"].value_counts().reset_index()
        counts.columns = ["country", "products"]
        fig = px.bar(
            counts, x="country", y="products", color="country",
            title="Products per country (click bars to cross-filter)",
            labels={"country": "Country", "products": "Number of products"},
        )
        fig.update_layout(showlegend=False)
        fig.add_annotation(
            x=counts.iloc[0]["country"], y=counts.iloc[0]["products"],
            text="Largest group", showarrow=True, arrowhead=2, ay=-40,
        )
        st.plotly_chart(fig, key="country_chart", on_select="rerun",
                        selection_mode=("points",), width="stretch")
    with c2:
        fig = px.histogram(
            df, x="nutri", color="nova", barmode="group",
            category_orders={"nutri": GRADE_ORDER, "nova": NOVA_ORDER},
            title="Nutri-Score grade by NOVA group",
            labels={"nutri": "Nutri-Score", "count": "Number of products", "nova": "NOVA group"},
        )
        fig.update_layout(yaxis_title="Number of products")
        st.plotly_chart(fig, width="stretch")

    c3, c4 = st.columns(2)
    with c3:
        grade_share = (
            valid_nutri.groupby(["country_group", "nutri"]).size().reset_index(name="n")
        )
        grade_share["share"] = grade_share["n"] / grade_share.groupby("country_group")["n"].transform("sum") * 100
        fig = px.bar(
            grade_share, x="country_group", y="share", color="nutri",
            color_discrete_map=GRADE_COLORS, category_orders={"nutri": GRADE_ORDER},
            title="Nutri-Score mix by country (% of graded products)",
            labels={"country_group": "Country", "share": "% of products", "nutri": "Nutri-Score"},
        )
        st.plotly_chart(fig, width="stretch")
    with c4:
        lvl = df.dropna(subset=["calorie_level"])
        fig = px.sunburst(
            lvl, path=["product_type", "calorie_level"],
            title="Calorie level within foods and beverages",
        )
        st.plotly_chart(fig, width="stretch")

# ----------------------------------------------------------------------------
# Tab 2: Distributions (interactive versions of Stage 1 histogram and boxplot)
# ----------------------------------------------------------------------------
with tabs[1]:
    st.subheader("Histogram (interactive version of the Stage 1 histograms)")
    h1, h2, h3 = st.columns(3)
    nut_label = h1.selectbox("Nutrient", list(NUTRIENTS), index=4, key="hist_nut")
    bins = h2.slider("Number of bins", 10, 100, 40, key="hist_bins")
    color_label = h3.selectbox("Colour by", ["None"] + list(GROUPS), key="hist_color")
    col = NUTRIENTS[nut_label]
    hdata = df.dropna(subset=[col])
    color_col = None if color_label == "None" else GROUPS[color_label]
    fig = px.histogram(
        hdata, x=col, nbins=bins, color=color_col, marginal="box", barmode="overlay",
        opacity=0.75, category_orders=CATEGORY_ORDERS,
        color_discrete_map=GRADE_COLORS if color_col == "nutri" else None,
        title=f"Distribution of {nut_label}",
        labels={col: nut_label},
    )
    fig.update_yaxes(title_text="Number of products", row=1, col=1)
    med = hdata[col].median()
    fig.add_vline(x=med, line_dash="dash", annotation_text=f"median {med:.1f}",
                  annotation_position="top right")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Box / violin plot (interactive version of the Stage 1 boxplots)")
    b1, b2, b3 = st.columns(3)
    nut2 = b1.selectbox("Nutrient", list(NUTRIENTS), index=1, key="box_nut")
    grp_label = b2.selectbox("Group by", list(GROUPS), key="box_group")
    kind = b3.radio("Plot type", ["Box", "Violin"], horizontal=True, key="box_kind")
    col2, grp = NUTRIENTS[nut2], GROUPS[grp_label]
    bdata = df.dropna(subset=[col2])
    kwargs = dict(
        x=grp, y=col2, color=grp, category_orders=CATEGORY_ORDERS,
        color_discrete_map=GRADE_COLORS if grp == "nutri" else None,
        title=f"{nut2} by {grp_label}",
        labels={grp: grp_label, col2: nut2},
        hover_data=["product_name", "brands"],
    )
    fig = px.box(bdata, **kwargs) if kind == "Box" else px.violin(bdata, box=True, **kwargs)
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, width="stretch")

# ----------------------------------------------------------------------------
# Tab 3: Relationships (scatter + correlation heatmap)
# ----------------------------------------------------------------------------
with tabs[2]:
    st.subheader("Scatter plot (hover for product details)")
    s1, s2, s3, s4 = st.columns(4)
    x_label = s1.selectbox("X axis", list(NUTRIENTS), index=1, key="sc_x")
    y_label = s2.selectbox("Y axis", list(NUTRIENTS), index=0, key="sc_y")
    sc_color = s3.selectbox("Colour by", list(GROUPS), index=0, key="sc_color")
    log_axes = s4.checkbox("Log scale (+1)", value=False, key="sc_log")
    xc, yc = NUTRIENTS[x_label], NUTRIENTS[y_label]
    sdata = df.dropna(subset=[xc, yc]).copy()
    cc = GROUPS[sc_color]
    plot_x, plot_y = xc, yc
    if log_axes:
        sdata["_x"], sdata["_y"] = sdata[xc] + 1, sdata[yc] + 1
        plot_x, plot_y = "_x", "_y"
    fig = px.scatter(
        sdata, x=plot_x, y=plot_y, color=cc, opacity=0.6,
        category_orders=CATEGORY_ORDERS,
        color_discrete_map=GRADE_COLORS if cc == "nutri" else None,
        hover_name="product_name", hover_data={"brands": True, "country_group": True,
                                              plot_x: False, plot_y: False, xc: ":.1f", yc: ":.1f"},
        log_x=log_axes, log_y=log_axes,
        title=f"{y_label} vs {x_label}",
        labels={plot_x: x_label, plot_y: y_label, cc: sc_color},
    )
    if len(sdata) > 2:
        r = sdata[xc].corr(sdata[yc])
        fig.add_annotation(xref="paper", yref="paper", x=0.99, y=0.99, showarrow=False,
                           text=f"Pearson r = {r:.2f}", bgcolor="rgba(255,255,255,0.8)")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Correlation heatmap")
    chosen = st.multiselect("Nutrients", list(NUTRIENTS), default=list(NUTRIENTS), key="hm_nuts")
    if len(chosen) >= 2:
        corr = df[[NUTRIENTS[n] for n in chosen]].corr()
        corr.index = chosen
        corr.columns = chosen
        fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r",
                        zmin=-1, zmax=1, title="Correlation between nutrients (filtered products)")
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Select at least two nutrients.")

# ----------------------------------------------------------------------------
# Tab 4: Product explorer
# ----------------------------------------------------------------------------
with tabs[3]:
    st.subheader("Filtered products")
    cols = ["product_name", "brands", "main_country", "nutri", "nova", "energy-kcal_100g",
            "fat_100g", "sugars_100g", "proteins_100g", "salt_100g", "calorie_level"]
    table = df[cols].rename(columns={"nutri": "nutri_score", "nova": "nova_group"})
    st.dataframe(table, width="stretch", height=450)
    st.download_button("Download filtered data (CSV)", table.to_csv(index=False).encode("utf-8"),
                       file_name="filtered_products.csv", mime="text/csv")

# ----------------------------------------------------------------------------
# Individual component tabs
# ----------------------------------------------------------------------------
for tab, module in zip(tabs[4:], individual):
    with tab:
        try:
            module.render(df)
        except Exception as exc:
            st.error(f"Error in {getattr(module, 'TITLE', module.__name__)}: {exc}")

st.divider()
st.caption(
    "Team: Leen Mohammed (202310323), Farah Omar (202310385), Shahd Zughair (202211162). "
    "Data: Open Food Facts via Kaggle (kanchana1990), ODbL licence."
)
"""Food Nutrition Explorer - Stage 2 interactive app (Streamlit + Plotly).

Dataset: Global Food Nutrition Database (10k Products), Open Food Facts snapshot
(December 2025), cleaned in Stage 1 (9,396 products x 25 columns).

Run locally:  streamlit run app.py
"""
import glob
import importlib.util
import os

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard_style import apply_style

st.set_page_config(page_title="Food Nutrition Explorer", page_icon="🥗", layout="wide")
apply_style()  # one shared look (fonts, colours, charts) for the whole app

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE, "data", "food_clean.csv")
if not os.path.exists(DATA_PATH):
    DATA_PATH = os.path.join(BASE, "food_clean.csv")

NUTRIENTS = {
    "Energy (kcal/100g)": "energy-kcal_100g",
    "Fat (g/100g)": "fat_100g",
    "Saturated fat (g/100g)": "saturated-fat_100g",
    "Carbohydrates (g/100g)": "carbohydrates_100g",
    "Sugars (g/100g)": "sugars_100g",
    "Fiber (g/100g)": "fiber_100g",
    "Proteins (g/100g)": "proteins_100g",
    "Salt (g/100g)": "salt_100g",
}
GROUPS = {
    "Nutri-Score": "nutri",
    "NOVA group": "nova",
    "Country": "country_group",
    "Product type": "product_type",
}
GRADE_ORDER = ["A", "B", "C", "D", "E", "Unknown"]
NOVA_ORDER = ["1", "2", "3", "4", "Unknown"]
GRADE_COLORS = {
    "A": "#038141", "B": "#85BB2F", "C": "#FECB02",
    "D": "#EE8100", "E": "#E63E11", "Unknown": "#9AA0A6",
}
CATEGORY_ORDERS = {"nutri": GRADE_ORDER, "nova": NOVA_ORDER}


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH)
    df["product_name"] = df["product_name"].fillna("(no name)")
    df["brands"] = df["brands"].fillna("Unknown")
    # Display versions of the categorical scores (missing -> "Unknown")
    df["nutri"] = df["nutriscore_grade"].str.upper().where(
        df["nutriscore_grade"].isin(list("abcde")), "Unknown"
    )
    df["nova"] = df["nova_group"].map(lambda v: str(int(v)) if pd.notna(v) else "Unknown")
    # Top 8 countries, everything else grouped as "Other" (same rule as Stage 1)
    top = df["main_country"].value_counts().head(8).index
    df["country_group"] = df["main_country"].where(df["main_country"].isin(top), "Other")
    df["product_type"] = df["is_beverage"].map({True: "Beverage", False: "Food"})
    return df


df_all = load_data()

st.title("🥗 Food Nutrition Explorer")
st.caption(
    "Interactive dashboard on packaged food products (Open Food Facts, Dec 2025 snapshot). "
    "Use the sidebar filters, and click bars in the country chart to cross-filter every other view."
)

# ----------------------------------------------------------------------------
# Sidebar filters
# ----------------------------------------------------------------------------
st.sidebar.header("Filters")

country_options = df_all["country_group"].value_counts().index.tolist()
countries = st.sidebar.multiselect("Country", country_options, default=country_options)
nutri_sel = st.sidebar.multiselect("Nutri-Score", GRADE_ORDER, default=GRADE_ORDER)
nova_sel = st.sidebar.multiselect("NOVA group", NOVA_ORDER, default=NOVA_ORDER)
ptype = st.sidebar.radio("Product type", ["All", "Food", "Beverage"], horizontal=True)

sug_lo, sug_hi = float(df_all["sugars_100g"].min()), float(df_all["sugars_100g"].max())
sugar_range = st.sidebar.slider("Sugars (g/100g)", sug_lo, sug_hi, (sug_lo, sug_hi))
en_lo, en_hi = float(df_all["energy-kcal_100g"].min()), float(df_all["energy-kcal_100g"].max())
energy_range = st.sidebar.slider("Energy (kcal/100g)", en_lo, en_hi, (en_lo, en_hi))
search = st.sidebar.text_input("Search product or brand")

base = df_all[
    df_all["country_group"].isin(countries)
    & df_all["nutri"].isin(nutri_sel)
    & df_all["nova"].isin(nova_sel)
]
if ptype != "All":
    base = base[base["product_type"] == ptype]
# Range sliders only exclude missing values once the user narrows the range
if (sugar_range[0], sugar_range[1]) != (sug_lo, sug_hi):
    base = base[base["sugars_100g"].between(*sugar_range)]
if (energy_range[0], energy_range[1]) != (en_lo, en_hi):
    base = base[base["energy-kcal_100g"].between(*energy_range)]
if search.strip():
    q = search.strip()
    base = base[
        base["product_name"].str.contains(q, case=False, na=False, regex=False)
        | base["brands"].str.contains(q, case=False, na=False, regex=False)
    ]

# Cross-filter: countries clicked in the Overview bar chart (selection from last run)
picked = []
state = st.session_state.get("country_chart")
if state:
    picked = [p.get("x") for p in state.get("selection", {}).get("points", []) if p.get("x")]
df = base[base["country_group"].isin(picked)] if picked else base

if picked:
    st.info(f"Cross-filter active from the chart: {', '.join(picked)} "
            "(click an empty area of the country chart to clear).")

if df.empty:
    st.warning("No products match the current filters. Relax a filter in the sidebar.")
    st.stop()

# ----------------------------------------------------------------------------
# KPIs
# ----------------------------------------------------------------------------
valid_nutri = df[df["nutri"] != "Unknown"]
valid_nova = df[df["nova"] != "Unknown"]
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Products", f"{len(df):,}")
k2.metric("Median energy", f"{df['energy-kcal_100g'].median():.0f} kcal")
k3.metric("Median sugars", f"{df['sugars_100g'].median():.1f} g")
k4.metric(
    "Nutri-Score D/E",
    f"{valid_nutri['nutri'].isin(['D', 'E']).mean() * 100:.1f}%" if len(valid_nutri) else "n/a",
)
k5.metric(
    "Ultra-processed (NOVA 4)",
    f"{(valid_nova['nova'] == '4').mean() * 100:.1f}%" if len(valid_nova) else "n/a",
)

# Individual components: any file named individual_*.py with TITLE and render(df)
individual = []
for path in sorted(glob.glob(os.path.join(BASE, "individual_*.py"))):
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        individual.append(module)
    except Exception as exc:  # keep the app alive if one member's file has a bug
        st.sidebar.error(f"Could not load {os.path.basename(path)}: {exc}")

tab_names = ["Overview", "Distributions", "Relationships", "Product explorer"]
tab_names += [
    f"👤 {getattr(m, 'TITLE', m.__name__.replace('individual_', '').title())}"
    for m in individual
]
tabs = st.tabs(tab_names)

# ----------------------------------------------------------------------------
# Tab 1: Overview (country bar = cross-filter source)
# ----------------------------------------------------------------------------
with tabs[0]:
    c1, c2 = st.columns(2)
    with c1:
        counts = base["country_group"].value_counts().reset_index()
        counts.columns = ["country", "products"]
        fig = px.bar(
            counts, x="country", y="products", color="country",
            title="Products per country (click bars to cross-filter)",
            labels={"country": "Country", "products": "Number of products"},
        )
        fig.update_layout(showlegend=False)
        fig.add_annotation(
            x=counts.iloc[0]["country"], y=counts.iloc[0]["products"],
            text="Largest group", showarrow=True, arrowhead=2, ay=-40,
        )
        st.plotly_chart(fig, key="country_chart", on_select="rerun",
                        selection_mode=("points",), width="stretch")
    with c2:
        fig = px.histogram(
            df, x="nutri", color="nova", barmode="group",
            category_orders={"nutri": GRADE_ORDER, "nova": NOVA_ORDER},
            title="Nutri-Score grade by NOVA group",
            labels={"nutri": "Nutri-Score", "count": "Number of products", "nova": "NOVA group"},
        )
        fig.update_layout(yaxis_title="Number of products")
        st.plotly_chart(fig, width="stretch")

    c3, c4 = st.columns(2)
    with c3:
        grade_share = (
            valid_nutri.groupby(["country_group", "nutri"]).size().reset_index(name="n")
        )
        grade_share["share"] = grade_share["n"] / grade_share.groupby("country_group")["n"].transform("sum") * 100
        fig = px.bar(
            grade_share, x="country_group", y="share", color="nutri",
            color_discrete_map=GRADE_COLORS, category_orders={"nutri": GRADE_ORDER},
            title="Nutri-Score mix by country (% of graded products)",
            labels={"country_group": "Country", "share": "% of products", "nutri": "Nutri-Score"},
        )
        st.plotly_chart(fig, width="stretch")
    with c4:
        lvl = df.dropna(subset=["calorie_level"])
        fig = px.sunburst(
            lvl, path=["product_type", "calorie_level"],
            title="Calorie level within foods and beverages",
        )
        st.plotly_chart(fig, width="stretch")

# ----------------------------------------------------------------------------
# Tab 2: Distributions (interactive versions of Stage 1 histogram and boxplot)
# ----------------------------------------------------------------------------
with tabs[1]:
    st.subheader("Histogram (interactive version of the Stage 1 histograms)")
    h1, h2, h3 = st.columns(3)
    nut_label = h1.selectbox("Nutrient", list(NUTRIENTS), index=4, key="hist_nut")
    bins = h2.slider("Number of bins", 10, 100, 40, key="hist_bins")
    color_label = h3.selectbox("Colour by", ["None"] + list(GROUPS), key="hist_color")
    col = NUTRIENTS[nut_label]
    hdata = df.dropna(subset=[col])
    color_col = None if color_label == "None" else GROUPS[color_label]
    fig = px.histogram(
        hdata, x=col, nbins=bins, color=color_col, marginal="box", barmode="overlay",
        opacity=0.75, category_orders=CATEGORY_ORDERS,
        color_discrete_map=GRADE_COLORS if color_col == "nutri" else None,
        title=f"Distribution of {nut_label}",
        labels={col: nut_label},
    )
    fig.update_yaxes(title_text="Number of products", row=1, col=1)
    med = hdata[col].median()
    fig.add_vline(x=med, line_dash="dash", annotation_text=f"median {med:.1f}",
                  annotation_position="top right")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Box / violin plot (interactive version of the Stage 1 boxplots)")
    b1, b2, b3 = st.columns(3)
    nut2 = b1.selectbox("Nutrient", list(NUTRIENTS), index=1, key="box_nut")
    grp_label = b2.selectbox("Group by", list(GROUPS), key="box_group")
    kind = b3.radio("Plot type", ["Box", "Violin"], horizontal=True, key="box_kind")
    col2, grp = NUTRIENTS[nut2], GROUPS[grp_label]
    bdata = df.dropna(subset=[col2])
    kwargs = dict(
        x=grp, y=col2, color=grp, category_orders=CATEGORY_ORDERS,
        color_discrete_map=GRADE_COLORS if grp == "nutri" else None,
        title=f"{nut2} by {grp_label}",
        labels={grp: grp_label, col2: nut2},
        hover_data=["product_name", "brands"],
    )
    fig = px.box(bdata, **kwargs) if kind == "Box" else px.violin(bdata, box=True, **kwargs)
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, width="stretch")

# ----------------------------------------------------------------------------
# Tab 3: Relationships (scatter + correlation heatmap)
# ----------------------------------------------------------------------------
with tabs[2]:
    st.subheader("Scatter plot (hover for product details)")
    s1, s2, s3, s4 = st.columns(4)
    x_label = s1.selectbox("X axis", list(NUTRIENTS), index=1, key="sc_x")
    y_label = s2.selectbox("Y axis", list(NUTRIENTS), index=0, key="sc_y")
    sc_color = s3.selectbox("Colour by", list(GROUPS), index=0, key="sc_color")
    log_axes = s4.checkbox("Log scale (+1)", value=False, key="sc_log")
    xc, yc = NUTRIENTS[x_label], NUTRIENTS[y_label]
    sdata = df.dropna(subset=[xc, yc]).copy()
    cc = GROUPS[sc_color]
    plot_x, plot_y = xc, yc
    if log_axes:
        sdata["_x"], sdata["_y"] = sdata[xc] + 1, sdata[yc] + 1
        plot_x, plot_y = "_x", "_y"
    fig = px.scatter(
        sdata, x=plot_x, y=plot_y, color=cc, opacity=0.6,
        category_orders=CATEGORY_ORDERS,
        color_discrete_map=GRADE_COLORS if cc == "nutri" else None,
        hover_name="product_name", hover_data={"brands": True, "country_group": True,
                                              plot_x: False, plot_y: False, xc: ":.1f", yc: ":.1f"},
        log_x=log_axes, log_y=log_axes,
        title=f"{y_label} vs {x_label}",
        labels={plot_x: x_label, plot_y: y_label, cc: sc_color},
    )
    if len(sdata) > 2:
        r = sdata[xc].corr(sdata[yc])
        fig.add_annotation(xref="paper", yref="paper", x=0.99, y=0.99, showarrow=False,
                           text=f"Pearson r = {r:.2f}", bgcolor="rgba(255,255,255,0.8)")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Correlation heatmap")
    chosen = st.multiselect("Nutrients", list(NUTRIENTS), default=list(NUTRIENTS), key="hm_nuts")
    if len(chosen) >= 2:
        corr = df[[NUTRIENTS[n] for n in chosen]].corr()
        corr.index = chosen
        corr.columns = chosen
        fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r",
                        zmin=-1, zmax=1, title="Correlation between nutrients (filtered products)")
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Select at least two nutrients.")

# ----------------------------------------------------------------------------
# Tab 4: Product explorer
# ----------------------------------------------------------------------------
with tabs[3]:
    st.subheader("Filtered products")
    cols = ["product_name", "brands", "main_country", "nutri", "nova", "energy-kcal_100g",
            "fat_100g", "sugars_100g", "proteins_100g", "salt_100g", "calorie_level"]
    table = df[cols].rename(columns={"nutri": "nutri_score", "nova": "nova_group"})
    st.dataframe(table, width="stretch", height=450)
    st.download_button("Download filtered data (CSV)", table.to_csv(index=False).encode("utf-8"),
                       file_name="filtered_products.csv", mime="text/csv")

# ----------------------------------------------------------------------------
# Individual component tabs
# ----------------------------------------------------------------------------
for tab, module in zip(tabs[4:], individual):
    with tab:
        try:
            module.render(df)
        except Exception as exc:
            st.error(f"Error in {getattr(module, 'TITLE', module.__name__)}: {exc}")

st.divider()
st.caption(
    "Team: Leen Mohammed (202310323), Farah Omar (202310385), Shahd Zughair (202211162). "
    "Data: Open Food Facts via Kaggle (kanchana1990), ODbL licence."
)
