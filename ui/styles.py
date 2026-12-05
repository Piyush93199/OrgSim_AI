"""Shared enterprise dashboard styling."""
import streamlit as st


def apply_styles():
    st.markdown("""<style>
    .stApp { background: #0b1120; color: #f8fafc; }
    [data-testid="stSidebar"] { background: #111827; border-right: 1px solid #334155; }
    [data-testid="stMetric"] { background: #1e293b; border: 1px solid #334155;
      border-bottom: 3px solid #3b82f6; border-radius: 14px; padding: 16px; }
    [data-testid="stMetricLabel"] { color: #cbd5e1; }
    .block-container { max-width: 1500px; padding-top: 1.7rem; padding-bottom: 3rem; }
    div.stButton > button[kind="primary"] { background: #2563eb; color: white; border: none; }
    div[data-testid="stExpander"] { border-color: #334155; border-radius: 12px; }
    div[data-testid="stVerticalBlockBorderWrapper"] > div { border-radius: 14px; }
    @media (max-width: 900px) {
      .block-container { padding-left: 1rem; padding-right: 1rem; }
      [data-testid="stMetric"] { padding: 10px; }
    }
    </style>""", unsafe_allow_html=True)
