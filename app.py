"""Food Nutrition Explorer - Stage 2 interactive app (Streamlit + Plotly).

Dataset: Global Food Nutrition Database (10k Products), Open Food Facts snapshot
(December 2025), cleaned in Stage 1 (9,396 products x 25 columns).

Run locally: streamlit run app.py
"""

import base64
import glob
import importlib.util
import os

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard_style import apply_style


# ------------------------------------------------------------
# Page configuration
# ------------------------------------------------------------

st.set_page_config(
    page_title="Food Nutrition Explorer",
    page_icon="🥗",
    layout="wide"
)

apply_style()


def add_food_background():
    """Light repeating food pattern behind every page."""
    svg = """
    <svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'>
      <g font-size='38' opacity='0.12'>
        <text x='15' y='55'>🍎</text>
        <text x='135' y='45'>🥕</text>
        <text x='75' y='125'>🥑</text>
        <text x='185' y='140'>🍞</text>
        <text x='20' y='205'>🧀</text>
        <text x='125' y='215'>🍓</text>
      </g>
    </svg>
    """
    encoded = base64.b64encode(svg.encode("utf-8")).decode()
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-image: url("data:image/svg+xml;base64,{encoded}") !important;
            background-repeat: repeat !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


add_food_background()

BASE = os.path.dirname(os.path.abspath(__file__))

DATA_PATH = os.path.join(BASE, "data", "food_clean.csv")

if not os.path.exists(DATA_PATH):
    DATA_PATH = os.path.join(BASE, "food_clean.csv")


# ------------------------------------------------------------
# Constants
# ------------------------------------------------------------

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
    "A": "#038141",
    "B": "#85BB2F",
    "C": "#FECB02",
    "D": "#EE8100",
    "E": "#E63E11",
    "Unknown": "#9AA0A6",
}

CATEGORY_ORDERS = {
    "nutri": GRADE_ORDER,
    "nova": NOVA_ORDER
}


# ------------------------------------------------------------
# Data loading
# ------------------------------------------------------------

@st.cache_data
def load_data():

    df = pd.read_csv(DATA_PATH)

    df["product_name"] = df["product_name"].fillna("(no name)")
    df["brands"] = df["brands"].fillna("Unknown")

    df["nutri"] = df["nutriscore_grade"].str.upper().where(
        df["nutriscore_grade"].isin(list("abcde")),
        "Unknown"
    )

    df["nova"] = df["nova_group"].map(
        lambda v: str(int(v)) if pd.notna(v) else "Unknown"
    )

    top = df["main_country"].value_counts().head(8).index

    df["country_group"] = df["main_country"].where(
        df["main_country"].isin(top),
        "Other"
    )

    df["product_type"] = df["is_beverage"].map({
        True: "Beverage",
        False: "Food"
    })

    return df


df_all = load_data()


# ------------------------------------------------------------
# Dashboard introduction
# ------------------------------------------------------------

st.title("🥗 Food Nutrition Explorer")

st.markdown("""
<style>
[class*="st-key-intro_"] {
    background: #FFFFFF;
    border-radius: 14px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}
[class*="st-key-intro_"] p,
[class*="st-key-intro_"] li {
    color: #262730;
}
/* White box around every text block on every tab */
[data-testid="stMain"] [data-testid="stMarkdown"]:has(p, ul, ol) {
    background: #FFFFFF;
    border-radius: 12px;
    padding: 0.8rem 1.1rem;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}
[data-testid="stMain"] [data-testid="stMarkdown"] p,
[data-testid="stMain"] [data-testid="stMarkdown"] li {
    color: #262730;
}
/* The intro already has its own boxes */
[class*="st-key-intro_"] [data-testid="stMarkdown"] {
    background: transparent !important;
    box-shadow: none !important;
    padding: 0 !important;
}
/* Box colours: soft green for text, soft orange for headings */
[data-testid="stMain"] [data-testid="stMarkdown"]:has(p, ul, ol),
[class*="st-key-intro_"] {
    background: #F1F8F2 !important;
    border-left: 6px solid #2E7D32 !important;
}
[data-testid="stMain"] [data-testid="stHeading"] {
    background: #FFF4E5;
    border-left: 6px solid #EE8100;
    border-radius: 12px;
    padding: 0.3rem 1.1rem;
}
[class*="st-key-intro_"] [data-testid="stMarkdown"] {
    background: transparent !important;
    border-left: none !important;
}
</style>
""", unsafe_allow_html=True)

