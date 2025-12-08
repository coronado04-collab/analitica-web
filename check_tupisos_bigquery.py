from google.cloud import bigquery
import os

# Set credentials
os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'd:/GitHub/analitica-web/data/chromatic-hue-477018-u1-32f382cf2eac.json'

client = bigquery.Client()

# Check TuPisos properties in BigQuery
query = """
SELECT 
    CASE 
        WHEN url LIKE '%idealista%' THEN 'Idealista'
        WHEN url LIKE '%pisos.com%' THEN 'TuPisos'
        ELSE 'Other'
    END AS source,
    COUNT(*) AS total,
    COUNTIF(latitude IS NULL) AS null_latitude,
    COUNTIF(longitude IS NULL) AS null_longitude,
    COUNTIF(price IS NULL) AS null_price,
    COUNTIF(size IS NULL) AS null_size,
    COUNTIF(priceByArea IS NULL) AS null_priceByArea,
    COUNTIF(neighborhood IS NULL) AS null_neighborhood
FROM `chromatic-hue-477018-u1.housing_prices.housing_joined`
GROUP BY source
ORDER BY total DESC
"""

print("Analyzing housing_joined table by source...")
df = client.query(query).to_dataframe()
print(df.to_string())

# Check predictions_explained_v2 table
query2 = """
SELECT COUNT(*) as total
FROM `chromatic-hue-477018-u1.housing_prices.predictions_explained_v2`
"""

print("\n\nTotal rows in predictions_explained_v2:")
df2 = client.query(query2).to_dataframe()
print(df2.to_string())

# Check if TuPisos made it to predictions
query3 = """
SELECT 
    CASE 
        WHEN p.latitude IS NOT NULL AND p.longitude IS NOT NULL THEN 'Has coordinates'
        ELSE 'Missing coordinates'
    END as coord_status,
    COUNT(*) as count
FROM `chromatic-hue-477018-u1.housing_prices.predictions_explained_v2` p
GROUP BY coord_status
"""

print("\n\nCoordinate status in predictions_explained_v2:")
df3 = client.query(query3).to_dataframe()
print(df3.to_string())
