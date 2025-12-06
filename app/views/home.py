import streamlit as st

def render_home():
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
        # Updated image path
        st.image("source/house_agent_madrid.png", caption="AI Real Estate Agent")
