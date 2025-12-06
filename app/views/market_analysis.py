import streamlit as st
import plotly.express as px

def render_market_analysis(client, bq_available):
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
                
                # Add the Schweppes building image below the chart
                st.image("source/scheweps.png", width=200, caption="Madrid Iconic Architecture")
            else:
                st.warning("Please select at least one district.")
                
        except Exception as e:
            st.error(f"Error loading data: {e}")
    else:
        st.warning("BigQuery connection not available.")
