"""
Check BigQuery Data Quality
============================
Verify that TuPisos data was uploaded correctly to BigQuery.
"""

from google.cloud import bigquery
import os

# Set credentials
key_path = "data/chromatic-hue-477018-u1-32f382cf2eac.json"
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = key_path

# Initialize client
PROJECT_ID = "chromatic-hue-477018-u1"
DATASET_ID = "housing_prices"
TABLE_ID = "housing_joined"

client = bigquery.Client(project=PROJECT_ID)

print("=" * 70)
print("BIGQUERY DATA QUALITY CHECK")
print("=" * 70)

# Query to check NULL values and TuPisos data
query = f"""
SELECT 
  COUNT(*) as total_rows,
  COUNTIF(price IS NULL) as null_prices,
  COUNTIF(size IS NULL) as null_sizes,
  COUNTIF(url LIKE '%pisos.com%') as tupisos_total,
  COUNTIF(url LIKE '%pisos.com%' AND price IS NOT NULL) as tupisos_valid_price,
  COUNTIF(url LIKE '%pisos.com%' AND size IS NOT NULL) as tupisos_valid_size,
  COUNTIF(url LIKE '%pisos.com%' AND price IS NULL) as tupisos_null_price,
  COUNTIF(url LIKE '%pisos.com%' AND size IS NULL) as tupisos_null_size,
  COUNTIF(url LIKE '%idealista%') as idealista_total,
  COUNTIF(url LIKE '%idealista%' AND price IS NOT NULL) as idealista_valid_price
FROM `{PROJECT_ID}.{DATASET_ID}.{TABLE_ID}`
"""

print("\nExecuting query...")
result = client.query(query).to_dataframe()

print("\n" + "=" * 70)
print("RESULTS")
print("=" * 70)

row = result.iloc[0]

print(f"\n📊 OVERALL STATISTICS:")
print(f"   Total rows: {row['total_rows']:,}")
print(f"   NULL prices: {row['null_prices']:,}")
print(f"   NULL sizes: {row['null_sizes']:,}")

print(f"\n🏠 TUPISOS DATA:")
print(f"   Total TuPisos properties: {row['tupisos_total']:,}")
print(f"   ✓ Valid prices: {row['tupisos_valid_price']:,} ({row['tupisos_valid_price']/row['tupisos_total']*100:.1f}%)")
print(f"   ✓ Valid sizes: {row['tupisos_valid_size']:,} ({row['tupisos_valid_size']/row['tupisos_total']*100:.1f}%)")
print(f"   ✗ NULL prices: {row['tupisos_null_price']:,}")
print(f"   ✗ NULL sizes: {row['tupisos_null_size']:,}")

print(f"\n🏢 IDEALISTA DATA:")
print(f"   Total Idealista properties: {row['idealista_total']:,}")
print(f"   ✓ Valid prices: {row['idealista_valid_price']:,} ({row['idealista_valid_price']/row['idealista_total']*100:.1f}%)")

# Sample TuPisos records to inspect
print("\n" + "=" * 70)
print("SAMPLE TUPISOS RECORDS (First 5)")
print("=" * 70)

sample_query = f"""
SELECT url, price, size, bathrooms, origin
FROM `{PROJECT_ID}.{DATASET_ID}.{TABLE_ID}`
WHERE url LIKE '%pisos.com%'
LIMIT 5
"""

sample_result = client.query(sample_query).to_dataframe()
print(sample_result.to_string(index=False))

print("\n" + "=" * 70)
