from google.cloud import bigquery
import os

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'd:/GitHub/analitica-web/data/chromatic-hue-477018-u1-32f382cf2eac.json'
client = bigquery.Client()

query = """
SELECT 
    CASE 
        WHEN url LIKE '%idealista%' THEN 'Idealista'
        WHEN url LIKE '%pisos.com%' THEN 'TuPisos'
        ELSE 'Other'
    END AS source,
    COUNT(*) AS total,
    COUNTIF(price IS NULL) AS null_price,
    COUNTIF(size IS NULL) AS null_size,
    COUNTIF(priceByArea IS NULL) AS null_priceByArea,
    COUNTIF(neighborhood IS NULL) AS null_neighborhood,
    COUNTIF(latitude IS NULL) AS null_latitude,
    COUNTIF(longitude IS NULL) AS null_longitude
FROM `chromatic-hue-477018-u1.housing_prices.housing_joined`
GROUP BY source
ORDER BY total DESC
"""

print("Checking housing_joined table after re-upload...")
print("=" * 70)
df = client.query(query).to_dataframe()
print(df.to_string(index=False))
print("\n" + "=" * 70)

# Check if we can now run ML.EXPLAIN_PREDICT without losing TuPisos
query2 = """
SELECT 
    CASE 
        WHEN url LIKE '%idealista%' THEN 'Idealista'
        WHEN url LIKE '%pisos.com%' THEN 'TuPisos'
        ELSE 'Other'
    END AS source,
    COUNT(*) AS total
FROM `chromatic-hue-477018-u1.housing_prices.housing_joined`
WHERE 
    price IS NOT NULL 
    AND size IS NOT NULL 
    AND size > 0
    AND latitude IS NOT NULL 
    AND longitude IS NOT NULL
GROUP BY source
ORDER BY total DESC
"""

print("\nRows that PASS ML.EXPLAIN_PREDICT filters:")
print("(price NOT NULL, size NOT NULL AND > 0, coordinates NOT NULL)")
print("=" * 70)
df2 = client.query(query2).to_dataframe()
print(df2.to_string(index=False))
print("\n✓ If TuPisos shows up here, the problem is fixed!")
