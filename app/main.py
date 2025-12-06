import streamlit as st
from google.cloud import bigquery
import os

# Import views
from views.home import render_home
from views.market_analysis import render_market_analysis
from views.model_insights import render_model_insights
from views.opportunity_finder import render_opportunity_finder
from views.ai_assistant import render_ai_assistant

# Page configuration
st.set_page_config(
    page_title="Madrid Housing Analytics",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for modern styling
st.markdown("""
<style>
    .main {
        background-color: #f8f9fa;
    }
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
        background-color: #4CAF50;
        color: white;
    }
    h1, h2, h3 {
        color: #2c3e50;
    }
    .metric-card {
        background-color: white;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# BigQuery Client Setup
@st.cache_resource
def get_client():
    # Check if running locally with key file
    key_path = "../data/chromatic-hue-477018-u1-32f382cf2eac.json"
    if os.path.exists(key_path):
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = key_path
    return bigquery.Client(project="chromatic-hue-477018-u1")

try:
    client = get_client()
    bq_available = True
except Exception as e:
    st.error(f"Could not connect to BigQuery: {e}")
    bq_available = False

# Sidebar Navigation
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", ["Home", "Market Analysis", "Model Insights", "Opportunity Finder", "AI Assistant"])

st.sidebar.markdown("---")
st.sidebar.info("Group 2 - Final Proyect Web Analytics - 2025")

# --- ROUTING ---
if page == "Home":
    render_home()
elif page == "Market Analysis":
    render_market_analysis(client, bq_available)
elif page == "Model Insights":
    render_model_insights(client, bq_available)
elif page == "Opportunity Finder":
    render_opportunity_finder(client, bq_available)
elif page == "AI Assistant":
    render_ai_assistant()
