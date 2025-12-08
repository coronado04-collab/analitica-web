"""
Deep Inspection: Why are TuPisos prices NULL?
==============================================
Investigate the exact state of dataset 4 and what's in BigQuery.
"""

import pandas as pd
import os
from google.cloud import bigquery

# Set credentials
key_path = "data/chromatic-hue-477018-u1-32f382cf2eac.json"
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = key_path

print("=" * 80)
print("DEEP INSPECTION: DATASET 4 FILE")
print("=" * 80)

# Load dataset 4 from disk
ds4_path = "data/4-dataset_procesado_VertexAPI_removed_18480.csv"

if os.path.exists(ds4_path):
    print(f"\n📂 Loading from disk: {ds4_path}")
    
    # Try different separators
    for sep in [';', ',']:
        try:
            df4 = pd.read_csv(ds4_path, sep=sep, encoding='utf-8-sig', low_memory=False, nrows=5)
            print(f"\n✓ Successfully read with separator: '{sep}'")
            print(f"   First 5 rows columns: {df4.columns.tolist()}")
            break
        except Exception as e:
            print(f"   ✗ Failed with separator '{sep}': {e}")
    
    # Now load full file with correct separator
    df4 = pd.read_csv(ds4_path, sep=';', encoding='utf-8-sig', low_memory=False)
    
    print(f"\n📊 DATASET 4 FROM DISK:")
    print(f"   • Total rows: {len(df4):,}")
    print(f"   • Total columns: {len(df4.columns)}")
    
    # Check TuPisos
    tupisos4 = df4[df4['origin'] == 'pisos']
    
    print(f"\n🔍 TUPISOS IN DATASET 4 (DISK):")
    print(f"   • Total TuPisos: {len(tupisos4):,}")
    print(f"   • Price column dtype: {tupisos4['price'].dtype}")
    print(f"   • Valid prices: {tupisos4['price'].notna().sum():,}")
    print(f"   • NULL prices: {tupisos4['price'].isna().sum():,}")
    
    # Show actual values
    print(f"\n📄 FIRST 10 TUPISOS PRICES FROM DISK:")
    print(tupisos4[['url', 'price', 'size', 'origin']].head(10).to_string(index=False))
    
    # Check if there are any non-null prices
    has_price = tupisos4[tupisos4['price'].notna()]
    print(f"\n📄 SAMPLE OF TUPISOS WITH VALID PRICE (if any):")
    if len(has_price) > 0:
        print(has_price[['url', 'price', 'size', 'origin']].head(5).to_string(index=False))
    else:
        print("   ⚠️ NO TUPISOS WITH VALID PRICE FOUND!")

else:
    print(f"❌ File not found: {ds4_path}")
    df4 = None

print("\n" + "=" * 80)
print("BIGQUERY CURRENT STATE")
print("=" * 80)

try:
    client = bigquery.Client(project="chromatic-hue-477018-u1")
    
    query = """
    SELECT url, price, size, origin
    FROM `chromatic-hue-477018-u1.housing_prices.housing_joined`
    WHERE url LIKE '%pisos.com%'
    ORDER BY price DESC NULLS LAST
    LIMIT 10
    """
    
    print(f"\n📊 TUPISOS IN BIGQUERY (Top 10 by price):")
    result = client.query(query).to_dataframe()
    print(result.to_string(index=False))
    
    # Count stats
    stats_query = """
    SELECT 
        COUNT(*) as total,
        COUNTIF(price IS NOT NULL) as valid_prices,
        COUNTIF(price IS NULL) as null_prices
    FROM `chromatic-hue-477018-u1.housing_prices.housing_joined`
    WHERE url LIKE '%pisos.com%'
    """
    
    stats = client.query(stats_query).to_dataframe().iloc[0]
    print(f"\n📊 STATISTICS:")
    print(f"   • Total TuPisos: {stats['total']:,}")
    print(f"   • Valid prices: {stats['valid_prices']:,}")
    print(f"   • NULL prices: {stats['null_prices']:,}")
    
except Exception as e:
    print(f"❌ Error querying BigQuery: {e}")

# Compare dataset 3 vs 4
print("\n" + "=" * 80)
print("COMPARING DATASET 3 vs DATASET 4")
print("=" * 80)

ds3_path = "data/3-dataset_procesado_VertexAPI_18480.csv"
if os.path.exists(ds3_path):
    df3 = pd.read_csv(ds3_path, sep=';', encoding='utf-8-sig', low_memory=False)
    tupisos3 = df3[df3['origin'] == 'pisos']
    
    print(f"\n📊 DATASET 3:")
    print(f"   • TuPisos valid prices: {tupisos3['price'].notna().sum():,}")
    print(f"   • TuPisos NULL prices: {tupisos3['price'].isna().sum():,}")
    
    if df4 is not None:
        print(f"\n📊 DATASET 4:")
        print(f"   • TuPisos valid prices: {tupisos4['price'].notna().sum():,}")
        print(f"   • TuPisos NULL prices: {tupisos4['price'].isna().sum():,}")
        
        # Check if they match by URL
        print(f"\n🔍 CHECKING SPECIFIC RECORDS:")
        sample_url = tupisos3[tupisos3['price'].notna()].iloc[0]['url']
        
        print(f"\n   Sample URL with price in dataset 3:")
        print(f"   {sample_url}")
        
        row3 = tupisos3[tupisos3['url'] == sample_url].iloc[0]
        print(f"   Dataset 3: price={row3['price']}, size={row3['size']}")
        
        if sample_url in tupisos4['url'].values:
            row4 = tupisos4[tupisos4['url'] == sample_url].iloc[0]
            print(f"   Dataset 4: price={row4['price']}, size={row4['size']}")
        else:
            print(f"   ⚠️ URL not found in dataset 4!")

print("\n" + "=" * 80)
