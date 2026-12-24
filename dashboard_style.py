import streamlit as st

def apply_style():

    st.markdown(
        """
        <style>

        /* Main application background */
        .stApp {
            background-color: #F8FAF9;
            color: #334155;
            font-family: 'Arial', sans-serif;
        }

        /* Main page titles */
        h1 {
            color: #166534 !important;
            font-size: 32px !important;
            font-weight: 700 !important;
        }

        /* Section headings */
        h2 {
            color: #15803D !important;
            font-size: 26px !important;
            font-weight: 650 !important;
        }

        /* Subheadings */
        h3 {
            color: #0D9488 !important;
            font-size: 21px !important;
            font-weight: 600 !important;
        }

        /* Main text */
        p, li {
            font-size: 16px !important;
            line-height: 1.7 !important;
        }

        /* Captions */
        [data-testid="stCaptionContainer"] {
            color: #64748B !important;
            font-size: 13px !important;
        }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background-color: #ECFDF5;
        }

        /* Metric cards */
        [data-testid="stMetric"] {
            background-color: #FFFFFF;
            padding: 18px;
            border-radius: 12px;
            border: 1px solid #D1FAE5;
        }

        /* Metric values */
        [data-testid="stMetricValue"] {
            color: #166534;
            font-size: 27px;
            font-weight: 700;
        }

        /* Buttons */
        .stButton > button {
            background-color: #15803D;
            color: white;
            border-radius: 8px;
            border: none;
            font-weight: 600;
        }

        .stButton > button:hover {
            background-color: #166534;
            color: white;
        }

        </style>
        """,
        unsafe_allow_html=True
    )