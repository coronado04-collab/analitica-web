import streamlit as st

def render_ai_assistant():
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
