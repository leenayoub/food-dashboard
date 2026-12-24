
import streamlit as st
import pandas as pd
import plotly.express as px

TITLE = "Farah Omar - 202310385 | Nutritional Trade-off Explorer"


def render(df):

    # Prepare a separate copy of the shared dataset
    df = df.copy()

    numeric_cols = [
        "sugars_100g",
        "energy-kcal_100g",
        "fat_100g",
        "proteins_100g",
        "nova_group"
    ]

    st.header("Nutritional Trade-off Explorer")
    st.caption("Individual Analysis | Farah Omar | 202310385")

    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    st.title("" + TITLE)

    st.caption(
        "Individual Component | Farah Omar | Student ID: 202310385"
    )

    st.markdown(
        "Explore how sugar content relates to energy across packaged food "
        "products. Use the filters to compare countries, NOVA groups, "
        "and Nutri-Score grades."
    )

    required = [
        "sugars_100g",
        "energy-kcal_100g",
        "nutriscore_grade",
        "main_country",
        "nova_group"
    ]

    missing = [col for col in required if col not in df.columns]

    if missing:
        st.error(f"Missing required columns: {missing}")
        return

    # Interactive Filters
    st.sidebar.subheader("Farah's Interactive Filters")

    countries = sorted(
        df["main_country"].dropna().astype(str).unique().tolist()
    )

    selected_countries = st.sidebar.multiselect(
        "Country",
        options=countries,
        default=countries,
        key="farah_country"
    )

    nova_values = sorted(df["nova_group"].dropna().unique().tolist())

    selected_nova = st.sidebar.multiselect(
        "NOVA Group",
        options=nova_values,
        default=nova_values,
        format_func=lambda x: f"Group {int(x)}"
        if float(x).is_integer() else str(x),
        key="farah_nova"
    )

    grades = sorted(
        df["nutriscore_grade"].dropna().astype(str).unique().tolist()
    )

    selected_grades = st.sidebar.multiselect(
        "Nutri-Score",
        options=grades,
        default=grades,
        key="farah_grades"
    )

    sugar_data = df["sugars_100g"].dropna()

    if sugar_data.empty:
        st.warning("No valid sugar values are available.")
        return

    sugar_min = max(0.0, float(sugar_data.min()))
    sugar_max = float(sugar_data.quantile(0.99))

    if sugar_max <= sugar_min:
        sugar_max = float(sugar_data.max())

    sugar_range = st.sidebar.slider(
        "Sugar range (g per 100 g)",
        min_value=float(sugar_min),
        max_value=float(sugar_max),
        value=(float(sugar_min), float(sugar_max)),
        step=0.5,
        key="farah_sugar"
    )

    # Filter Dataset
    filtered = df[
        df["main_country"].astype(str).isin(selected_countries)
        & df["nutriscore_grade"].astype(str).isin(selected_grades)
        & df["nova_group"].isin(selected_nova)
        & df["sugars_100g"].between(
            sugar_range[0], sugar_range[1]
        )
    ].copy()

    chart_data = filtered.dropna(
        subset=[
            "sugars_100g",
            "energy-kcal_100g",
            "nutriscore_grade"
        ]
    ).copy()

    if "product_name" not in chart_data.columns:
        chart_data["product_name"] = "Unknown product"

    if "brands" not in chart_data.columns:
        chart_data["brands"] = "Unknown brand"

    # Summary Metrics
    c1, c2, c3 = st.columns(3)

    c1.metric("Filtered Products", f"{len(filtered):,}")

    c2.metric(
        "Average Sugar",
        f"{filtered['sugars_100g'].mean():.1f} g"
        if filtered["sugars_100g"].notna().any()
        else "N/A"
    )

    c3.metric(
        "Average Energy",
        f"{filtered['energy-kcal_100g'].mean():.1f} kcal"
        if filtered["energy-kcal_100g"].notna().any()
        else "N/A"
    )

    # Interactive Scatter Plot
    st.subheader("Sugar vs. Energy")

    st.write(
        "Each point represents one food product. The horizontal axis "
        "shows sugar in grams per 100 g, while the vertical axis "
        "shows energy in kcal per 100 g."
    )

    if chart_data.empty:
        st.warning(
            "No products match the selected filters. "
            "Adjust the filters in the sidebar."
        )
    else:
        fig = px.scatter(
            chart_data,
            x="sugars_100g",
            y="energy-kcal_100g",
            color="nutriscore_grade",
            hover_name="product_name",
            hover_data={
                "brands": True,
                "main_country": True,
                "nova_group": True,
                "fat_100g": ":.1f",
                "proteins_100g": ":.1f",
                "sugars_100g": ":.1f",
                "energy-kcal_100g": ":.1f"
            },
            labels={
                "sugars_100g": "Sugar (g per 100 g)",
                "energy-kcal_100g": "Energy (kcal per 100 g)",
                "nutriscore_grade": "Nutri-Score",
                "brands": "Brand",
                "main_country": "Country",
                "nova_group": "NOVA Group",
                "fat_100g": "Fat (g per 100 g)",
                "proteins_100g": "Protein (g per 100 g)"
            },
            title="Sugar Content and Energy by Nutri-Score"
        )

        fig.update_layout(
            height=570,
            legend_title_text="Nutri-Score",
            margin=dict(l=20, r=20, t=60, b=20)
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
            key="farah_scatter"
        )

    # Interactive Bar Chart
    st.subheader("Average Energy by Nutri-Score")

    grade_summary = (
        chart_data.groupby("nutriscore_grade", as_index=False)
        .agg(
            average_energy=("energy-kcal_100g", "mean"),
            product_count=("product_name", "count")
        )
        .sort_values("nutriscore_grade")
    )

    if not grade_summary.empty:
        bar = px.bar(
            grade_summary,
            x="nutriscore_grade",
            y="average_energy",
            text="average_energy",
            hover_data={
                "product_count": True,
                "average_energy": ":.1f"
            },
            labels={
                "nutriscore_grade": "Nutri-Score",
                "average_energy": "Average energy (kcal per 100 g)",
                "product_count": "Number of products"
            },
            title="Average Energy Across Nutri-Score Grades"
        )

        bar.update_traces(
            texttemplate="%{text:.1f}",
            textposition="outside"
        )

        bar.update_layout(
            height=420,
            margin=dict(l=20, r=20, t=60, b=20)
        )

        st.plotly_chart(
            bar,
            use_container_width=True,
            key="farah_bar"
        )
    else:
        st.info(
            "Not enough valid data to calculate average energy."
        )

    # Filtered Data Table
    with st.expander("View Filtered Data"):
        display_cols = [
            col for col in [
                "product_name",
                "brands",
                "main_country",
                "nutriscore_grade",
                "nova_group",
                "sugars_100g",
                "energy-kcal_100g"
            ]
            if col in filtered.columns
        ]

        st.dataframe(
            filtered[display_cols],
            use_container_width=True
        )

    st.caption(
        "Individual component developed by Farah Omar (202310385). "
        "Source: Global Food Nutrition Database / Open Food Facts."
    )
