import streamlit as st
import pandas as pd
from google.cloud import bigquery
import plotly.express as px
import folium
from streamlit_folium import st_folium
import os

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

# --- HOME PAGE ---
if page == "Home":
    st.title("🏠 Madrid Housing Analytics Platform")
    st.markdown("### Advanced Real Estate Investment Analysis")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("""
        Welcome to the **Madrid Housing Analytics Platform**. This tool leverages advanced Machine Learning and Big Data to identify the best real estate investment opportunities in Madrid.
        
        **Key Features:**
        *   **📊 Market Analysis:** Historical trends and district-level insights.
        *   **🧠 Model Insights:** Transparency into our AI valuation model.
        *   **💎 Opportunity Finder:** Interactive map of underpriced properties.
        *   **🤖 AI Assistant:** Chat with our specialized agent for deep queries.
        """)
        
        st.info("Navigate using the sidebar to explore the different modules.")
        
    with col2:
        st.image("https://images.unsplash.com/photo-1558036117-15d82a90b9b1?ixlib=rb-4.0.3&auto=format&fit=crop&w=1470&q=80", caption="Madrid Skyline")

# --- MARKET ANALYSIS ---
elif page == "Market Analysis":
    st.title("📊 Market Analysis")
    
    if bq_available:
        # Load historical data
        query = """
        SELECT * FROM `chromatic-hue-477018-u1.housing_prices.housing_prices_historical`
        """
        try:
            df_hist = client.query(query).to_dataframe()
            
            st.subheader("Historical Price Trends")
            
            # Transform wide format to long format for Plotly
            # Columns are like: district, precio_m2_2007, precio_m2_2008, ...
            
            # Identify year columns
            year_cols = [col for col in df_hist.columns if 'precio_m2_' in col]
            
            # Melt the dataframe
            df_long = df_hist.melt(id_vars=['district'], value_vars=year_cols, 
                                   var_name='Year_Col', value_name='Price_m2')
            
            # Extract year from column name
            df_long['Year'] = df_long['Year_Col'].str.extract(r'(\d{4})').astype(int)
            df_long = df_long.sort_values('Year')
            
            districts = st.multiselect("Select Districts", df_long['district'].unique(), default=['Salamanca', 'Centro', 'Chamberí'])
            
            if districts:
                df_filtered = df_long[df_long['district'].isin(districts)]
                fig = px.line(df_filtered, x='Year', y='Price_m2', color='district', title="Price per m² Evolution (2007-2024)")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("Please select at least one district.")
                
        except Exception as e:
            st.error(f"Error loading data: {e}")
    else:
        st.warning("BigQuery connection not available.")

# --- MODEL INSIGHTS ---
elif page == "Model Insights":
    st.title("🧠 Model Insights")
    st.markdown("Understanding how our AI values properties.")
    
    if bq_available:
        # Load opportunities data for visualization
        query = """
        SELECT * FROM `chromatic-hue-477018-u1.housing_prices.housing_opportunities`
        """
        try:
            df_opp = client.query(query).to_dataframe()
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Feature Importance (Proxy)")
                st.markdown("Key factors influencing the Opportunity Score.")
                # Simple correlation for demo purposes as we don't have the model object here
                corr = df_opp[['final_opportunity_score', 'price', 'size', 'distance_to_center', 'amenities_score']].corr()['final_opportunity_score'].sort_values(ascending=False)
                fig_corr = px.bar(x=corr.index, y=corr.values, title="Correlation with Opportunity Score")
                st.plotly_chart(fig_corr, use_container_width=True)
                
            with col2:
                st.subheader("Predicted vs Real Price")
                fig_scatter = px.scatter(df_opp, x='price', y='predicted_price', color='final_opportunity_score', 
                                         log_x=True, log_y=True, title="Model Accuracy & Opportunities")
                st.plotly_chart(fig_scatter, use_container_width=True)
                
        except Exception as e:
            st.error(f"Error loading data: {e}")

# --- OPPORTUNITY FINDER ---
elif page == "Opportunity Finder":
    st.title("💎 Opportunity Finder")
    
    if bq_available:
        query = """
        SELECT * FROM `chromatic-hue-477018-u1.housing_prices.housing_opportunities`
        ORDER BY final_opportunity_score DESC
        LIMIT 500
        """
        try:
            df_opp = client.query(query).to_dataframe()
            
            # Filters
            col1, col2, col3 = st.columns(3)
            with col1:
                min_score = st.slider("Min Opportunity Score", 0, 100, 50)
            with col2:
                max_price = st.number_input("Max Price (€)", value=500000, step=10000)
            with col3:
                district_filter = st.multiselect("Filter by District", df_opp['district'].unique())
            
            # Apply filters
            filtered_df = df_opp[
                (df_opp['final_opportunity_score'] >= min_score) &
                (df_opp['price'] <= max_price)
            ]
            if district_filter:
                filtered_df = filtered_df[filtered_df['district'].isin(district_filter)]
            
            st.markdown(f"### Found {len(filtered_df)} Opportunities")
            
            # Map
            st.subheader("Interactive Map")
            if not filtered_df.empty:
                m = folium.Map(location=[40.4168, -3.7038], zoom_start=11)
                
                for idx, row in filtered_df.iterrows():
                    color = "green" if row['final_opportunity_score'] > 70 else "orange"
                    folium.Marker(
                        [row['latitude'], row['longitude']],
                        popup=f"<b>{row['propertyType']}</b><br>Price: {row['price']}€<br>Score: {row['final_opportunity_score']}",
                        icon=folium.Icon(color=color, icon="home")
                    ).add_to(m)
                
                st_folium(m, width=None, height=500)
            else:
                st.info("No properties match your filters.")
            
            # Table
            st.subheader("Detailed List")
            st.dataframe(filtered_df[['district', 'neighborhood', 'price', 'predicted_price', 'size', 'final_opportunity_score']])
            
        except Exception as e:
            st.error(f"Error loading data: {e}")

# --- AI ASSISTANT ---
elif page == "AI Assistant":
    st.title("🤖 AI Real Estate Agent")
    
    st.markdown("""
    ### Chat with our Expert Agent
    
    Our **ADK Agent** is trained on the latest market data and can answer complex questions like:
    *   *"Where should I invest with a budget of 200k?"*
    *   *"Explain why Barajas has a high opportunity score."*
    *   *"Find me a penthouse with a pool in a quiet neighborhood."*
    """)
    
    # Placeholder for the chatbot link
    chatbot_url = "https://data-science-ui-viviendas-442062627995.europe-southwest1.run.app/"
    
    st.markdown(f"""
    <div style="text-align: center; margin-top: 50px;">
        <a href="{chatbot_url}" target="_blank">
            <button style="background-color: #4CAF50; color: white; padding: 15px 32px; text-align: center; text-decoration: none; display: inline-block; font-size: 16px; border-radius: 8px; border: none; cursor: pointer;">
                🚀 Launch AI Agent
            </button>
        </a>
    </div>
    """, unsafe_allow_html=True)
    
    st.image("https://cdn.dribbble.com/users/722835/screenshots/4082720/bot_icon.gif", width=300)
