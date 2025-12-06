import streamlit as st
import plotly.express as px
import pandas as pd
import numpy as np

def render_model_insights(client, bq_available):
    st.title("🧠 Model Insights")
    st.markdown("Understanding how our AI values properties.")
    
    if not bq_available:
        st.warning("BigQuery connection not available.")
        return

    # --- 0. Model Comparison ---
    st.subheader("0. Model Performance Comparison")
    st.markdown("Comparing different algorithms to select the best model.")
    
    # We evaluate the 3 main models
    models = {
        "Linear Regression": "linear_reg_price_model",
        "DNN (Deep Neural Network)": "dnn_reg_price_model",
        "Boosted Tree (Final)": "boosted_tree_price_model_v2"
    }
    
    eval_results = []
    
    # Create a placeholder for the chart
    chart_placeholder = st.empty()
    
    try:
        for model_name, model_id in models.items():
            query_eval = f"""
            SELECT 
                mean_absolute_error, 
                mean_squared_error, 
                r2_score
            FROM ML.EVALUATE(MODEL `chromatic-hue-477018-u1.housing_prices.{model_id}`)
            """
            df_eval = client.query(query_eval).to_dataframe()
            # Calculate RMSE from mean_squared_error
            df_eval['root_mean_squared_error'] = df_eval['mean_squared_error'] ** 0.5
            df_eval['Model'] = model_name
            eval_results.append(df_eval)
            
        if eval_results:
            df_comparison = pd.concat(eval_results)
            
            # Plot Comparison
            col1, col2, col3 = st.columns(3)
            
            with col1:
                fig_mae = px.bar(df_comparison, x='Model', y='mean_absolute_error', 
                                 title="MAE (Lower is better)", color='Model')
                st.plotly_chart(fig_mae, use_container_width=True)
                
            with col2:
                fig_rmse = px.bar(df_comparison, x='Model', y='root_mean_squared_error', 
                                  title="RMSE (Lower is better)", color='Model')
                st.plotly_chart(fig_rmse, use_container_width=True)
                
            with col3:
                fig_r2 = px.bar(df_comparison, x='Model', y='r2_score', 
                                title="R² Score (Higher is better)", color='Model')
                st.plotly_chart(fig_r2, use_container_width=True)
                
            st.success("✅ **Boosted Tree** was selected as the final model due to superior performance.")
            
    except Exception as e:
        st.warning(f"Could not load model evaluation metrics: {e}")

    # --- 0.5 Data Distribution ---
    st.subheader("Data Distribution (Training Context)")
    
    query_dist = """
    SELECT price, size 
    FROM `chromatic-hue-477018-u1.housing_prices.housing_idealista`
    WHERE price IS NOT NULL AND size > 0
    LIMIT 5000
    """
    try:
        df_dist = client.query(query_dist).to_dataframe()
        col1, col2 = st.columns(2)
        with col1:
            fig_price = px.histogram(df_dist, x='price', nbins=50, title="Price Distribution (Linear)", color_discrete_sequence=['green'])
            st.plotly_chart(fig_price, use_container_width=True)
        with col2:
            fig_size = px.histogram(df_dist, x='size', nbins=50, title="Size Distribution (m²)", color_discrete_sequence=['orange'])
            fig_size.update_xaxes(range=[0, 500])
            st.plotly_chart(fig_size, use_container_width=True)
    except Exception as e:
        st.error(f"Error loading distribution data: {e}")

    # --- 1. Feature Importance ---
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

    # --- 2. Residual Analysis ---
    st.subheader("2. Residual Analysis")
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

    # --- 3. Predicted vs Real Price ---
    st.subheader("3. Predicted vs Real Price")
    try:
        fig_pred = px.scatter(df_res, x='price', y='predicted_price', color='final_opportunity_score',
                              title="Predicted vs Real Price (Log Scale)",
                              log_x=True, log_y=True,
                              labels={'price': 'Actual Price (€)', 'predicted_price': 'Predicted Price (€)'})
        
        # Add identity line
        min_val = min(df_res['price'].min(), df_res['predicted_price'].min())
        max_val = max(df_res['price'].max(), df_res['predicted_price'].max())
        fig_pred.add_shape(type="line", x0=min_val, y0=min_val, x1=max_val, y1=max_val,
                           line=dict(color="Red", dash="dash"))
        
        st.plotly_chart(fig_pred, use_container_width=True)
        
    except Exception as e:
        pass