with st.container(border=True, key="intro_about"):
    st.markdown("""
### Exploring Global Food Nutrition Patterns

Welcome to the Food Nutrition Explorer, an interactive dashboard
designed to investigate the nutritional characteristics of
packaged food products.

Using data from Open Food Facts, this application allows users
to explore differences in nutritional quality, food processing
levels, calorie content, and nutrient composition across countries.

The dashboard combines interactive visualizations, filtering
controls, and linked views to support data exploration and
identify meaningful nutritional patterns.
""")

with st.container(border=True, key="intro_howto"):
    st.markdown("""
**How to use this dashboard:**

- Use the sidebar to filter products by country and nutritional characteristics.
- Explore interactive charts to compare food products.
- Click country bars in the Overview section to cross-filter other views.
- Use the Product Explorer to inspect individual products.
- Download filtered product data for further analysis.
""")


# ------------------------------------------------------------
# Sidebar filters
# ------------------------------------------------------------

st.sidebar.header("Filters")

country_options = (
    df_all["country_group"]
    .value_counts()
    .index
    .tolist()
)

countries = st.sidebar.multiselect(
    "Country",
    country_options,
    default=country_options,
    key="filter_country"
)

nutri_sel = st.sidebar.multiselect(
    "Nutri-Score",
    GRADE_ORDER,
    default=GRADE_ORDER,
    key="filter_nutri"
)

nova_sel = st.sidebar.multiselect(
    "NOVA group",
    NOVA_ORDER,
    default=NOVA_ORDER,
    key="filter_nova"
)

ptype = st.sidebar.radio(
    "Product type",
    ["All", "Food", "Beverage"],
    horizontal=True,
    key="filter_product_type"
)

sug_lo = float(df_all["sugars_100g"].min())
sug_hi = float(df_all["sugars_100g"].max())

sugar_range = st.sidebar.slider(
    "Sugars (g/100g)",
    sug_lo,
    sug_hi,
    (sug_lo, sug_hi),
    key="filter_sugar"
)

en_lo = float(df_all["energy-kcal_100g"].min())
en_hi = float(df_all["energy-kcal_100g"].max())

energy_range = st.sidebar.slider(
    "Energy (kcal/100g)",
    en_lo,
    en_hi,
    (en_lo, en_hi),
    key="filter_energy"
)

search = st.sidebar.text_input(
    "Search product or brand",
    key="filter_search"
)


# ------------------------------------------------------------
# Apply filters
# ------------------------------------------------------------

base = df_all[
    df_all["country_group"].isin(countries)
    & df_all["nutri"].isin(nutri_sel)
    & df_all["nova"].isin(nova_sel)
]

if ptype != "All":
    base = base[base["product_type"] == ptype]

if sugar_range != (sug_lo, sug_hi):
    base = base[
        base["sugars_100g"].between(*sugar_range)
    ]

if energy_range != (en_lo, en_hi):
    base = base[
        base["energy-kcal_100g"].between(*energy_range)
    ]

if search.strip():

    q = search.strip()

    base = base[
        base["product_name"].str.contains(
            q,
            case=False,
            na=False,
            regex=False
        )
        |
        base["brands"].str.contains(
            q,
            case=False,
            na=False,
            regex=False
        )
    ]


# ------------------------------------------------------------
# Cross-filtering
# ------------------------------------------------------------

picked = []

state = st.session_state.get("country_chart")

if state:

    picked = [
        p.get("x")
        for p in state.get("selection", {}).get("points", [])
        if p.get("x")
    ]

df = (
    base[base["country_group"].isin(picked)]
    if picked
    else base
)

if picked:

    st.info(
        f"Cross-filter active from the chart: {', '.join(picked)}. "
        "Click an empty area of the country chart to clear."
    )

if df.empty:

    st.warning(
        "No products match the current filters. "
        "Relax a filter in the sidebar."
    )

    st.stop()


# ------------------------------------------------------------
# KPI metrics
# ------------------------------------------------------------

valid_nutri = df[df["nutri"] != "Unknown"]

valid_nova = df[df["nova"] != "Unknown"]

k1, k2, k3, k4, k5 = st.columns(5)

