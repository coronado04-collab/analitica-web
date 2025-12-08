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
        
    # Explanation of opportunity scoring
    with st.expander("📊 How is the Opportunity Score calculated?"):
        st.markdown("""
        **Opportunity Score (0-100)** combines multiple investment factors:
        
        - **40% - Model Gain:** Properties where ML model predicts higher value than list price
        - **30% - Below Market:** Price per m² is lower than neighborhood average
        - **20% - Affordability:** Budget-friendly properties (<€300k, 2BR+, >50m²)
        - **10% - Amenities:** Quality features (elevator, parking, exterior, pool, heating, AC)
        
        **Base filters applied:**
        - ✅ `Predicted Price > List Price` (model sees upside potential)
        - ✅ No legal issues (occupied properties or bare ownership restrictions excluded)
        
        **Dataset breakdown:**
        - **18,480 total properties** in Madrid
        - **5,765 opportunities identified** (31% - meet base criteria)
        - **916 high-quality opportunities** (5% - score ≥ 50)
        
        💡 *Adjust the "Min Opportunity Score" slider below to explore different quality thresholds.*
        """)
    
    if bq_available:
        # Load ALL Opportunities (Winners)
        query_opp = """
        SELECT * FROM `chromatic-hue-477018-u1.housing_prices.housing_opportunities`
        ORDER BY final_opportunity_score DESC
        """
        
        # Load ALL Market Context (Regular properties) - FULL DATASET
        query_market = """
        SELECT price, size, latitude, longitude, district, neighborhood, propertyType, priceByArea
        FROM `chromatic-hue-477018-u1.housing_prices.housing_idealista`
        WHERE latitude IS NOT NULL AND longitude IS NOT NULL
        """
        
        try:
            df_opp = client.query(query_opp).to_dataframe()
            df_market = client.query(query_market).to_dataframe()
            
            # Filters
            col1, col2, col3, col4, col5 = st.columns(5)
            with col1:
                min_score = st.slider("Min Opportunity Score (Winners)", 0, 100, 50)
            with col2:
                max_price = st.number_input("Max Price (€)", value=500000, step=10000)
            with col3:
                district_filter = st.multiselect("Filter by District", df_opp['district'].unique())
            with col4:
                show_market = st.checkbox("Show Market Properties", value=False)
            with col5:
                max_market_points = st.slider("Market Points to Show", 0, min(len(df_market), 5000), 200, step=100, disabled=not show_market)
            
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
            
            st.markdown(f"### Found {len(filtered_opp)} Opportunities | {len(filtered_market)} Market Properties")
            
            # Map
            st.subheader("Interactive Map")
            
            # Center map
            center_lat = 40.4168
            center_lon = -3.7038
            if not filtered_opp.empty:
                center_lat = filtered_opp['latitude'].mean()
                center_lon = filtered_opp['longitude'].mean()
                
            m = folium.Map(location=[center_lat, center_lon], zoom_start=12)
            
            # Add Market Properties (Blue dots) - ONLY IF CHECKBOX IS ENABLED
            if show_market and max_market_points > 0:
                # Sample the filtered market data
                market_sample = filtered_market.sample(n=min(max_market_points, len(filtered_market)), random_state=42)
                st.info(f"Rendering {len(market_sample)} market properties (out of {len(filtered_market)} total)...")
                for idx, row in market_sample.iterrows():
                    folium.CircleMarker(
                        location=[row['latitude'], row['longitude']],
                        radius=3,
                        color='blue',
                        fill=True,
                        fill_opacity=0.3,
                        popup=f"Market Property<br>{row['price']:,.0f}€",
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
                property_url = row.get('url', '')
                url_html = f'<a href="{property_url}" target="_blank" style="display: inline-block; margin-top: 8px; padding: 6px 12px; background-color: #3498db; color: white; text-decoration: none; border-radius: 4px; font-size: 11px;">🔗 View Listing</a>' if property_url else ''
                
                popup_html = f"""
                <div style="font-family: Arial, sans-serif; width: 320px;">
                    <h4 style="margin-bottom: 5px; color: #2c3e50;">{score_emoji} {row['propertyType']}</h4>
                    <p style="color: #27ae60; font-weight: bold; font-size: 14px; margin: 5px 0;">
                        Opportunity Score: {score:.1f}/100
                    </p>
                    <hr style="margin: 5px 0;">
                    <table style="width: 100%; font-size: 12px;">
                        <tr><td><b>💰 List Price:</b></td><td>{row['price']:,.0f} €</td></tr>
                        <tr><td><b>🤖 Predicted Price:</b></td><td>{row['predicted_price']:,.0f} €</td></tr>
                        <tr style="color: #27ae60;"><td><b>📈 Potential Gain:</b></td><td><b>+{row['model_gain']:,.0f} € ({row['model_gain_pct']:+.1f}%)</b></td></tr>
                    </table>
                    <hr style="margin: 5px 0;">
                    <table style="width: 100%; font-size: 12px;">
                        <tr><td><b>📏 Size:</b></td><td>{row['size']} m²</td></tr>
                        <tr><td><b>🛏️ Rooms:</b></td><td>{row['rooms']}</td></tr>
                        <tr><td><b>🛁 Bathrooms:</b></td><td>{row['bathrooms']}</td></tr>
                        <tr><td><b>🏢 Floor:</b></td><td>{row['floor']}</td></tr>
                        <tr><td><b>🛗 Lift:</b></td><td>{'Yes' if row['hasLift'] else 'No'}</td></tr>
                        <tr><td><b>🌳 Exterior:</b></td><td>{'Yes' if row['exterior'] else 'No'}</td></tr>
                    </table>
                    <hr style="margin: 5px 0;">
                    <p style="font-size: 11px; color: #7f8c8d;">
                        <b>District:</b> {row['district']}<br>
                        <b>Neighborhood:</b> {row['neighborhood']}<br>
                        <b>Market Price/sqm:</b> {row['avg_price_per_sqm_neighborhood']:,.0f}€ | 
                        <b>This property:</b> {row['priceByArea']:,.0f}€ 
                        ({row['below_market_pct']:+.1f}% vs market)
                    </p>
                    {url_html}
                </div>
                """
                
                color = "green" if score > 70 else "orange"
                
                folium.Marker(
                    [row['latitude'], row['longitude']],
                    popup=folium.Popup(popup_html, max_width=350),
                    icon=folium.Icon(color=color, icon="star", prefix='fa'),
                    tooltip=f"Opportunity: {score:.1f}"
                ).add_to(m)
            
            st_folium(m, width=None, height=600)
            
            # Table
            st.subheader("Detailed List (Opportunities)")
            st.dataframe(filtered_opp[['district', 'neighborhood', 'price', 'predicted_price', 'size', 'final_opportunity_score']])
            
        except Exception as e:
            st.error(f"Error loading data: {e}")
    else:
        st.warning("BigQuery connection not available.")
