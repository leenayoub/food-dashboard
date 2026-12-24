"""Individual component - Leen Mohammed (202310323).

The main app loads every file named individual_*.py automatically.
Each file must define TITLE (tab name) and render(df), where df is the
currently filtered DataFrame. Replace the body of render() with YOUR OWN
extra interactive view (one chart title must show your name and ID).
Teammates: copy this file to individual_<yourname>.py and change TITLE.
"""
import streamlit as st

TITLE = "Leen Mohammed (202310323)"


def render(df):
    st.subheader(f"Individual component - {TITLE}")
    st.info("TODO: build your extra interactive view here (see the comments at the top of this file).")