k1.metric(
    "Products",
    f"{len(df):,}"
)

k2.metric(
    "Median energy",
    f"{df['energy-kcal_100g'].median():.0f} kcal"
)

k3.metric(
    "Median sugars",
    f"{df['sugars_100g'].median():.1f} g"
)

k4.metric(
    "Nutri-Score D/E",
    (
        f"{valid_nutri['nutri'].isin(['D', 'E']).mean() * 100:.1f}%"
        if len(valid_nutri)
        else "n/a"
    )
)

k5.metric(
    "Ultra-processed (NOVA 4)",
    (
        f"{(valid_nova['nova'] == '4').mean() * 100:.1f}%"
        if len(valid_nova)
        else "n/a"
    )
)


# ------------------------------------------------------------
# Individual components
# ------------------------------------------------------------

individual = []

for path in sorted(
    glob.glob(os.path.join(BASE, "individual_*.py"))
):

    spec = importlib.util.spec_from_file_location(
        os.path.basename(path)[:-3],
        path
    )

    module = importlib.util.module_from_spec(spec)

    try:

        spec.loader.exec_module(module)

        individual.append(module)

    except Exception as exc:

        st.sidebar.error(
            f"Could not load {os.path.basename(path)}: {exc}"
        )


# ------------------------------------------------------------
# Dashboard tabs
# ------------------------------------------------------------

tab_names = [
    "Overview",
    "Distributions",
    "Relationships",
    "Product explorer"
]

tab_names += [
    f"👤 {getattr(m, 'TITLE', m.__name__.replace('individual_', '').title())}"
    for m in individual
]

tabs = st.tabs(tab_names)


# ============================================================
# TAB 1: OVERVIEW
# ============================================================

