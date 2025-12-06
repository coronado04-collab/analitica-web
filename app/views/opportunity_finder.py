import streamlit as st
import folium
from streamlit_folium import st_folium
import pandas as pd

def render_opportunity_finder(client, bq_available):
    st.title("💎 Opportunity Finder")
    
    col1, col2 = st.columns([1, 5])
    with col1:
        st.image("source/map.png", width=130)
    with col2:
        st.markdown("### Explore the best investment opportunities in Madrid")
    
    if bq_available:
        # Load Opportunities (Winners)
        query_opp = """
        SELECT * FROM `chromatic-hue-477018-u1.housing_prices.housing_opportunities`
        ORDER BY final_opportunity_score DESC
        LIMIT 500
        """
        
        # Load Market Context (Regular properties)
        query_market = """
        SELECT price, size, latitude, longitude, district, neighborhood, propertyType, priceByArea
        FROM `chromatic-hue-477018-u1.housing_prices.housing_idealista`
        WHERE latitude IS NOT NULL AND longitude IS NOT NULL
        LIMIT 500
        """
        
        try:
            df_opp = client.query(query_opp).to_dataframe()
            df_market = client.query(query_market).to_dataframe()
            
            # Filters
            col1, col2, col3 = st.columns(3)
            with col1:
                min_score = st.slider("Min Opportunity Score (Winners)", 0, 100, 50)
            with col2:
                max_price = st.number_input("Max Price (€)", value=500000, step=10000)
            with col3:
                district_filter = st.multiselect("Filter by District", df_opp['district'].unique())
            
            # Apply filters to Opportunities
            filtered_opp = df_opp[
                (df_opp['final_opportunity_score'] >= min_score) &
                (df_opp['price'] <= max_price)
            ]
            if district_filter:
                filtered_opp = filtered_opp[filtered_opp['district'].isin(district_filter)]
                
            # Apply filters to Market (Price and District only)
            filtered_market = df_market[df_market['price'] <= max_price]
            if district_filter:
                filtered_market = filtered_market[filtered_market['district'].isin(district_filter)]
            
            st.markdown(f"### Found {len(filtered_opp)} Opportunities (and {len(filtered_market)} market properties)")
            
            # Map
            st.subheader("Interactive Map")
            
            # Center map
            center_lat = 40.4168
            center_lon = -3.7038
            if not filtered_opp.empty:
                center_lat = filtered_opp['latitude'].mean()
                center_lon = filtered_opp['longitude'].mean()
                
            m = folium.Map(location=[center_lat, center_lon], zoom_start=12)
            
            # Add Market Properties (Blue dots)
            for idx, row in filtered_market.iterrows():
                folium.CircleMarker(
                    location=[row['latitude'], row['longitude']],
                    radius=3,
                    color='blue',
                    fill=True,
                    fill_opacity=0.4,
                    popup=f"Market Property<br>{row['price']}€",
                    tooltip="Market Property"
                ).add_to(m)
            
            # Add Opportunities (Winners)
            for idx, row in filtered_opp.iterrows():
                score = row['final_opportunity_score']
                
                # Emoji based on score
                if score >= 60: score_emoji = "🔥🔥🔥"
                elif score >= 45: score_emoji = "🔥🔥"
                elif score >= 30: score_emoji = "🔥"
                else: score_emoji = "⭐"
                
                # Detailed Popup HTML
                popup_html = f"""
                <div style="font-family: Arial, sans-serif; width: 280px;">
                    <h4 style="margin-bottom: 5px; color: #2c3e50;">{score_emoji} {row['propertyType']}</h4>
                    <p style="color: #27ae60; font-weight: bold; margin: 5px 0;">Score: {score:.1f}/100</p>
                    <hr>
                    <b>Price:</b> {row['price']:,.0f} €<br>
                    <b>Predicted:</b> {row['predicted_price']:,.0f} €<br>
                    <b>Gain:</b> +{row['model_gain_pct']:.1f}%<br>
                    <hr>
                    <b>Size:</b> {row['size']} m² | <b>Rooms:</b> {row['rooms']}<br>
                    <b>District:</b> {row['district']}
                </div>
                """
                
                color = "green" if score > 70 else "orange"
                
                folium.Marker(
                    [row['latitude'], row['longitude']],
                    popup=folium.Popup(popup_html, max_width=300),
                    icon=folium.Icon(color=color, icon="star", prefix='fa'),
                    tooltip=f"Opportunity: {score:.1f}"
                ).add_to(m)
            
            st_folium(m, width=None, height=500)
            
            # Table
            st.subheader("Detailed List (Opportunities)")
            st.dataframe(filtered_opp[['district', 'neighborhood', 'price', 'predicted_price', 'size', 'final_opportunity_score']])
            
        except Exception as e:
            st.error(f"Error loading data: {e}")
    else:
        st.warning("BigQuery connection not available.")
