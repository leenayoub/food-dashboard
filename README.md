# Food Nutrition Explorer (Stage 2)

Interactive Streamlit + Plotly app on the cleaned Open Food Facts data (9,396 products).

## Run locally
    pip install -r requirements.txt
    streamlit run app.py

## Deploy (Streamlit Community Cloud)
1. Push this folder to a public GitHub repository (app.py, requirements.txt, data/food_clean.csv).
2. Go to https://share.streamlit.io, sign in with GitHub, click "Create app".
3. Choose the repository, branch and main file `app.py`, then Deploy.
4. https://food-dashboard-khyot9c5y4kbpwntcbovqr.streamlit.app/ < linkk of our streamlit

## Structure
- `app.py` team app (filters, cross-filtering, histogram, box/violin, scatter, heatmap, explorer)
- `individual_<name>.py` one file per student with their own extra view
- `data/food_clean.csv` cleaned data from Stage 1

Data: Open Food Facts via Kaggle (kanchana1990), ODbL licence.
