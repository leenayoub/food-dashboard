"""Shared look for the whole app: fonts, colours, chart template."""
import copy

import plotly.express as px
import plotly.io as pio
import streamlit as st

FONT = "Arial, sans-serif"
TEXT = "#334155"
PALETTE = ["#15803D", "#0D9488", "#F59E0B", "#6366F1", "#EF4444", "#64748B", "#84CC16", "#0EA5E9"]

CSS = """
<style>
html, body, [class*="css"], .stApp { font-family: Arial, sans-serif; }
h1 { color: #166534 !important; font-size: 32px !important; font-weight: 700 !important; }
h2 { color: #15803D !important; font-size: 26px !important; font-weight: 650 !important; }
h3 { color: #0D9488 !important; font-size: 21px !important; font-weight: 600 !important; }
[data-testid="stSidebar"] { background-color: #ECFDF5; }
[data-testid="stMetric"] { background-color: #FFFFFF; padding: 16px; border-radius: 12px; border: 1px solid #D1FAE5; }
[data-testid="stMetricValue"] { color: #166534; font-size: 26px; font-weight: 700; }
[data-testid="stMetricLabel"] p { color: #475569; font-size: 14px !important; }
[data-testid="stCaptionContainer"] { color: #64748B; }
.stTabs [data-baseweb="tab"] { font-size: 15px; font-weight: 600; }
.stTabs [aria-selected="true"] { color: #15803D; }
.stButton > button, .stDownloadButton > button {
    background-color: #15803D; color: white; border-radius: 8px; border: none; font-weight: 600; }
.stButton > button:hover, .stDownloadButton > button:hover { background-color: #166534; color: white; }
</style>
"""


def apply_style():
    # One Plotly template (white background, same font and colours) for every chart
    template = copy.deepcopy(pio.templates["plotly_white"])
    template.layout.font = dict(family=FONT, size=13, color=TEXT)
    template.layout.title = dict(font=dict(family=FONT, size=18, color="#166534"))
    template.layout.paper_bgcolor = "white"
    template.layout.plot_bgcolor = "white"
    pio.templates["food"] = template
    pio.templates.default = "food"
    px.defaults.template = "food"
    px.defaults.color_discrete_sequence = PALETTE
    st.markdown(CSS, unsafe_allow_html=True)
