"""
Individual Streamlit Component
Brand Nutrition Comparison

Student: Leen Mohammed
Student ID: 202310323

This component allows users to compare the average nutritional
values of two food brands using interactive visualizations.

Integration:
    import individual_leen
    individual_leen.render(df)
"""

# ============================================================
# 1. IMPORT LIBRARIES
# ============================================================

import streamlit as st
import pandas as pd
import plotly.express as px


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
    Display an interactive nutritional comparison between
    two food brands using the shared dataset.
    """

    # --------------------------------------------------------
    # PAGE TITLE AND INTRODUCTION
    # --------------------------------------------------------

    st.header("Brand Nutrition Comparison")
    st.caption("Individual Analysis | Leen Mohammed | 202310323")

    st.markdown(
        """
        Explore and compare the nutritional profiles of
        different food brands.

        This interactive analysis allows users to select
        two brands and compare their average energy,
        fat, sugar, protein, and salt content per 100 g.

        The goal is to highlight nutritional differences
        between brands and support better understanding
        of packaged food products.
        """
    )

    # --------------------------------------------------------
    # DATA VALIDATION
    # --------------------------------------------------------

    # Check whether the input is a valid DataFrame.

    if not isinstance(df, pd.DataFrame):

        st.error(
            "The brand comparison requires a pandas DataFrame."
        )

        return

    # Define the required columns.

    required_columns = [
        "brands",
        *NUTRIENTS.keys()
    ]

    # Identify missing columns.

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

    # Create a copy to avoid modifying the shared dataset.

    data = df[required_columns].copy()

    # Standardize brand names.

    data["brands"] = (
        data["brands"]
        .astype("string")
        .str.strip()
    )

    # Remove missing and unknown brand names.

    data = data.dropna(subset=["brands"])

    data = data[
        ~data["brands"].str.lower().isin(
            ["unknown", "", "nan", "none"]
        )
    ]

    # Convert nutritional columns to numeric values.

    for nutrient in NUTRIENTS:

        data[nutrient] = pd.to_numeric(
            data[nutrient],
            errors="coerce"
        )

    # --------------------------------------------------------
    # IDENTIFY ELIGIBLE BRANDS
    # --------------------------------------------------------

    # Count the number of products for each brand.

    brand_counts = data["brands"].value_counts()

    # Include only brands with at least 20 products.

    brands = brand_counts[
        brand_counts >= MIN_PRODUCTS
    ].index.tolist()

    # Ensure that at least two brands are available.

    if len(brands) < 2:

        st.info(
            "At least two brands with 20 or more products "
            "are required for comparison. "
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

    # Select the first brand.

    brand_a = col1.selectbox(
        "Brand A",
        options=brands,
        index=0,
        key="leen_brand_a"
    )

    # Select the second brand.

    brand_b = col2.selectbox(
        "Brand B",
        options=brands,
        index=1,
        key="leen_brand_b"
    )

    # Prevent comparison of the same brand.

    if brand_a == brand_b:

        st.warning(
            "Please select two different brands "
            "to perform the comparison."
        )

        return

    # --------------------------------------------------------
    # FILTER SELECTED BRANDS
    # --------------------------------------------------------

    # Keep only products belonging to the selected brands.

    subset = data[
        data["brands"].isin([brand_a, brand_b])
    ].copy()

    # Calculate average nutritional values for each brand.

    summary = (
        subset
        .groupby("brands")[list(NUTRIENTS.keys())]
        .mean()
        .reindex([brand_a, brand_b])
    )

    # Create a formatted summary for display.

    display_summary = (
        summary
        .rename(columns=NUTRIENTS)
        .round(1)
    )

    # ========================================================
    # 5. NUTRITIONAL COMPARISON CHART
    # ========================================================

    st.subheader("2. Average Nutritional Values")

    st.caption(
        "The chart compares average nutritional values "
        "per 100 g of product. Energy is measured in kcal, "
        "while fat, sugars, protein, and salt are measured "
        "in grams."
    )

    # Reshape the summary into long format for Plotly.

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

    # Create an interactive grouped bar chart.

    fig = px.bar(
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

    # Improve chart appearance.

    fig.update_layout(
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

    # Display the interactive chart.

    st.plotly_chart(
        fig,
        use_container_width=True,
        key="leen_brand_chart"
    )

    st.caption(
        "Note: Nutrients have different measurement scales. "
        "Compare brands within the same nutrient rather "
        "than comparing bar heights across different nutrients."
    )

    # ========================================================
    # 6. NUTRITIONAL SUMMARY TABLE
    # ========================================================

    st.subheader("3. Nutritional Comparison Table")

    st.write(
        "The following table presents the average "
        "nutritional values for the two selected brands."
    )

    # Display the calculated averages.

    st.dataframe(
        display_summary,
        use_container_width=True
    )

    st.caption(
        "All values represent averages per 100 g "
        "of product and are rounded to one decimal place."
    )

    # ========================================================
    # 7. KEY INSIGHT: SUGAR COMPARISON
    # ========================================================

    st.subheader("4. Key Insight: Sugar Content")

    # Extract average sugar values for both brands.

    sugar_a = summary.loc[
        brand_a,
        "sugars_100g"
    ]

    sugar_b = summary.loc[
        brand_b,
        "sugars_100g"
    ]

    # Check whether sugar data is available.

    if pd.isna(sugar_a) or pd.isna(sugar_b):

        st.info(
            "Insufficient sugar data is available "
            "to compare the selected brands."
        )

    else:

        # Calculate the difference in average sugar content.

        difference = sugar_a - sugar_b

        # Handle approximately equal sugar values.

        if abs(difference) < 0.05:

            st.success(
                "Both brands have approximately the same "
                "average sugar content per 100 g."
            )

        else:

            # Identify the brand with higher sugar content.

            if difference > 0:

                higher_brand = brand_a
                lower_brand = brand_b

            else:

                higher_brand = brand_b
                lower_brand = brand_a

            # Display the comparison insight.

            st.info(
                f"**{higher_brand}** has a higher average "
                f"sugar content than **{lower_brand}** "
                f"by **{abs(difference):.1f} g per 100 g**."
            )

    # ========================================================
    # 8. FINAL CAPTION
    # ========================================================

    st.divider()

    st.caption(
        "Individual component developed by "
        "Leen Mohammed (202310323). "
        "Analysis based on the shared food nutrition dataset."
    )
