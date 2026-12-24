# ============================================================
# 1. IMPORT LIBRARIES
# ============================================================

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


# ============================================================
# 2. COMPONENT INFORMATION
# ============================================================

TITLE = "Leen Mohammed (202310323)"

MIN_PRODUCTS = 20

NUTRIENTS = {
    "energy-kcal_100g": "Energy (kcal)",
    "fat_100g": "Fat (g)",
    "sugars_100g": "Sugars (g)",
    "proteins_100g": "Protein (g)",
    "salt_100g": "Salt (g)"
}


# ============================================================
# 3. MAIN COMPONENT
# ============================================================

def render(df):

    """
    Interactive nutritional comparison between two food brands.
    Includes grouped bar chart, radar chart, comparison table,
    and dynamic nutritional insights.
    """

    # --------------------------------------------------------
    # PAGE TITLE AND INTRODUCTION
    # --------------------------------------------------------

    st.header("Brand Nutrition Comparison")

    st.caption(
        "Individual Analysis | Leen Mohammed | 202310323"
    )

    st.markdown("""
    ### Exploring Nutritional Differences Between Food Brands

    This interactive analysis allows users to compare the
    nutritional profiles of two selected food brands.

    The comparison focuses on five nutritional components:

    - Energy (kcal)
    - Fat (g)
    - Sugars (g)
    - Protein (g)
    - Salt (g)

    Two interactive visualizations are provided:

    **1. Grouped Bar Chart:** Compares actual average nutritional
    values per 100 g.

    **2. Radar Chart:** Compares normalized nutritional profiles
    to highlight relative differences between brands.

    The analysis also includes a nutritional comparison table
    and a dynamic insight about sugar content.
    """)

    # --------------------------------------------------------
    # DATA VALIDATION
    # --------------------------------------------------------

    if not isinstance(df, pd.DataFrame):

        st.error(
            "The brand comparison requires a pandas DataFrame."
        )

        return

    required_columns = [
        "brands",
        *NUTRIENTS.keys()
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:

        st.error(
            f"Missing required columns: {missing_columns}"
        )

        return

    # --------------------------------------------------------
    # DATA PREPARATION
    # --------------------------------------------------------

    data = df[required_columns].copy()

    data["brands"] = (
        data["brands"]
        .astype("string")
        .str.strip()
    )

    data = data.dropna(subset=["brands"])

    data = data[
        ~data["brands"].str.lower().isin(
            ["unknown", "", "nan", "none"]
        )
    ]

    for nutrient in NUTRIENTS:

        data[nutrient] = pd.to_numeric(
            data[nutrient],
            errors="coerce"
        )

    # --------------------------------------------------------
    # IDENTIFY ELIGIBLE BRANDS
    # --------------------------------------------------------

    brand_counts = data["brands"].value_counts()

    brands = brand_counts[
        brand_counts >= MIN_PRODUCTS
    ].index.tolist()

    if len(brands) < 2:

        st.info(
            f"At least two brands with {MIN_PRODUCTS} or more "
            "products are required for comparison. "
            "Try adjusting the sidebar filters."
        )

        return

    # ========================================================
    # 4. INTERACTIVE BRAND SELECTION
    # ========================================================

    st.subheader("1. Select Brands")

    st.write(
        "Choose two food brands to compare their average "
        "nutritional values."
    )

    col1, col2 = st.columns(2)

    brand_a = col1.selectbox(
        "Brand A",
        options=brands,
        index=0,
        key="leen_brand_a"
    )

    brand_b = col2.selectbox(
        "Brand B",
        options=brands,
        index=1,
        key="leen_brand_b"
    )

    if brand_a == brand_b:

        st.warning(
            "Please select two different brands "
            "to perform the comparison."
        )

        return

    # --------------------------------------------------------
    # FILTER SELECTED BRANDS
    # --------------------------------------------------------

    subset = data[
        data["brands"].isin([brand_a, brand_b])
    ].copy()

    summary = (
        subset
        .groupby("brands")[list(NUTRIENTS.keys())]
        .mean()
        .reindex([brand_a, brand_b])
    )

    display_summary = (
        summary
        .rename(columns=NUTRIENTS)
        .round(1)
    )

    # ========================================================
    # 5. INTERACTIVE GROUPED BAR CHART
    # ========================================================

    st.subheader("2. Average Nutritional Values")

    st.write(
        "The grouped bar chart compares the average nutritional "
        "values of the two selected brands per 100 g of product."
    )

    chart_data = (
        summary
        .rename(columns=NUTRIENTS)
        .reset_index()
        .melt(
            id_vars="brands",
            var_name="Nutrient",
            value_name="Average"
        )
    )

    fig_bar = px.bar(
        chart_data,
        x="Nutrient",
        y="Average",
        color="brands",
        barmode="group",
        category_orders={
            "brands": [brand_a, brand_b]
        },
        title="Average Nutrition by Brand (per 100 g)",
        labels={
            "Nutrient": "Nutritional Component",
            "Average": "Average Value per 100 g",
            "brands": "Brand"
        }
    )

    fig_bar.update_layout(
        height=500,
        legend_title_text="Brand",
        xaxis_tickangle=-20,
        margin=dict(
            l=20,
            r=20,
            t=60,
            b=20
        )
    )

    st.plotly_chart(
        fig_bar,
        width="stretch",
        key="leen_brand_chart"
    )

    st.caption(
        "This chart displays the actual average nutritional "
        "values for both brands. Energy is measured in kcal, "
        "while fat, sugars, protein, and salt are measured "
        "in grams per 100 g. Compare brands within each "
        "nutrient because the measurement scales differ."
    )

    # ========================================================
    # 6. INTERACTIVE RADAR CHART
    # ========================================================

    st.subheader("3. Nutritional Profile Radar Chart")

    st.write(
        "The radar chart provides a visual comparison of the "
        "nutritional profiles of the selected brands. "
        "Values are normalized separately for each nutrient "
        "to make relative differences easier to identify."
    )

    # Calculate the maximum average for each nutrient
    # across the two selected brands.

    nutrient_max = summary.max(axis=0)

    # Exclude nutrients with no valid positive reference
    # value, because they cannot be meaningfully normalized.

    valid_nutrients = [
        nutrient
        for nutrient in NUTRIENTS
        if pd.notna(nutrient_max[nutrient])
        and nutrient_max[nutrient] > 0
    ]

    if len(valid_nutrients) < 3:

        st.info(
            "Not enough valid nutrient values are available "
            "to display the radar chart."
        )

    else:

        radar_data = summary[valid_nutrients].div(
            nutrient_max[valid_nutrients],
            axis=1
        )

        categories = [
            NUTRIENTS[nutrient]
            for nutrient in valid_nutrients
        ]

        fig_radar = go.Figure()

        colors = [
            "#038141",
            "#EE8100"
        ]

        for brand, color in zip(
            [brand_a, brand_b],
            colors
        ):

            values = radar_data.loc[brand].tolist()

            # Missing values remain missing rather than
            # being represented as zero.

            values = [
                float(value) if pd.notna(value) else None
                for value in values
            ]

            fig_radar.add_trace(
                go.Scatterpolar(
                    r=values + [values[0]],
                    theta=categories + [categories[0]],
                    fill="toself",
                    name=brand,
                    line=dict(
                        color=color,
                        width=3
                    ),
                    opacity=0.7,
                    connectgaps=False
                )
            )

        fig_radar.update_layout(
            title="Normalized Nutritional Profile by Brand",
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 1],
                    tickformat=".0%"
                )
            ),
            showlegend=True,
            height=550,
            margin=dict(
                l=40,
                r=40,
                t=70,
                b=40
            )
        )

        st.plotly_chart(
            fig_radar,
            width="stretch",
            key="leen_radar_chart"
        )

        st.caption(
            "Each nutrient is normalized relative to the "
            "higher average value of the two selected brands. "
            "A value of 100% represents the higher average "
            "for that nutrient. A larger radar area does not "
            "necessarily indicate a healthier brand. "
            "Missing values are not treated as zero."
        )

    # ========================================================
    # 7. NUTRITIONAL COMPARISON TABLE
    # ========================================================

    st.subheader("4. Nutritional Comparison Table")

    st.write(
        "The following table presents the average nutritional "
        "values for the two selected brands."
    )

    st.dataframe(
        display_summary,
        width="stretch"
    )

    st.caption(
        "All values represent averages per 100 g of product "
        "and are rounded to one decimal place."
    )

    # ========================================================
    # 8. KEY INSIGHT: SUGAR COMPARISON
    # ========================================================

    st.subheader("5. Key Insight: Sugar Content")

    sugar_a = summary.loc[
        brand_a,
        "sugars_100g"
    ]

    sugar_b = summary.loc[
        brand_b,
        "sugars_100g"
    ]

    if pd.isna(sugar_a) or pd.isna(sugar_b):

        st.info(
            "Insufficient sugar data is available "
            "to compare the selected brands."
        )

    else:

        difference = sugar_a - sugar_b

        if abs(difference) < 0.05:

            st.success(
                "Both brands have approximately the same "
                "average sugar content per 100 g."
            )

        else:

            if difference > 0:

                higher_brand = brand_a
                lower_brand = brand_b

            else:

                higher_brand = brand_b
                lower_brand = brand_a

            st.info(
                f"**{higher_brand}** has a higher average "
                f"sugar content than **{lower_brand}** "
                f"by **{abs(difference):.1f} g per 100 g**."
            )

    # ========================================================
    # 9. FINAL CAPTION
    # ========================================================

    st.divider()

    st.caption(
        "Individual component developed by "
        "Leen Mohammed (202310323). "
        "Analysis based on the shared food nutrition dataset."
    )
