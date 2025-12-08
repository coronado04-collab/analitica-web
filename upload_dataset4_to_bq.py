"""
Upload Dataset 4 to BigQuery - CORRECTLY
=========================================
Force correct upload with explicit schema and separator.
"""

import pandas as pd
from google.cloud import bigquery
import os

# Set credentials
key_path = "data/chromatic-hue-477018-u1-32f382cf2eac.json"
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = key_path

PROJECT_ID = "chromatic-hue-477018-u1"
DATASET_ID = "housing_prices"
TABLE_ID = "housing_joined"

print("=" * 80)
print("UPLOADING DATASET 4 TO BIGQUERY")
print("=" * 80)

# Load dataset 4
ds4_path = "data/4-dataset_procesado_VertexAPI_removed_18480.csv"

print(f"\n[1/5] Loading dataset 4 from disk...")
df = pd.read_csv(ds4_path, sep=';', encoding='utf-8-sig', low_memory=False)

print(f"   ✓ Loaded {len(df):,} rows × {len(df.columns)} columns")

# Verify TuPisos prices before upload
tupisos = df[df['origin'] == 'pisos']
valid_prices = tupisos['price'].notna().sum()
print(f"\n[2/5] Verifying data quality...")
print(f"   • TuPisos rows: {len(tupisos):,}")
print(f"   • TuPisos with valid price: {valid_prices:,} ({valid_prices/len(tupisos)*100:.1f}%)")
print(f"   • Price column dtype: {df['price'].dtype}")

if valid_prices == 0:
    print("\n❌ ERROR: No valid TuPisos prices found! Aborting upload.")
    exit(1)

# Show sample
print(f"\n   Sample TuPisos prices:")
print(tupisos[tupisos['price'].notna()][['url', 'price', 'size']].head(3).to_string(index=False))

# Initialize BigQuery client
print(f"\n[3/5] Connecting to BigQuery...")
client = bigquery.Client(project=PROJECT_ID)
table_ref = f"{PROJECT_ID}.{DATASET_ID}.{TABLE_ID}"
print(f"   ✓ Target table: {table_ref}")

# Configure job with explicit settings
print(f"\n[4/5] Configuring upload job...")
job_config = bigquery.LoadJobConfig(
    write_disposition="WRITE_TRUNCATE",  # Overwrite existing data
    autodetect=False,  # Don't autodetect, use dataframe schema
)

print(f"   • Write disposition: WRITE_TRUNCATE (will replace all data)")
print(f"   • Schema: Using dataframe schema")

# Upload
print(f"\n[5/5] Uploading to BigQuery...")
print(f"   This may take 1-2 minutes...")

try:
    job = client.load_table_from_dataframe(df, table_ref, job_config=job_config)
    job.result()  # Wait for completion
    
    print(f"\n   ✓ Upload completed successfully!")
    
    # Verify upload
    print(f"\n[6/6] Verifying upload...")
    
    verify_query = """
    SELECT 
        COUNT(*) as total,
        COUNTIF(url LIKE '%pisos.com%') as tupisos_total,
        COUNTIF(url LIKE '%pisos.com%' AND price IS NOT NULL) as tupisos_with_price
    FROM `{}.{}.{}`
    """.format(PROJECT_ID, DATASET_ID, TABLE_ID)
    
    stats = client.query(verify_query).to_dataframe().iloc[0]
    
    print(f"   • Total rows in BigQuery: {stats['total']:,}")
    print(f"   • TuPisos rows: {stats['tupisos_total']:,}")
    print(f"   • TuPisos with valid price: {stats['tupisos_with_price']:,}")
    
    if stats['tupisos_with_price'] > 0:
        print(f"\n✅ SUCCESS! TuPisos prices uploaded correctly!")
        
        # Show sample from BigQuery
        sample_query = """
        SELECT url, price, size
        FROM `{}.{}.{}`
        WHERE url LIKE '%pisos.com%' AND price IS NOT NULL
        LIMIT 5
        """.format(PROJECT_ID, DATASET_ID, TABLE_ID)
        
        sample = client.query(sample_query).to_dataframe()
        print(f"\n   Sample from BigQuery:")
        print(sample.to_string(index=False))
    else:
        print(f"\n⚠️ WARNING: TuPisos prices are still NULL in BigQuery!")
        print(f"   This indicates a schema/datatype issue.")
        
        # Show what BigQuery received
        sample_query = """
        SELECT url, price, size, TYPEOF(price) as price_type
        FROM `{}.{}.{}`
        WHERE url LIKE '%pisos.com%'
        LIMIT 3
        """.format(PROJECT_ID, DATASET_ID, TABLE_ID)
        
        print(f"\n   Checking what BigQuery received:")
        try:
            sample = client.query(sample_query).to_dataframe()
            print(sample.to_string(index=False))
        except:
            pass
    
except Exception as e:
    print(f"\n❌ ERROR during upload: {e}")
    exit(1)

print("\n" + "=" * 80)
