import streamlit as st
import plotly.express as px

TITLE = "Leen Mohammed (202310323)"


def render(df):
    st.subheader(f"Brand comparison - {TITLE}")

    counts = df["brands"].value_counts()
    brands = counts[(counts >= 20) & (counts.index != "Unknown")].index.tolist()
    if len(brands) < 2:
        st.info("Not enough brands with 20+ products under the current filters. Relax the sidebar filters.")
        return

    a = st.selectbox("Brand A", brands, index=0, key="ind_a")
    b = st.selectbox("Brand B", brands, index=1, key="ind_b")

    cols = ["energy-kcal_100g", "fat_100g", "sugars_100g", "proteins_100g", "salt_100g"]

    subset = df[df["brands"].isin([a, b])]
    summary = subset.groupby("brands")[cols].mean().round(1)

    long = summary.reset_index().melt(id_vars="brands", var_name="nutrient", value_name="average")
    fig = px.bar(
        long, x="nutrient", y="average", color="brands", barmode="group",
        title=f"Average nutrients per 100 g - {TITLE}",
        labels={"nutrient": "Nutrient", "average": "Average per 100 g", "brands": "Brand"},
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(summary, width="stretch")

    diff = summary.loc[a, "sugars_100g"] - summary.loc[b, "sugars_100g"]
    higher = a if diff > 0 else b
    st.write(f"**Insight:** {higher} has more sugar per 100 g (difference: {abs(diff):.1f} g).")

