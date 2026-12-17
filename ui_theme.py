
import streamlit as st


def apply_secureland_theme():
    st.markdown("""
    <style>
    :root {
        --sl-navy: #0B1F3A;
        --sl-blue: #164E8A;
        --sl-gold: #D6A84F;
        --sl-bg: #F3F6FB;
        --sl-white: #FFFFFF;
    }

    .stApp {
        background: linear-gradient(135deg, #F3F6FB 0%, #EAF0F8 100%);
        color: #14263D;
    }

    [data-testid="stHeader"] {
        background: rgba(11, 31, 58, 0.04);
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0B1F3A, #164E8A);
    }

    [data-testid="stSidebar"] * {
        color: #FFFFFF !important;
    }

    [data-testid="stSidebar"] button {
        border: 1px solid rgba(255,255,255,0.22);
        border-radius: 10px;
    }

    h1, h2, h3 {
        color: #0B1F3A !important;
        font-weight: 750 !important;
    }

    div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #DCE5F1;
        border-top: 4px solid #D6A84F;
        border-radius: 16px;
        padding: 20px 18px;
        box-shadow: 0 5px 18px rgba(11,31,58,0.07);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }

    div[data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        box-shadow: 0 9px 25px rgba(11,31,58,0.12);
    }

    div[data-testid="stMetricLabel"] {
        color: #52657D !important;
        font-weight: 650;
    }

    div[data-testid="stMetricValue"] {
        color: #164E8A !important;
        font-weight: 800;
    }

    div[data-testid="stTabs"] button {
        font-weight: 650;
        border-radius: 10px 10px 0 0;
    }

    div[data-testid="stTabs"] button[aria-selected="true"] {
        color: #164E8A;
        border-bottom: 3px solid #D6A84F;
    }

    .stButton button,
    .stFormSubmitButton button {
        background: linear-gradient(135deg, #164E8A, #0B1F3A);
        color: white;
        border: 1px solid #164E8A;
        border-radius: 10px;
        font-weight: 700;
        padding: 0.55rem 1rem;
        transition: all 0.2s ease;
    }

    .stButton button:hover,
    .stFormSubmitButton button:hover {
        background: #D6A84F;
        color: #0B1F3A;
        border-color: #D6A84F;
    }

    div[data-testid="stDataFrame"],
    div[data-testid="stTable"] {
        background: #FFFFFF;
        border-radius: 12px;
        border: 1px solid #DCE5F1;
    }

    div[data-testid="stAlert"] {
        border-radius: 12px;
    }

    div[data-testid="stExpander"] {
        background: #FFFFFF;
        border: 1px solid #DCE5F1;
        border-radius: 12px;
    }

    input, textarea {
        border-radius: 9px !important;
    }

    footer {
        visibility: hidden;
    }
    </style>
    """, unsafe_allow_html=True)