with tabs[0]:
    st.markdown("## 📊 Dashboard Overview")

    st.write(
        "This section provides a comprehensive overview of the "
        "nutritional characteristics of packaged food products. "
        "The visualizations highlight product distribution across "
        "countries, nutritional quality, food processing groups, "
        "and calorie levels."
    )

    st.info(
        "Interactive tip: Click a bar in the Products per Country "
        "chart to filter the other dashboard visualizations."
    )

    c1, c2 = st.columns(2)

    # --------------------------------------------------------
    # Chart 1: Products per country
    # --------------------------------------------------------

    with c1:

        counts = (
            base["country_group"]
            .value_counts()
            .reset_index()
        )

        counts.columns = ["country", "products"]

        fig = px.bar(
            counts,
            x="country",
            y="products",
            color="country",
            title="Products per country (click bars to cross-filter)",
            labels={
                "country": "Country",
                "products": "Number of products"
            }
        )

        fig.update_layout(showlegend=False)

        if not counts.empty:

            fig.add_annotation(
                x=counts.iloc[0]["country"],
                y=counts.iloc[0]["products"],
                text="Largest group",
                showarrow=True,
                arrowhead=2,
                ay=-40
            )

        st.plotly_chart(
            fig,
            key="country_chart",
            on_select="rerun",
            selection_mode=("points",),
            width="stretch"
        )

        st.caption(
            "This chart displays the distribution of packaged food "
            "products across countries. It highlights which country "
            "groups contain the largest number of products in the "
            "dataset. The eight most represented countries are shown "
            "separately, while the remaining countries are grouped "
            "under Other. Click a bar to filter the other views."
        )

    # --------------------------------------------------------
    # Chart 2: Nutri-Score by NOVA
    # --------------------------------------------------------

    with c2:

        fig = px.histogram(
            df,
            x="nutri",
            color="nova",
            barmode="group",
            category_orders={
                "nutri": GRADE_ORDER,
                "nova": NOVA_ORDER
            },
            title="Nutri-Score grade by NOVA group",
            labels={
                "nutri": "Nutri-Score",
                "count": "Number of products",
                "nova": "NOVA group"
            }
        )

        fig.update_layout(
            yaxis_title="Number of products"
        )

        st.plotly_chart(
            fig,
            width="stretch")

        st.caption(
            "This visualization compares nutritional quality, "
            "represented by Nutri-Score grades, with food processing "
            "levels represented by NOVA groups. It helps users "
            "explore how different processing categories are "
            "distributed across nutritional grades."
        )

    c3, c4 = st.columns(2)

    # --------------------------------------------------------
    # Chart 3: Nutri-Score mix by country
    # --------------------------------------------------------

    with c3:

        grade_share = (
            valid_nutri
            .groupby(["country_group", "nutri"])
            .size()
            .reset_index(name="n")
        )

        grade_share["share"] = (
            grade_share["n"]
            /
            grade_share.groupby("country_group")["n"]
            .transform("sum")
            * 100
        )

        fig = px.bar(
            grade_share,
            x="country_group",
            y="share",
            color="nutri",
            color_discrete_map=GRADE_COLORS,
            category_orders={
                "nutri": GRADE_ORDER
            },
            title="Nutri-Score mix by country (% of graded products)",
            labels={
                "country_group": "Country",
                "share": "% of products",
                "nutri": "Nutri-Score"
            }
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        st.caption(
            "This chart presents the percentage distribution of "
            "Nutri-Score grades within each country group. "
            "It allows users to compare the nutritional quality "
            "composition of products across countries. "
            "Only products with known Nutri-Score grades "
            "are included in these percentages."
        )

    # --------------------------------------------------------
    # Chart 4: Calorie level sunburst
    # --------------------------------------------------------

    with c4:

        lvl = df.dropna(
            subset=["calorie_level"]
        )

        fig = px.sunburst(
            lvl,
            path=[
                "product_type",
                "calorie_level"
            ],
            title="Calorie level within foods and beverages"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        st.caption(
            "This interactive sunburst chart explores the "
            "distribution of calorie-level categories within "
            "food and beverage products. The hierarchical "
            "structure allows users to examine how calorie "
            "categories differ between product types."
        )


    # --------------------------------------------------------
    # Dynamic insights
    # --------------------------------------------------------

    st.markdown("### 💡 Key Insights")

    if not df.empty:

        top_country = (
            df["country_group"]
            .value_counts()
            .idxmax()
        )

        top_count = (
            df["country_group"]
            .value_counts()
            .max()
        )

        st.info(
            f"The largest country group in the current selection "
            f"is {top_country}, containing {top_count:,} products."
        )

        median_sugar = df["sugars_100g"].median()

        if pd.notna(median_sugar):

            st.info(
                f"The median sugar content of the currently "
                f"selected products is {median_sugar:.1f} g per 100 g."
            )

    st.caption(
        "Insights are calculated from the currently filtered "
        "dataset and update automatically when filters change."
    )


# ============================================================
# TAB 2: DISTRIBUTIONS
# ============================================================

with tabs[1]:
    st.markdown("## 📈 Nutrient Distributions")
    

    st.write(
        "This section investigates the distribution and variability "
        "of nutritional values across packaged food products. "
        "The interactive histogram and box/violin plots extend "
        "the static visualizations developed in Stage 1."
    )

    # --------------------------------------------------------
    # Interactive histogram
    # --------------------------------------------------------

    st.subheader(
        "Histogram (interactive version of the Stage 1 histograms)"
    )

    h1, h2, h3 = st.columns(3)

    nut_label = h1.selectbox(
        "Nutrient",
        list(NUTRIENTS),
        index=4,
        key="hist_nut"
    )

    bins = h2.slider(
        "Number of bins",
        10,
        100,
        40,
        key="hist_bins"
    )

    color_label = h3.selectbox(
        "Colour by",
        ["None"] + list(GROUPS),
        key="hist_color"
    )

    col = NUTRIENTS[nut_label]

    hdata = df.dropna(subset=[col])

    color_col = (
        None
        if color_label == "None"
        else GROUPS[color_label]
    )

    fig = px.histogram(
        hdata,
        x=col,
        nbins=bins,
        color=color_col,
        marginal="box",
        barmode="overlay",
        opacity=0.75,
        category_orders=CATEGORY_ORDERS,
        color_discrete_map=(
            GRADE_COLORS
            if color_col == "nutri"
            else None
        ),
        title=f"Distribution of {nut_label}",
        labels={
            col: nut_label
        }
    )

    fig.update_yaxes(
        title_text="Number of products",
        row=1,
        col=1
    )

    med = hdata[col].median()

    if pd.notna(med):

        fig.add_vline(
            x=med,
            line_dash="dash",
            annotation_text=f"median {med:.1f}",
            annotation_position="top right"
        )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.caption(
        "The histogram illustrates how frequently different "
        "nutrient values occur among products. Users can select "
        "a nutrient, adjust the number of bins, and apply colour "
        "grouping to explore patterns. The dashed vertical line "
        "represents the median nutrient value."
    )

    # --------------------------------------------------------
    # Box and violin plot
    # --------------------------------------------------------

    st.subheader(
        "Box / violin plot (interactive version of the Stage 1 boxplots)"
    )

    b1, b2, b3 = st.columns(3)

    nut2 = b1.selectbox(
        "Nutrient",
        list(NUTRIENTS),
        index=1,
        key="box_nut"
    )

    grp_label = b2.selectbox(
        "Group by",
        list(GROUPS),
        key="box_group"
    )

    kind = b3.radio(
        "Plot type",
        ["Box", "Violin"],
        horizontal=True,
        key="box_kind"
    )

    col2 = NUTRIENTS[nut2]

    grp = GROUPS[grp_label]

    bdata = df.dropna(
        subset=[col2]
    )

    kwargs = dict(
        x=grp,
        y=col2,
        color=grp,
        category_orders=CATEGORY_ORDERS,
        color_discrete_map=(
            GRADE_COLORS
            if grp == "nutri"
            else None
        ),
        title=f"{nut2} by {grp_label}",
        labels={
            grp: grp_label,
            col2: nut2
        },
        hover_data=[
            "product_name",
            "brands"
        ]
    )

    if kind == "Box":

        fig = px.box(
            bdata,
            **kwargs
        )

    else:

        fig = px.violin(
            bdata,
            box=True,
            **kwargs
        )

    fig.update_layout(
        showlegend=False
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.caption(
        "This visualization compares nutrient distributions "
        "across different product groups. Box plots summarize "
        "the median, spread, and potential outliers, while "
        "violin plots also illustrate the shape of the "
        "distribution. Users can switch between plot types "
        "and grouping variables to explore differences."
    )


# ============================================================
# TAB 3: RELATIONSHIPS
# ============================================================


with tabs[2]:
    st.markdown("## 🔗 Nutritional Relationships")    

    st.write(
        "This section explores relationships between nutritional "
        "variables. Interactive scatter plots and correlation "
        "analysis help users investigate how different nutrients "
        "vary together across packaged food products."
    )

    # --------------------------------------------------------
    # Scatter plot
    # --------------------------------------------------------

    st.subheader(
        "Scatter plot (hover for product details)"
    )

    s1, s2, s3, s4 = st.columns(4)

    x_label = s1.selectbox(
        "X axis",
        list(NUTRIENTS),
        index=1,
        key="sc_x"
    )

    y_label = s2.selectbox(
        "Y axis",
        list(NUTRIENTS),
        index=0,
        key="sc_y"
    )

    sc_color = s3.selectbox(
        "Colour by",
        list(GROUPS),
        index=0,
        key="sc_color"
    )

    log_axes = s4.checkbox(
        "Log scale (+1)",
        value=False,
        key="sc_log"
    )

    xc = NUTRIENTS[x_label]

    yc = NUTRIENTS[y_label]

    sdata = df.dropna(
        subset=[xc, yc]
    ).copy()

    cc = GROUPS[sc_color]

    plot_x = xc
    plot_y = yc

    if log_axes:

        sdata["_x"] = sdata[xc] + 1
        sdata["_y"] = sdata[yc] + 1

        plot_x = "_x"
        plot_y = "_y"

    hover_data = {
        "brands": True,
        "country_group": True,
        plot_x: False,
        plot_y: False
    }

    if xc not in (plot_x, plot_y):
        hover_data[xc] = ":.1f"

    if yc not in (plot_x, plot_y):
        hover_data[yc] = ":.1f"

    fig = px.scatter(
        sdata,
        x=plot_x,
        y=plot_y,
        color=cc,
        opacity=0.6,
        category_orders=CATEGORY_ORDERS,
        color_discrete_map=(
            GRADE_COLORS
            if cc == "nutri"
            else None
        ),
        hover_name="product_name",
        hover_data=hover_data,
        log_x=log_axes,
        log_y=log_axes,
        title=f"{y_label} vs {x_label}",
        labels={
            plot_x: x_label,
            plot_y: y_label,
            cc: sc_color
        }
    )

    if len(sdata) > 2:

        r = sdata[xc].corr(sdata[yc])

        if pd.notna(r):

            fig.add_annotation(
                xref="paper",
                yref="paper",
                x=0.99,
                y=0.99,
                showarrow=False,
                text=f"Pearson r = {r:.2f}",
                bgcolor="rgba(255,255,255,0.8)"
            )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.caption(
        "The scatter plot examines the relationship between "
        "two selected nutrients. Each point represents a "
        "food product. Users can choose variables, apply "
        "colour grouping, and hover over points to view "
        "product details. Pearson's correlation coefficient "
        "summarizes the strength and direction of the "
        "linear relationship when sufficient data is available."
    )

    # --------------------------------------------------------
    # Correlation heatmap
    # --------------------------------------------------------

    st.subheader(
        "Correlation heatmap"
    )

    chosen = st.multiselect(
        "Nutrients",
        list(NUTRIENTS),
        default=list(NUTRIENTS),
        key="hm_nuts"
    )

    if len(chosen) >= 2:

        corr = df[
            [NUTRIENTS[n] for n in chosen]
        ].corr()

        corr.index = chosen
        corr.columns = chosen

        fig = px.imshow(
            corr,
            text_auto=".2f",
            color_continuous_scale="RdBu_r",
            zmin=-1,
            zmax=1,
            title="Correlation between nutrients (filtered products)"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        st.caption(
            "The correlation heatmap summarizes linear "
            "relationships between selected nutrients. "
            "Values close to +1 indicate strong positive "
            "correlation, while values close to -1 indicate "
            "strong negative correlation. Values near zero "
            "suggest weak linear relationships. "
            "Correlation does not imply causation."
        )

    else:

        st.info(
            "Select at least two nutrients."
        )


# ============================================================
# TAB 4: PRODUCT EXPLORER
# ============================================================


with tabs[3]:
    st.markdown("## 🔍 Product Explorer")    

    st.write(
        "The Product Explorer allows users to examine individual "
        "food products included in the dataset. Unlike the "
        "summary visualizations, this section provides detailed "
        "product-level nutritional information."
    )

    st.markdown("### How to use the Product Explorer")

    st.markdown("""
    1. **Filter products:** Use the sidebar to select countries,
       Nutri-Score grades, NOVA groups, and product types.

    2. **Adjust nutrient ranges:** Use the sugar and energy sliders
       to narrow the results.

    3. **Search products:** Enter a product name or brand in the
       sidebar search box.

    4. **Explore product details:** Review nutritional values
       and classification information in the table.

    5. **Download results:** Export the currently filtered
       products as a CSV file.
    """)

    st.subheader("Filtered products")

    st.caption(
        "The table displays product names, brands, countries, "
        "Nutri-Score grades, NOVA processing groups, calorie "
        "levels, and nutritional values per 100 g. "
        "Missing values may appear when nutritional information "
        "is unavailable in the original dataset."
    )

    st.info(
        f"Currently displaying {len(df):,} products "
        "matching the active filters."
    )

    cols = [
        "product_name",
        "brands",
        "main_country",
        "nutri",
        "nova",
        "energy-kcal_100g",
        "fat_100g",
        "sugars_100g",
        "proteins_100g",
        "salt_100g",
        "calorie_level"
    ]

    table = df[cols].rename(
        columns={
            "nutri": "nutri_score",
            "nova": "nova_group"
        }
    )

    st.dataframe(
        table,
        width="stretch",
        height=450
    )

    st.caption(
        "Download the currently filtered product records "
        "as a CSV file for further analysis."
    )

    st.download_button(
        "Download filtered data (CSV)",
        table.to_csv(index=False).encode("utf-8"),
        file_name="filtered_products.csv",
        mime="text/csv"
    )


# ============================================================
# INDIVIDUAL COMPONENT TABS
# ============================================================

for tab, module in zip(tabs[4:], individual):

    with tab:

        try:

            module.render(df)

        except Exception as exc:

            st.error(
                f"Error in "
                f"{getattr(module, 'TITLE', module.__name__)}: {exc}"
            )


# ------------------------------------------------------------
# Footer
# ------------------------------------------------------------

st.divider()

st.caption(
    "Team: Leen Mohammed (202310323), "
    "Farah Omar (202310385), "
    "Shahd Zughair (202211162). "
    "Data: Open Food Facts via Kaggle (kanchana1990), "
    "ODbL licence."
)
