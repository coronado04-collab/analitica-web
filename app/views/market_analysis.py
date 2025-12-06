import streamlit as st
import plotly.express as px
import pandas as pd

def render_market_analysis(client, bq_available):
    st.title("📊 Market Analysis")
    
    if bq_available:
        # --- 1. Historical Trends ---
        st.subheader("1. Historical Price Trends (INE)")
        query_hist = """
        SELECT * FROM `chromatic-hue-477018-u1.housing_prices.housing_prices_historical`
        """
        try:
            df_hist = client.query(query_hist).to_dataframe()
            
            # Transform wide format to long format for Plotly
            year_cols = [col for col in df_hist.columns if 'precio_m2_' in col]
            df_long = df_hist.melt(id_vars=['district'], value_vars=year_cols, 
                                   var_name='Year_Col', value_name='Price_m2')
            df_long['Year'] = df_long['Year_Col'].str.extract(r'(\d{4})').astype(int)
            df_long = df_long.sort_values('Year')
            
            # Add filter options
            col_filter1, col_filter2 = st.columns(2)
            
            with col_filter1:
                filter_type = st.radio(
                    "Select View:",
                    ["Custom Selection", "Top 5 Most Expensive (2024)", "Top 5 Most Affordable (2024)"],
                    horizontal=False
                )
            
            with col_filter2:
                if filter_type == "Custom Selection":
                    districts = st.multiselect("Select Districts", df_long['district'].unique(), 
                                              default=['Salamanca', 'Centro', 'Chamberí'])
                elif filter_type == "Top 5 Most Expensive (2024)":
                    top5 = df_hist.nlargest(5, 'precio_m2_2024')['district'].tolist()
                    districts = top5
                    st.info(f"Showing: {', '.join(districts)}")
                else:  # Top 5 Most Affordable
                    bottom5 = df_hist.nsmallest(5, 'precio_m2_2024')['district'].tolist()
                    districts = bottom5
                    st.info(f"Showing: {', '.join(districts)}")
            
            if districts:
                df_filtered = df_long[df_long['district'].isin(districts)]
                fig = px.line(df_filtered, x='Year', y='Price_m2', color='district', title="Price per m² Evolution (2007-2024)")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("Please select at least one district.")
                
        except Exception as e:
            st.error(f"Error loading historical data: {e}")

        # --- 2. Current Market Distribution ---
        st.markdown("---")
        st.subheader("2. Current Market Distribution")
        
        # Load a sample of current data for distributions
        query_dist = """
        SELECT price, size, district, neighborhood, priceByArea 
        FROM `chromatic-hue-477018-u1.housing_prices.housing_idealista`
        WHERE price IS NOT NULL AND size > 0
        LIMIT 5000
        """
        try:
            df_dist = client.query(query_dist).to_dataframe()
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Price Distribution
                fig_price = px.histogram(df_dist, x='price', nbins=50, title="Price Distribution (Linear)",
                                         color_discrete_sequence=['green'])
                st.plotly_chart(fig_price, use_container_width=True)
                
            with col2:
                # Size Distribution
                fig_size = px.histogram(df_dist, x='size', nbins=50, title="Size Distribution (m²)",
                                        color_discrete_sequence=['orange'])
                fig_size.update_xaxes(range=[0, 500]) # Limit to avoid outliers
                st.plotly_chart(fig_size, use_container_width=True)
            
            # Price vs Size
            st.subheader("Price vs Size Correlation")
            fig_scatter = px.scatter(df_dist, x='size', y='price', color='district', opacity=0.5,
                                     title="Price vs Size (Log Scale)", log_x=True, log_y=True)
            st.plotly_chart(fig_scatter, use_container_width=True)
            
        except Exception as e:
            st.error(f"Error loading distribution data: {e}")

        # --- 3. Neighborhood Analysis ---
        st.markdown("---")
        st.subheader("3. Neighborhood Analysis")
        
        query_neigh = """
        SELECT 
            neighborhood, 
            district,
            AVG(priceByArea) as avg_price_sqm,
            COUNT(*) as count
        FROM `chromatic-hue-477018-u1.housing_prices.housing_idealista`
        GROUP BY neighborhood, district
        HAVING count > 10
        ORDER BY avg_price_sqm DESC
        """
        try:
            df_neigh = client.query(query_neigh).to_dataframe()
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Top 15 Expensive
                top_exp = df_neigh.head(15)
                fig_exp = px.bar(top_exp, x='avg_price_sqm', y='neighborhood', orientation='h',
                                 title="Top 15 Most Expensive Neighborhoods (€/m²)",
                                 color='avg_price_sqm', color_continuous_scale='Reds')
                fig_exp.update_layout(yaxis={'categoryorder':'total ascending'})
                st.plotly_chart(fig_exp, use_container_width=True)
                
            with col2:
                # Top 15 Affordable
                top_cheap = df_neigh.tail(15)
                fig_cheap = px.bar(top_cheap, x='avg_price_sqm', y='neighborhood', orientation='h',
                                   title="Top 15 Most Affordable Neighborhoods (€/m²)",
                                   color='avg_price_sqm', color_continuous_scale='Greens_r')
                fig_cheap.update_layout(yaxis={'categoryorder':'total descending'})
                st.plotly_chart(fig_cheap, use_container_width=True)
                
        except Exception as e:
            st.error(f"Error loading neighborhood data: {e}")

        # --- 4. Growth Analysis (INE Data) ---
        st.markdown("---")
        st.subheader("4. Growth Analysis (2007-2024)")
        
        try:
            # Check if growth columns exist
            if 'tasa_crecimiento_2007_2024_%' in df_hist.columns and 'crecimiento_2024_vs_2023_%' in df_hist.columns:
                # Sort by accumulated growth
                df_sorted = df_hist.sort_values('tasa_crecimiento_2007_2024_%')
                
                # Create figure for growth comparison
                fig_growth = px.bar(
                    df_sorted,
                    y='district',
                    x=['tasa_crecimiento_2007_2024_%', 'crecimiento_2024_vs_2023_%'],
                    orientation='h',
                    title='District Ranking: Accumulated Growth vs Last Year',
                    labels={'value': 'Growth (%)', 'district': 'District'},
                    barmode='group',
                    color_discrete_sequence=['skyblue', 'orange']
                )
                fig_growth.update_layout(
                    legend_title_text='Growth Period',
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=1.02,
                        xanchor="right",
                        x=1
                    )
                )
                st.plotly_chart(fig_growth, use_container_width=True)
                
            else:
                st.warning("Growth rate columns not found in historical data.")
                
        except Exception as e:
            st.error(f"Error loading growth data: {e}")

        # --- 5. Heatmap (INE Data) ---
        st.markdown("---")
        st.subheader("5. Price Heatmap by District and Year")
        
        try:
            # Prepare data for heatmap
            year_cols = [col for col in df_hist.columns if 'precio_m2_' in col]
            df_heatmap = df_hist[['district'] + year_cols].set_index('district')
            
            # Extract years from column names
            years = [col.split('_')[-1] for col in year_cols]
            df_heatmap.columns = years
            
            # Create heatmap using plotly
            fig_heatmap = px.imshow(
                df_heatmap,
                labels=dict(x="Year", y="District", color="€/m²"),
                x=years,
                y=df_heatmap.index,
                color_continuous_scale='RdYlGn_r',
                aspect="auto",
                title="Heatmap: Housing Prices by District and Year"
            )
            fig_heatmap.update_xaxes(side="bottom")
            fig_heatmap.update_layout(height=700)
            st.plotly_chart(fig_heatmap, use_container_width=True)
            
        except Exception as e:
            st.error(f"Error creating heatmap: {e}")

    else:
        st.warning("BigQuery connection not available.")
