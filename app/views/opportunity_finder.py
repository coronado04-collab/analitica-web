import streamlit as st
import folium
from streamlit_folium import st_folium

def render_opportunity_finder(client, bq_available):
    st.title("💎 Opportunity Finder")
    
    col1, col2 = st.columns([1, 5])
    with col1:
        st.image("source/map.png", width=100)
    with col2:
        st.markdown("### Explore the best investment opportunities in Madrid")
    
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
    else:
        st.warning("BigQuery connection not available.")
