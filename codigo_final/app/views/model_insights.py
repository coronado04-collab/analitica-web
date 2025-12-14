import streamlit as st
import plotly.express as px
import pandas as pd
import numpy as np

def render_model_insights(client, bq_available):
    st.title("Model Insights 📊")
    st.markdown("Understanding how our AI values properties.")
    
    if not bq_available:
        st.warning("BigQuery connection not available.")
        return

    # --- 0.5 Data Distribution ---
    st.subheader("Data Distribution (Training Context)")
    
    query_dist = """
    SELECT price, size, district
    FROM `chromatic-hue-477018-u1.housing_prices.housing_joined`
    WHERE price IS NOT NULL AND size > 0
    """
    try:
        df_dist = client.query(query_dist).to_dataframe()
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Price Distribution - Filtered < 4M € (matching notebook)
            df_price_filtered = df_dist[df_dist['price'] <= 4_000_000]
            median_price = df_price_filtered['price'].median()
            mean_price = df_price_filtered['price'].mean()
            
            fig_price = px.histogram(df_price_filtered, x='price', nbins=100, 
                                     title="Distribution of Property Prices (< 4M €)",
                                     color_discrete_sequence=['green'])
            fig_price.add_vline(x=median_price, line_dash="dash", line_color="red", 
                               annotation_text=f"Median: {median_price:,.0f}€")
            fig_price.add_vline(x=mean_price, line_dash="dash", line_color="blue",
                               annotation_text=f"Mean: {mean_price:,.0f}€")
            fig_price.update_layout(xaxis_title="Price (€)", yaxis_title="Count")
            st.plotly_chart(fig_price, use_container_width=True)
            st.caption(f"Showing {len(df_price_filtered):,} properties ({len(df_price_filtered)/len(df_dist)*100:.1f}%)")
            
        with col2:
            # Size Distribution - Filtered to 99th percentile (matching notebook)
            size_99 = df_dist['size'].quantile(0.99)
            df_size_filtered = df_dist[df_dist['size'] <= size_99]
            median_size = df_dist['size'].median()
            mean_size = df_dist['size'].mean()
            
            fig_size = px.histogram(df_size_filtered, x='size', nbins=50, 
                                    title="Distribution of Property Size (m²)",
                                    color_discrete_sequence=['orange'])
            fig_size.add_vline(x=median_size, line_dash="dash", line_color="red",
                              annotation_text=f"Median: {median_size:.0f}m²")
            fig_size.add_vline(x=mean_size, line_dash="dash", line_color="blue",
                              annotation_text=f"Mean: {mean_size:.0f}m²")
            fig_size.update_layout(xaxis_title="Size (m²)", yaxis_title="Count")
            st.plotly_chart(fig_size, use_container_width=True)
            st.caption(f"99th percentile: {size_99:.0f} m²")
        
        # Price vs Size Scatter
        st.subheader("Price vs Size Correlation")
        fig_scatter = px.scatter(df_dist, x='size', y='price', color='district', opacity=0.5,
                                 title="Price vs Size (Log Scale)", log_x=True, log_y=True)
        st.plotly_chart(fig_scatter, use_container_width=True)
    except Exception as e:
        st.error(f"Error loading distribution data: {e}")

    # --- 1. Feature Importance ---
    # Usamos ML.FEATURE_IMPORTANCE de BigQuery ML para extraer los pesos del modelo Boosted Tree.
    st.subheader("1. Global Feature Importance")
    st.markdown("Which variables have the most weight in the model's decisions?")
    
    query_importance = """
    SELECT
        feature,
        importance_weight,
        importance_gain,
        importance_cover
    FROM
        ML.FEATURE_IMPORTANCE(MODEL `chromatic-hue-477018-u1.housing_prices.boosted_tree_price_model_v2`)
    ORDER BY
        importance_weight DESC
    LIMIT 15
    """
    
    try:
        df_importance = client.query(query_importance).to_dataframe()
        
        # Plotly Bar Chart for Importance
        fig_imp = px.bar(df_importance, x='importance_weight', y='feature', orientation='h',
                         title="Top 15 Features by Importance Weight",
                         labels={'importance_weight': 'Importance Weight', 'feature': 'Feature'},
                         color='importance_weight', color_continuous_scale='Viridis')
        fig_imp.update_layout(yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig_imp, use_container_width=True)
        
        with st.expander("See detailed importance metrics"):
            st.dataframe(df_importance)
            
    except Exception as e:
        st.warning(f"Could not load feature importance (Model might not be accessible): {e}")
        # Fallback to the proxy correlation if model query fails
        st.info("Showing correlation proxy instead.")
        query_proxy = "SELECT * FROM `chromatic-hue-477018-u1.housing_prices.housing_opportunities` LIMIT 1000"
        try:
            df_opp = client.query(query_proxy).to_dataframe()
            corr = df_opp[['final_opportunity_score', 'price', 'size', 'distance_to_center', 'amenities_score']].corr()['final_opportunity_score'].sort_values(ascending=False)
            fig_corr = px.bar(x=corr.index, y=corr.values, title="Correlation with Opportunity Score")
            st.plotly_chart(fig_corr, use_container_width=True)
        except:
            pass

    # --- 2. Impact of Boolean Features on Price per sqm ---
    # Análisis A/B: Precio promedio CON vs SIN cada característica (Piscina, Ascensor...)
    st.markdown("---")
    st.subheader("2. Impact of Boolean Features on Price per sqm")
    st.markdown("How do amenities like elevator, air conditioning, etc. influence the price per square meter?")
    
    query_boolean = """
    WITH boolean_features AS (
        SELECT 
            'hasLift' as feature,
            AVG(CASE WHEN hasLift = TRUE THEN priceByArea END) as avg_price_with,
            AVG(CASE WHEN hasLift = FALSE THEN priceByArea END) as avg_price_without,
            COUNT(CASE WHEN hasLift = TRUE THEN 1 END) as count_with,
            COUNT(CASE WHEN hasLift = FALSE THEN 1 END) as count_without
        FROM `chromatic-hue-477018-u1.housing_prices.housing_opportunities`
        WHERE priceByArea IS NOT NULL
        
        UNION ALL
        
        SELECT 
            'hasAire' as feature,
            AVG(CASE WHEN hasAire = TRUE THEN priceByArea END) as avg_price_with,
            AVG(CASE WHEN hasAire = FALSE THEN priceByArea END) as avg_price_without,
            COUNT(CASE WHEN hasAire = TRUE THEN 1 END) as count_with,
            COUNT(CASE WHEN hasAire = FALSE THEN 1 END) as count_without
        FROM `chromatic-hue-477018-u1.housing_prices.housing_opportunities`
        WHERE priceByArea IS NOT NULL
        
        UNION ALL
        
        SELECT 
            'hasPiscina' as feature,
            AVG(CASE WHEN hasPiscina = TRUE THEN priceByArea END) as avg_price_with,
            AVG(CASE WHEN hasPiscina = FALSE THEN priceByArea END) as avg_price_without,
            COUNT(CASE WHEN hasPiscina = TRUE THEN 1 END) as count_with,
            COUNT(CASE WHEN hasPiscina = FALSE THEN 1 END) as count_without
        FROM `chromatic-hue-477018-u1.housing_prices.housing_opportunities`
        WHERE priceByArea IS NOT NULL
        
        UNION ALL
        
        SELECT 
            'hasCalefaccion' as feature,
            AVG(CASE WHEN hasCalefaccion = TRUE THEN priceByArea END) as avg_price_with,
            AVG(CASE WHEN hasCalefaccion = FALSE THEN priceByArea END) as avg_price_without,
            COUNT(CASE WHEN hasCalefaccion = TRUE THEN 1 END) as count_with,
            COUNT(CASE WHEN hasCalefaccion = FALSE THEN 1 END) as count_without
        FROM `chromatic-hue-477018-u1.housing_prices.housing_opportunities`
        WHERE priceByArea IS NOT NULL
        
        UNION ALL
        
        SELECT 
            'exterior' as feature,
            AVG(CASE WHEN exterior = TRUE THEN priceByArea END) as avg_price_with,
            AVG(CASE WHEN exterior = FALSE THEN priceByArea END) as avg_price_without,
            COUNT(CASE WHEN exterior = TRUE THEN 1 END) as count_with,
            COUNT(CASE WHEN exterior = FALSE THEN 1 END) as count_without
        FROM `chromatic-hue-477018-u1.housing_prices.housing_opportunities`
        WHERE priceByArea IS NOT NULL
    )
    SELECT 
        feature,
        avg_price_with,
        avg_price_without,
        (avg_price_with - avg_price_without) as price_diff,
        count_with,
        count_without
    FROM boolean_features
    ORDER BY price_diff DESC
    """
    
    try:
        df_boolean = client.query(query_boolean).to_dataframe()
        
        # Create side-by-side comparison chart
        fig_boolean = px.bar(
            df_boolean, 
            x='feature', 
            y=['avg_price_with', 'avg_price_without'],
            title="Average Price per m² by Boolean Feature",
            labels={'value': 'Price per m² (€)', 'variable': 'Condition'},
            barmode='group',
            color_discrete_map={'avg_price_with': '#2ecc71', 'avg_price_without': '#e74c3c'}
        )
        fig_boolean.update_layout(legend_title_text='Condition', xaxis_title='Feature')
        st.plotly_chart(fig_boolean, use_container_width=True)
        
        # Show price difference
        fig_diff = px.bar(
            df_boolean, 
            x='feature', 
            y='price_diff',
            title="Price Impact per Feature (€/m² difference)",
            labels={'price_diff': 'Price Difference (€/m²)'},
            color='price_diff',
            color_continuous_scale='RdYlGn'
        )
        st.plotly_chart(fig_diff, use_container_width=True)
        
        with st.expander("See detailed data"):
            st.dataframe(df_boolean)
            
    except Exception as e:
        st.warning(f"Could not load boolean features impact: {e}")

    # --- 3. Model Performance Comparison (All Models) ---
    st.markdown("---")
    st.subheader("3. Model Performance Comparison")
    st.markdown("Comparing all 6 models tested during development to select the best algorithm.")
    
    # All 6 models from the notebook
    models = {
        "Boosted Tree (Initial)": "boosted_tree_price_model_v2",
        "Linear Regression": "linear_reg_price_model",
        "DNN Regression": "dnn_reg_price_model",
        "Boosted Tree (Shallow)": "boosted_tree_config_1_shallow",
        "Boosted Tree (Deep)": "boosted_tree_config_2_deep",
        "Boosted Tree (Regularized)": "boosted_tree_config_3_regularized"
    }
    
    # Feature engineering query (must match notebook exactly for consistent evaluation)
    MADRID_CENTER_LAT = 40.4168
    MADRID_CENTER_LON = -3.7038
    
    base_features_query = f"""
        SELECT
            price,
            size,
            rooms,
            bathrooms,
            propertyType,
            exterior,
            hasLift,
            floor,
            district,
            neighborhood,
            municipality,
            latitude,
            longitude,
            COALESCE(parkingSpace_hasParkingSpace, FALSE) AS hasParkingSpace,
            COALESCE(hasPiscina, FALSE) AS hasPiscina,
            COALESCE(hasCalefaccion, FALSE) AS hasCalefaccion,
            COALESCE(hasAire, FALSE) AS hasAire,
            COALESCE(Ocupada, FALSE) AS Ocupada,
            COALESCE(NudaPropiedad, FALSE) AS NudaPropiedad,
            SQRT(POW(latitude - {MADRID_CENTER_LAT}, 2) + POW(longitude - {MADRID_CENTER_LON}, 2)) AS distance_to_center,
            SAFE_DIVIDE(rooms, size) * 100 AS rooms_per_100sqm,
            SAFE_DIVIDE(bathrooms, size) * 100 AS bathrooms_per_100sqm,
            POW(size, 2) / 10000 AS size_squared,
            SAFE_DIVIDE(rooms, NULLIF(bathrooms, 0)) AS rooms_bathrooms_ratio,
            size * SQRT(POW(latitude - {MADRID_CENTER_LAT}, 2) + POW(longitude - {MADRID_CENTER_LON}, 2)) AS size_distance_interaction,
            (CASE WHEN exterior = TRUE THEN 1 ELSE 0 END +
             CASE WHEN hasLift = TRUE THEN 1 ELSE 0 END +
             CASE WHEN parkingSpace_hasParkingSpace = TRUE THEN 1 ELSE 0 END +
             CASE WHEN hasPiscina = TRUE THEN 1 ELSE 0 END +
             CASE WHEN hasCalefaccion = TRUE THEN 1 ELSE 0 END +
             CASE WHEN hasAire = TRUE THEN 1 ELSE 0 END) AS amenities_score
        FROM
            `chromatic-hue-477018-u1.housing_prices.housing_joined`
        WHERE
            price IS NOT NULL 
            AND size IS NOT NULL 
            AND size > 0
            AND latitude IS NOT NULL 
            AND longitude IS NOT NULL
    """
    
    eval_results = []
    
    try:
        for model_name, model_id in models.items():
            # Evaluate with feature-engineered data (matching notebook)
            query_eval = f"""
            SELECT 
                mean_absolute_error, 
                mean_squared_error, 
                r2_score
            FROM ML.EVALUATE(MODEL `chromatic-hue-477018-u1.housing_prices.{model_id}`,
            ({base_features_query}))
            """
            try:
                df_eval = client.query(query_eval).to_dataframe()
                # Calculate RMSE from mean_squared_error
                df_eval['root_mean_squared_error'] = df_eval['mean_squared_error'] ** 0.5
                df_eval['Model'] = model_name
                eval_results.append(df_eval)
            except Exception as e:
                st.info(f"Model {model_name} not available (possibly deleted or not yet trained)")
            
        if eval_results:
            df_comparison = pd.concat(eval_results)
            
            # Custom colors for the 6 models
            colors = ['#3498db', '#e74c3c', '#2ecc71', '#f39c12', '#9b59b6', '#34495e']
            
            # Plot Comparison
            col1, col2, col3 = st.columns(3)
            
            with col1:
                fig_mae = px.bar(df_comparison, x='Model', y='mean_absolute_error', 
                                 title="MAE (€)<br><sub>Lower is better</sub>", 
                                 color='Model',
                                 color_discrete_sequence=colors)
                fig_mae.update_xaxes(tickangle=45)
                st.plotly_chart(fig_mae, use_container_width=True)
                
            with col2:
                fig_rmse = px.bar(df_comparison, x='Model', y='root_mean_squared_error', 
                                  title="RMSE (€)<br><sub>Lower is better</sub>",
                                  color='Model',
                                  color_discrete_sequence=colors)
                fig_rmse.update_xaxes(tickangle=45)
                st.plotly_chart(fig_rmse, use_container_width=True)
                
            with col3:
                fig_r2 = px.bar(df_comparison, x='Model', y='r2_score', 
                                title="R² Score<br><sub>Higher is better, max=1</sub>",
                                color='Model',
                                color_discrete_sequence=colors)
                fig_r2.update_xaxes(tickangle=45)
                fig_r2.update_yaxes(range=[0, 1])
                st.plotly_chart(fig_r2, use_container_width=True)
                
            st.success("✅ **Boosted Tree (Deep)** was selected as the final model due to superior performance across all metrics.")
            
    except Exception as e:
        st.warning(f"Could not load model evaluation metrics: {e}")

    # --- 4. Residual Analysis ---
    st.markdown("---")
    st.subheader("4. Residual Analysis")
    st.markdown("Analyzing where the model makes errors (Residual = Predicted - Actual).")
    
    query_residuals = """
    SELECT 
        price, 
        predicted_price, 
        (predicted_price - price) as residual,
        final_opportunity_score,
        district
    FROM `chromatic-hue-477018-u1.housing_prices.housing_opportunities`
    """
    
    try:
        df_res = client.query(query_residuals).to_dataframe()
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Histogram of Residuals
            fig_hist = px.histogram(df_res, x='residual', nbins=50, 
                                    title="Distribution of Residuals",
                                    color_discrete_sequence=['#9b59b6'])
            fig_hist.add_vline(x=0, line_dash="dash", line_color="red", annotation_text="Zero Error")
            st.plotly_chart(fig_hist, use_container_width=True)
            
        with col2:
            # Residuals vs Actual Price
            fig_scatter = px.scatter(df_res, x='price', y='residual', 
                                     color='final_opportunity_score',
                                     title="Residuals vs Actual Price",
                                     log_x=True,
                                     labels={'price': 'Actual Price (€)', 'residual': 'Residual (€)'})
            fig_scatter.add_hline(y=0, line_dash="dash", line_color="red")
            st.plotly_chart(fig_scatter, use_container_width=True)
            
        st.markdown("""
        *   **Positive Residuals:** The model predicts a higher price than the actual listing (Potential Opportunity).
        *   **Negative Residuals:** The model predicts a lower price (Overpriced).
        *   **Centered at 0:** Indicates the model is generally unbiased.
        """)

    except Exception as e:
        st.error(f"Error loading residual data: {e}")


    # --- 5. Explainability Analysis for Top Opportunities ---
    # Explicamos por qué el modelo predijo un score alto para una oportunidad específica.
    st.markdown("---")
    st.subheader("5. Explainability Analysis for Top 4 Opportunities")
    st.markdown("Understanding **why** the model predicts higher prices for specific properties using feature attributions.")
    
    query_explain = """
    WITH top_opportunities AS (
        SELECT price, size, latitude, longitude, 
               final_opportunity_score, predicted_price, model_gain, model_gain_pct,
               propertyType, district, neighborhood, rooms, bathrooms, floor
        FROM `chromatic-hue-477018-u1.housing_prices.housing_opportunities`
        ORDER BY final_opportunity_score DESC
        LIMIT 4
    )
    SELECT *
    FROM ML.EXPLAIN_PREDICT(
        MODEL `chromatic-hue-477018-u1.housing_prices.boosted_tree_price_model_v2`,
        (SELECT 
            h.price, h.size, h.rooms, h.bathrooms, h.propertyType, 
            h.exterior, h.hasLift, h.floor, h.district, h.neighborhood, 
            h.municipality, h.latitude, h.longitude, h.priceByArea,
            COALESCE(h.parkingSpace_hasParkingSpace, FALSE) AS hasParkingSpace,
            COALESCE(h.hasPiscina, FALSE) AS hasPiscina,
            COALESCE(h.hasCalefaccion, FALSE) AS hasCalefaccion,
            COALESCE(h.hasAire, FALSE) AS hasAire,
            COALESCE(h.Ocupada, FALSE) AS Ocupada,
            COALESCE(h.NudaPropiedad, FALSE) AS NudaPropiedad,
            -- Feature engineering (must match model training)
            SQRT(POW(h.latitude - 40.4168, 2) + POW(h.longitude - (-3.7038), 2)) AS distance_to_center,
            SAFE_DIVIDE(h.rooms, h.size) * 100 AS rooms_per_100sqm,
            SAFE_DIVIDE(h.bathrooms, h.size) * 100 AS bathrooms_per_100sqm,
            SAFE_DIVIDE(h.rooms, NULLIF(h.bathrooms, 0)) AS rooms_bathrooms_ratio,
            POW(h.size, 2) / 10000 AS size_squared,
            h.size * SQRT(POW(h.latitude - 40.4168, 2) + POW(h.longitude - (-3.7038), 2)) AS size_distance_interaction,
            (CASE WHEN h.exterior = TRUE THEN 1 ELSE 0 END +
             CASE WHEN h.hasLift = TRUE THEN 1 ELSE 0 END +
             CASE WHEN h.parkingSpace_hasParkingSpace = TRUE THEN 1 ELSE 0 END +
             CASE WHEN h.hasPiscina = TRUE THEN 1 ELSE 0 END +
             CASE WHEN h.hasCalefaccion = TRUE THEN 1 ELSE 0 END +
             CASE WHEN h.hasAire = TRUE THEN 1 ELSE 0 END) AS amenities_score,
            t.final_opportunity_score, t.predicted_price, t.model_gain, t.model_gain_pct
         FROM `chromatic-hue-477018-u1.housing_prices.housing_joined` h
         INNER JOIN top_opportunities t
         ON h.price = t.price 
         AND h.size = t.size 
         AND h.latitude = t.latitude 
         AND h.longitude = t.longitude
         WHERE h.price IS NOT NULL 
           AND h.size IS NOT NULL 
           AND h.size > 0
           AND h.latitude IS NOT NULL 
           AND h.longitude IS NOT NULL
        )
    )
    """
    
    try:
        df_explain = client.query(query_explain).to_dataframe()
        
        # Display each opportunity with its feature attributions
        for idx, row in df_explain.iterrows():
            with st.expander(f"🏆 Opportunity #{idx+1}: {row['district']} - {row['neighborhood']} | Score: {row['final_opportunity_score']:.1f}", expanded=(idx==0)):
                col1, col2 = st.columns([1, 2])
                
                with col1:
                    st.markdown(f"""
                    **Property Details:**
                    - **Price:** {row['price']:,.0f} €
                    - **Predicted:** {row['predicted_price']:,.0f} €
                    - **Gain:** +{row['model_gain']:,.0f} € ({row['model_gain_pct']:+.1f}%)
                    - **Size:** {row['size']} m²
                    - **Rooms:** {row['rooms']}
                    - **Type:** {row['propertyType']}
                    """)
                
                with col2:
                    # ML.EXPLAIN_PREDICT returns top_feature_attributions as a STRUCT
                    if 'top_feature_attributions' in df_explain.columns:
                        attributions_data = row['top_feature_attributions']
                        
                        # Handle different possible data types
                        try:
                            # Extract features and attributions
                            features = []
                            attributions = []
                            
                            # Check if data exists
                            # For numpy arrays, we can't use pd.notna() or boolean checks directly
                            # Instead, check for None first, then try to iterate
                            if attributions_data is None:
                                pass  # Will show "No attribution data" below
                            else:
                                # Try to iterate - works for list, numpy array, pandas Series
                                try:
                                    # Convert to list first to avoid numpy array boolean ambiguity
                                    items_to_process = list(attributions_data) if hasattr(attributions_data, '__iter__') else [attributions_data]
                                    
                                    for item in items_to_process:
                                        # Check if it's a dict-like object
                                        if isinstance(item, dict):
                                            if 'feature' in item and 'attribution' in item:
                                                features.append(item['feature'])
                                                attributions.append(item['attribution'])
                                        # Check if it has feature/attribution attributes
                                        elif hasattr(item, 'feature') and hasattr(item, 'attribution'):
                                            features.append(item.feature)
                                            attributions.append(item.attribution)
                                        # Check if it's a tuple/list with 2 elements
                                        elif hasattr(item, '__len__') and len(item) == 2:
                                            features.append(item[0])
                                            attributions.append(item[1])
                                            
                                except (TypeError, KeyError, AttributeError, IndexError) as e:
                                    st.warning(f"Could not parse attribution item: {e}")
                                    pass  # Will show "No attribution data" below
                            
                            # If we successfully extracted features and attributions
                            if features and attributions:
                                df_attr = pd.DataFrame({
                                    'Feature': features,
                                    'Attribution': attributions
                                }).sort_values('Attribution', ascending=True)
                                
                                # Plot feature attributions
                                fig_attr = px.bar(
                                    df_attr, 
                                    x='Attribution', 
                                    y='Feature', 
                                    orientation='h',
                                    title=f"Feature Attributions (Impact on Price)",
                                    labels={'Attribution': 'Impact on Price (€)'},
                                    color='Attribution',
                                    color_continuous_scale='RdYlGn'
                                )
                                fig_attr.add_vline(x=0, line_dash="dash", line_color="black")
                                fig_attr.update_layout(height=400, yaxis={'categoryorder':'total ascending'})
                                st.plotly_chart(fig_attr, use_container_width=True)
                                
                                st.caption("🟢 Positive bars: Features increasing predicted price | 🔴 Negative bars: Features decreasing predicted price")
                            else:
                                st.info("No attribution data available for this property.")
                                
                        except Exception as e:
                            st.error(f"Error parsing attributions: {e}")
                            # Debug information
                            import traceback
                            st.code(traceback.format_exc())
                            st.info(f"Attribution data type: {type(attributions_data)}")
                            if hasattr(attributions_data, 'shape'):
                                st.info(f"Shape: {attributions_data.shape}")
                            if hasattr(attributions_data, '__len__'):
                                st.info(f"Length: {len(attributions_data)}")
                    else:
                        st.warning("Feature attribution column (top_feature_attributions) not found in ML.EXPLAIN_PREDICT results.")
        
    except Exception as e:
        st.warning(f"Could not load explainability data: {e}")
        st.info("💡 ML.EXPLAIN_PREDICT provides individual feature attributions showing which characteristics drive the model's price prediction for each property.")

