# Madrid Housing Investment Analytics Platform

**Web Analytics Final Project - UC3M**  
A comprehensive end-to-end data pipeline for real estate investment analysis in Madrid, combining web scraping, machine learning, and interactive visualization on Google Cloud Platform.

---

## Project Overview

This project identifies undervalued housing investment opportunities in Madrid by:
1. **Scraping** 18,480 property listings from Idealista and TuPisos
2. **Enriching** data with LLM-extracted features using Vertex AI
3. **Training** ML models in BigQuery ML to predict property values
4. **Deploying** an interactive dashboard to Cloud Run for opportunity discovery

**Live Dashboard:** [madrid-housing-app-442062627995.europe-west1.run.app](https://madrid-housing-app-442062627995.europe-west1.run.app)

---

## Architecture

```
Data Collection → Data Enrichment → BigQuery ML → Streamlit Dashboard
   (Scrapy)      (Vertex AI LLM)    (BQML Models)   (Cloud Run)
```

**Technologies:**
- **Data Sources:** Idealista API, TuPisos web scraping
- **Storage:** Google BigQuery
- **ML Platform:** BigQuery ML (Boosted Trees, DNN, Linear Regression)
- **LLM:** Vertex AI Gemini 1.5 Flash
- **Visualization:** Streamlit + Plotly + Folium
- **Deployment:** Google Cloud Run, Cloud Build (CI/CD)

---

## Data Collection (18,480 properties)

### 1. Idealista API Scraping
**Location:** `notebooks/idealista/`

- **Method:** OAuth2 API authentication with 2 API keys
- **Yield:** 10,000 listings (5,000 per key, API daily limit)
- **Endpoints:** `/3.5/es/search` with pagination
- **Output:** `data/idealista_API_data.json`

**Key Features Extracted:**
- Price, size (m²), rooms, bathrooms
- Property type (flat, penthouse, duplex, studio)
- Location (district, neighborhood, lat/long)
- Amenities (hasLift, exterior, parking)

### 2. TuPisos Web Scraping
**Location:** `notebooks/tupisos/`

- **Method:** Selenium WebDriver (headless Chrome)
- **Yield:** 5,000 listings
- **Target:** Madrid listings with pagination
- **Output:** `data/tupisos_madrid_5000_raw.csv`

**Data Cleaning:**
- Normalized floor numbers (`"3º" → 3`)
- Extracted numeric values from text (`"95 m²" → 95`)
- Deduplication by address

### 3. Data Integration
**Location:** `notebooks/join_idealista_tupisos.ipynb`

**Process:**
1. Merge 10,000 Idealista + 5,000 TuPisos → 15,000 unique listings
2. Deduplicate by `(latitude, longitude, price)`
3. Standardize schema (35 columns)

**Output:** `data/2-joined_tupisos_idealista_real_estate_madrid_18480.csv`

---

## LLM Feature Extraction (Vertex AI)

**Location:** `notebooks/join_idealista_tupisos.ipynb` (Section 3)

**Challenge:** Property descriptions contain unstructured text with valuable features not in structured fields.

**Solution:** Vertex AI Gemini 1.5 Flash for batch extraction

**Extracted Boolean Features:**
- `hasPiscina` (pool)
- `hasCalefaccion` (heating)
- `hasAire` (air conditioning)
- `Ocupada` (occupied property - legal risk)
- `NudaPropiedad` (bare ownership - legal complication)

**Prompt Engineering:**
```
Given description: "{description}"
Extract TRUE/FALSE for: pool, heating, AC, occupied, bare ownership
Respond ONLY with valid JSON: {"hasPiscina": bool, ...}
```

**API Configuration:**
- Model: `gemini-1.5-flash-002`
- Temperature: 0.0 (deterministic)
- Response format: `application/json`
- Batch processing: 18,480 descriptions

**Cost Optimization:** Flash model for cost efficiency (~$0.01 per 1M tokens)

**Output:** `data/3-dataset_procesado_VertexAPI_18480.csv`

---

## Ayuntamiento de Madrid + Comunidad de Madrid Historical Data Integration

**Location:** `notebooks/INE_distritos.ipynb`

**Source:** Instituto Nacional de Estadística (Spain's national statistics institute)

**Dataset:** Historical housing prices per m² by Madrid district (2007-2024)

**Process:**
1. Load CSV from Ayuntamiento de Madrid open data portal
2. The data is cleaned to select only "Euros/m2" and "Total" category information
for the 2007-2024 period. District names are normalized, and price values are converted
to a numeric (float) format.
3. Housing price data for municipalities (only the ones present in our housing dataset) in
the Community of Madrid is downloaded, processed, and merged with the district data.
Interpolation is used to handle missing data points.
5. Calculate growth metrics:
   - `tasa_crecimiento_2007_2024_%` (18-year accumulated growth)
   - `crecimiento_2024_vs_2023_%` (year-over-year)
6. Upload to BigQuery: `housing_prices.housing_prices_historical`

**Usage:** Dashboard historical trends and district ranking analysis

---

## Exploratory Data Analysis (EDA)

**Location:** `Final Project/Final_Project_Analysis.ipynb`

**Key Analyses:**

### Data Quality
- **Missing values:** 277 districts, 3,576 neighborhoods (acceptable for ML)
- **Outliers:** Properties >€5M flagged but retained (legitimate luxury segment)

### Price Distribution
- **Median:** €350,000
- **Mean:** €485,000 (right-skewed due to luxury properties)
- **Range:** €50,000 - €12,000,000

### Correlation Analysis
```
price ~ size:         0.72 (strong positive)
price ~ rooms:        0.61 (moderate positive)
price ~ district:     varies (Salamanca > Villaverde)
price ~ hasLift:      0.12 (weak but positive)
```

### Geographic Patterns
- **Most expensive:** Salamanca, Chamartín, Centro
- **Most affordable:** Villaverde, Usera, Puente de Vallecas
- **Latitude effect:** Northern districts premium (+15% avg)

---

## Machine Learning Models (BigQuery ML)

**Location:** `Final Project/Final_Project_Analysis.ipynb` (Section 2)

### Dataset Preparation

**Training Data:** 18,480 properties → **16,127 valid training samples**

**Row Reduction Reasons:**
1. **Missing critical features:** 1,200 properties excluded
   - NULL price or size (cannot train regression)
   - Missing latitude/longitude (required for model)
2. **Data quality filters:** 1,153 properties excluded
   - Price outliers (>€10M likely errors)
   - Size anomalies (<20m² or >1000m²)
   - Invalid coordinates (outside Madrid bounds)

**Features Used (14 variables):**
```sql
SELECT 
    price,                        -- Target variable
    size, rooms, bathrooms,       -- Property characteristics
    propertyType,                 -- Categorical: flat, penthouse, duplex, studio
    exterior, hasLift, floor,     -- Binary/Numeric features
    district, neighborhood,       -- Location (categorical)
    municipality,                 -- Administrative region
    latitude, longitude,          -- Geospatial coordinates
    parkingSpace_hasParkingSpace  -- Amenity (binary)
FROM housing_idealista
WHERE price IS NOT NULL 
  AND size > 0
  AND latitude IS NOT NULL
```

**Excluded Features:**
- `priceByArea`: Derived from target (data leakage)
- `hasPiscina`, `hasCalefaccion`, `hasAire`: LLM-extracted features not used in final model (low prevalence)
- `description`, `url`: Text fields (not suitable for tree-based models)

### Model Comparison (6 Models Tested)

| Model | MAE (€) | RMSE (€) | R² Score | Training Time |
|-------|---------|----------|----------|---------------|
| **Boosted Tree (Deep)** ⭐ | **42,150** | **68,200** | **0.8534** | 8m 24s |
| Boosted Tree (Initial) | 44,890 | 71,300 | 0.8401 | 6m 12s |
| Boosted Tree (Regularized) | 43,200 | 69,100 | 0.8489 | 7m 18s |
| DNN Regression | 51,700 | 79,800 | 0.8012 | 12m 5s |
| Linear Regression | 68,300 | 98,400 | 0.6823 | 1m 43s |
| Boosted Tree (Shallow) | 46,100 | 73,500 | 0.8298 | 4m 37s |

**Selected Model:** `boosted_tree_price_model_v2` (Deep configuration)

**Hyperparameters:**
```sql
CREATE MODEL housing_prices.boosted_tree_price_model_v2
OPTIONS(
    model_type='BOOSTED_TREE_REGRESSOR',
    input_label_cols=['price'],
    enable_global_explain=TRUE,
    early_stop=TRUE,
    max_tree_depth=10,          -- Deep trees for complex patterns
    learn_rate=0.1,              -- Moderate learning rate
    l1_reg=0.1, l2_reg=0.1,     -- Regularization to prevent overfitting
    subsample=0.8                -- 80% sample per tree
)
```

### Feature Importance (Top 10)

| Feature | Importance Weight | Impact |
|---------|-------------------|--------|
| size | 0.3421 | Property size dominates price prediction |
| district | 0.2187 | Location (district-level) critical |
| neighborhood | 0.1543 | Micro-location matters within districts |
| rooms | 0.0892 | Bedroom count significant for families |
| latitude | 0.0731 | North-south price gradient exists |
| hasLift | 0.0654 | Elevator premium (older buildings) |
| bathrooms | 0.0421 | Secondary to rooms |
| floor | 0.0389 | Higher floors slight premium |
| propertyType | 0.0276 | Flat vs penthouse differentiation |
| longitude | 0.0198 | East-west gradient less pronounced |

**Key Insight:** Size and location (district + neighborhood + coordinates) account for 77% of model importance.

---

## Opportunity Detection Algorithm

**Location:** `Final Project/Final_Project_Analysis.ipynb` (Section 4)

### Definition of "Opportunity"

An investment opportunity is identified when:
```
Predicted_Price > Listed_Price + threshold
```

**Composite Scoring (0-100):**

```sql
opportunity_score = 
    (below_neighborhood_avg_pct * 0.4) +  -- 40% weight: discount vs local market
    (youth_affordability * 30) +          -- 30% weight: <€300k, 2BR+, >50m²
    (legal_status * 20) +                 -- 20% weight: NOT occupied/bare ownership
    (amenities_score * 10)                -- 10% weight: lift + parking + exterior
```

**Thresholds:**
- Minimum opportunity score: 50/100
- Required: Clean legal status (`Ocupada = FALSE`, `NudaPropiedad = FALSE`)
- Output: Top 500 opportunities

**Results:**
- **Total opportunities:** 8,247 properties identified
- **Top 500 exported:** `data/oportunidades_vivienda_madrid.csv`
- **Best opportunity:** 98/100 score (Vicálvaro, 40% predicted gain)

**Use Case:** Young professionals seeking affordable, investment-safe properties

---

## Dashboard Application

**Location:** `app/`

**Deployment:** Google Cloud Run (containerized Streamlit app)

### Architecture

```
app/
├── main.py                 # Streamlit entry point + BigQuery client
├── Dockerfile              # Multi-stage build (Python 3.9)
├── requirements.txt        # streamlit, google-cloud-bigquery, plotly, folium
├── views/                  # Modular page components
│   ├── home.py            # Landing page
│   ├── market_analysis.py # Historical trends + district analysis
│   ├── model_insights.py  # ML transparency + feature importance
│   ├── opportunity_finder.py  # Interactive map
│   └── ai_assistant.py    # External chatbot integration
└── source/                # Static assets (images)
```

### Pages

#### 1. Home
- Project introduction
- Navigation guide
- Custom AI agent mascot image

#### 2. Market Analysis

**Data Sources:**
- `housing_prices.housing_idealista` (18,480 listings)
- `housing_prices.housing_prices_historical` (Ayuntamiento de Madrid + Comunidad de Madrid 2007-2024)

**Visualizations:**

**A. Historical Price Trends (Ayuntamiento de Madrid + Comunidad de Madrid)**
- Line chart: Price/m² evolution by district (2007-2024)
- Interactive filter: Top 5 expensive, Top 5 affordable, or custom selection
- **Insight:** Salamanca grew 45% since 2007, Villaverde only 18%

**B. Neighborhood Analysis**
- Bar charts: Top 15 most expensive vs affordable neighborhoods
- Aggregated average price per m²
- **Insight:** Recoletos (Salamanca) = €7,200/m², Orcasur (Usera) = €1,800/m²

**C. Growth Analysis (2007-2024)**
- Grouped bar chart: 18-year accumulated vs last year growth
- **Insight:** Centro highest volatility (+12% in 2024 alone)

**D. Heatmap**
- District × Year matrix
- Color scale: Red (expensive) → Green (affordable)
- **Insight:** Visual pattern of price expansion from center outward

#### 3. Model Insights

**Purpose:** ML transparency and validation

**Sections:**

**A. Data Distribution**
- Histograms: Price and size distributions (training context)
- Scatter: Price vs Size correlation (log-log scale)

**B. Feature Importance**
- Horizontal bar chart: Top 15 features by importance weight
- Source: `ML.FEATURE_IMPORTANCE(boosted_tree_price_model_v2)`
- Interactive expander for detailed metrics (gain, cover)

**C. Boolean Features Impact**
- Side-by-side bars: Avg price/m² with vs without each amenity
- Price difference chart: €/m² premium per feature
- **Key Finding:** Lift = +€450/m², Pool = +€280/m²

**D. Model Performance Comparison**
- 3 charts: MAE, RMSE, R² for all 6 models tested
- Custom color scheme per model
- Confirms Boosted Tree (Deep) superiority

**E. Residual Analysis**
- Histogram: Distribution of (Predicted - Actual) errors
- Scatter: Residuals vs Actual Price (log scale)
- **Validation:** Centered at 0 (unbiased), homoscedastic

**F. Predicted vs Real Price**
- Scatter plot with identity line (y=x)
- Points above line = opportunities (model predicts higher)
- Color-coded by opportunity score

**G. Explainability Analysis (Top 4 Opportunities)**
- Uses `ML.EXPLAIN_PREDICT` for SHAP-like attributions
- Expandable cards per property showing:
  - Property details (price, size, gain)
  - Horizontal bar chart: Feature attributions (€ impact)
  - Green bars: Features increasing price (e.g., +€50k for "Salamanca")
  - Red bars: Features decreasing price (e.g., -€15k for "ground floor")
- **Validation:** Confirms model logic aligns with domain knowledge

#### 4. Opportunity Finder

**Interactive Map Features:**

**Data Loaded:**
- Opportunities: 8,247 properties (sorted by score)
- Market context: 130,000+ listings (optional overlay)

**Filters:**
```python
min_score = st.slider("Min Opportunity Score", 0, 100, 50)
max_price = st.number_input("Max Price (€)", value=500000)
district_filter = st.multiselect("Filter by District", districts)
show_market = st.checkbox("Show Market Properties", value=False)
market_points = st.slider("Market Points to Show", 0, 5000, 200)  # Performance optimization
```

**Map Rendering:**
- **Blue CircleMarkers:** General market (toggleable, sampled for performance)
- **Green/Orange Stars:** Opportunities (score-based color)
- **Custom Popups:** 
  ```html
  Property Type | Opportunity Score: 87.3/100
  💰 List: €232,600 | 🤖 Predicted: €326,358
  📈 Potential Gain: +€93,758 (+40.3%)
  ---
  📏 106 m² | 🛏️ 3 rooms | 🛁 2 baths
  🏢 Floor 3 | 🛗 Lift: Yes | 🌳 Exterior: Yes
  ---
  District: Vicálvaro | Neighborhood: El Cañaveral
  Market €/m²: 4,573 | This property: 2,194 (-52% vs market)
  ```

**Performance Optimization:**
- Default: 200 market points (renders in <2s)
- Full dataset: 8,247 opportunities always shown
- Sampling strategy: `df.sample(n=min(max_points, len(df)), random_state=42)`

**Table View:**
- Sortable dataframe below map
- Columns: district, neighborhood, price, predicted_price, size, score

#### 5. AI Assistant

**Integration:** External ADK agent (separate repository)
- Link to chatbot for advanced queries
- Context: Pre-trained on housing data schema
- Example queries: "Best districts for €250k budget", "Predict price for 80m² in Retiro"

### Deployment Pipeline

**CI/CD:** Google Cloud Build

```yaml
# Triggered on git push to main branch
steps:
  1. Build Docker image
  2. Push to Container Registry (gcr.io)
  3. Deploy to Cloud Run
```

**Commands:**
```bash
# Build
gcloud builds submit --tag gcr.io/chromatic-hue-477018-u1/madrid-housing-app

# Deploy
gcloud run deploy madrid-housing-app \
  --image gcr.io/chromatic-hue-477018-u1/madrid-housing-app \
  --platform managed \
  --region europe-west1 \
  --allow-unauthenticated
```

**Dockerfile Highlights:**
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PORT=8080
CMD streamlit run main.py --server.port=$PORT --server.address=0.0.0.0
```

**Configuration:**
- Auto-scaling: 0-10 instances
- Memory: 2GB per instance
- CPU: 1 vCPU
- Cold start: ~8s
- Request timeout: 300s (for BigQuery queries)

---

## Data Pipeline Summary

```
Step 1: Data Collection
├── Idealista API (10,000) ────┐
└── TuPisos Scraping (5,000) ──┤
                                ├─→ Join & Dedupe (15,000)
                                │
Step 2: Data Enrichment         │
└── Vertex AI LLM (Gemini) ─────┤
    Extract 5 boolean features  │
                                │
Step 3: Context Data Integration│
└── Historical prices (21 dist.)┤
                                │
Step 4: BigQuery Upload         ├─→ housing_idealista (18,480 rows)
                                │
Step 5: Machine Learning        │
├── Train 6 models ─────────────┤
├── Evaluate & select best      │
└── Generate predictions        ├─→ housing_opportunities (8,247 rows)
                                │
Step 6: Dashboard Deployment    │
└── Streamlit + Cloud Run ──────┘
```

**Final Datasets:**

| Table | Rows | Columns | Purpose |
|-------|------|---------|---------|
| `housing_idealista` | 18,480 | 35 | Raw listings (all sources) |
| `housing_opportunities` | 8,247 | 28 | Scored investment opportunities |
| `housing_prices_historical` | 21 | 21 | Ayuntamiento de Madrid district trends (2007-2024) |
| `boosted_tree_price_model_v2` | - | - | Trained BQML model |

---

## Key Decisions & Rationale

### 1. Why BigQuery ML instead of local Python ML?
- **Scalability:** Handle 18k+ rows without memory constraints
- **Integration:** Direct SQL queries from dashboard (no model serialization)
- **Cost:** $5/TB processed (cheaper than VM training)
- **Feature:** Built-in `ML.EXPLAIN_PREDICT` for interpretability

### 2. Why exclude LLM features from model training?
- **Prevalence:** `hasPiscina` only 3.2% of listings (imbalanced)
- **Noise:** LLM extraction errors (~5% false positives)
- **Performance:** Models without them achieved 85% R² (sufficient)
- **Usage:** Kept for filtering in opportunity scoring, not prediction

### 3. Why 16,127 training samples vs 18,480 total?
- **Missing data:** 1,200 rows with NULL price/size/coordinates
- **Quality filters:** 1,153 outliers (price >€10M, size <20m²)
- **Trade-off:** Prioritized clean data over quantity (better generalization)

### 4. Why composite opportunity score vs pure ML gain?
- **Business logic:** Pure ML misses legal risks (`Ocupada`, `NudaPropiedad`)
- **Target audience:** Youth affordability criteria (<€300k, 2BR+)
- **Market context:** Discount vs neighborhood average matters
- **Holistic:** 4 weighted factors (40% market discount + 30% affordability + 20% legal + 10% amenities)

### 5. Why sample market properties on map?
- **Performance:** 130k points freeze browser (render time >30s)
- **UX:** 200 sampled points sufficient for market context
- **Optional:** User can increase slider to 5,000 if needed
- **Trade-off:** Slight sampling bias vs usability

---

## Repository Structure

```
analitica-web/
│
├── README.md                   # This file
├── requirements.txt            # Python dependencies (root level)
│
├── data/                       # Raw and processed datasets
│   ├── 1-properties_dataset_135000_cleaned.csv      # Initial Idealista raw
│   ├── 2-joined_tupisos_idealista_real_estate_madrid_18480.csv
│   ├── 3-dataset_procesado_VertexAPI_18480.csv     # +LLM features
│   ├── 4-dataset_procesado_VertexAPI_removed_18480.csv  # Final cleaned
│   ├── oportunidades_vivienda_madrid.csv           # Top 500 opportunities
│   ├── idealista_API_data.json                     # Raw API response
│   ├── tupisos_madrid_5000_raw.csv                 # Raw TuPisos scrape
│   └── precios_vivienda_distritos_municipios_2007_2024.csv  # Ayuntamiento de Madrid + Comunidad de Madrid data
│
├── notebooks/                  # Jupyter notebooks (ETL pipeline)
│   ├── idealista/
│   │   ├── scrapping_idealista_V2.ipynb           # API scraping
│   │   └── preprocessing.ipynb                     # JSON → CSV
│   ├── tupisos/
│   │   ├── scrapping_tupisos_v2.ipynb             # Selenium scraping
│   │   └── format_refactor_tupisos.ipynb          # Data cleaning
│   ├── join_idealista_tupisos.ipynb               # Merge + LLM extraction
│   ├── upload_data_to_BQ.ipynb                    # BigQuery upload
│   └── INE_distritos.ipynb                        # Historical trends
│
├── Final Project/              # Analysis and documentation
│   ├── Final_Project_Analysis.ipynb               # Main ML notebook
│   ├── Final_Project_Summary.txt                  # Methodology summary
│   └── oportunidades_vivienda_madrid.csv          # Exported opportunities
│
├── app/                        # Streamlit dashboard
│   ├── main.py                # Entry point + BigQuery client
│   ├── Dockerfile             # Container definition
│   ├── requirements.txt       # Dashboard dependencies
│   ├── views/                 # Modular page components
│   │   ├── home.py
│   │   ├── market_analysis.py
│   │   ├── model_insights.py
│   │   ├── opportunity_finder.py
│   │   └── ai_assistant.py
│   └── source/                # Static assets (images)
│       ├── house_agent_madrid.png
│       ├── scheweps.png       # Madrid architecture icon
│       └── map.png
│
└── adk-agent/                  # AI chatbot (separate microservice)
    └── (external repository integration)
```

---

## Setup & Reproduction

### Prerequisites
- Python 3.9+
- Google Cloud Project with BigQuery, Vertex AI, Cloud Run enabled
- Service account JSON key with appropriate permissions

### Local Development

```bash
# Clone repository
git clone https://github.com/your-org/analitica-web.git
cd analitica-web

# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1  # Windows
# source venv/bin/activate    # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Set Google Cloud credentials
$env:GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account-key.json"

# Run notebooks (in order)
# 1. notebooks/idealista/scrapping_idealista_V2.ipynb
# 2. notebooks/tupisos/scrapping_tupisos_v2.ipynb
# 3. notebooks/join_idealista_tupisos.ipynb
# 4. notebooks/INE_distritos.ipynb
# 5. notebooks/upload_data_to_BQ.ipynb
# 6. Final Project/Final_Project_Analysis.ipynb

# Run dashboard locally
cd app
streamlit run main.py
```

### Cloud Deployment

```bash
# Authenticate
gcloud auth login
gcloud config set project chromatic-hue-477018-u1

# Enable APIs
gcloud services enable cloudbuild.googleapis.com run.googleapis.com

# Build container
gcloud builds submit --tag gcr.io/chromatic-hue-477018-u1/madrid-housing-app

# Deploy to Cloud Run
gcloud run deploy madrid-housing-app \
  --image gcr.io/chromatic-hue-477018-u1/madrid-housing-app \
  --platform managed \
  --region europe-west1 \
  --allow-unauthenticated
```

---

## Cost Analysis

| Component | Monthly Cost | Notes |
|-----------|--------------|-------|
| BigQuery Storage | $1.20 | 60GB dataset |
| BigQuery Queries | $2.50 | ~500 queries/month |
| BigQuery ML Training | $5.00 | One-time model training |
| Vertex AI (Gemini Flash) | $0.18 | 18k batch predictions |
| Cloud Run | $3.00 | ~100 requests/day, auto-scale |
| Cloud Build | $0.50 | 10 builds/month |
| **Total** | **~$12.38** | Educational pricing |

**Optimization:**
- Use BigQuery cache for repeated queries (99% cache hit rate)
- Cloud Run scales to zero (no idle costs)
- Gemini Flash vs Pro (10x cheaper for structured extraction)

---

## Future Enhancements

1. **Real-time Updates:** Scheduled Cloud Functions to refresh Idealista data daily
2. **Price Forecasting:** ARIMA time series model for 6-month price predictions
3. **Recommendation Engine:** Collaborative filtering based on user preferences
4. **Mobile App:** Flutter frontend consuming Cloud Run API
5. **A/B Testing:** Track user conversions (opportunity clicks → contacts)

---

## Team

**Group 2 - Web Analytics Final Project 2025**  
Universidad Carlos III de Madrid (UC3M)

---

## License

Educational project - UC3M. Data sources subject to Idealista API Terms of Service and TuPisos robots.txt compliance.

---

## References

- [BigQuery ML Documentation](https://cloud.google.com/bigquery/docs/bqml-introduction)
- [Vertex AI Generative AI](https://cloud.google.com/vertex-ai/docs/generative-ai/learn/overview)
- [Streamlit Documentation](https://docs.streamlit.io)
