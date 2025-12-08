"""
Inspect Dataset Evolution - TuPisos Data Quality
=================================================
Check how TuPisos data transforms through each dataset step.
"""

import pandas as pd
import os

print("=" * 80)
print("DATASET EVOLUTION: TUPISOS DATA QUALITY")
print("=" * 80)

datasets = [
    ("Dataset 1: Raw TuPisos", "data/tupisos_madrid_5000_cleaned.csv", ";"),
    ("Dataset 2: Joined (after format fixes)", "data/2-joined_tupisos_idealista_real_estate_madrid_18480.csv", ";"),
    ("Dataset 3: With LLM features", "data/3-dataset_procesado_VertexAPI_18480.csv", ";"),
    ("Dataset 4: Final cleaned", "data/4-dataset_procesado_VertexAPI_removed_18480.csv", ";"),
]

for name, path, sep in datasets:
    print(f"\n{'=' * 80}")
    print(f"{name}")
    print(f"{'=' * 80}")
    
    if not os.path.exists(path):
        print(f"❌ File not found: {path}")
        continue
    
    try:
        df = pd.read_csv(path, sep=sep, encoding='utf-8-sig', low_memory=False)
        
        # Filter TuPisos records
        if 'origin' in df.columns:
            tupisos = df[df['origin'] == 'pisos']
        elif 'url' in df.columns:
            tupisos = df[df['url'].str.contains('pisos.com', na=False)]
        else:
            # Raw TuPisos dataset
            tupisos = df
        
        print(f"\n📊 OVERALL:")
        print(f"   Total rows: {len(df):,}")
        print(f"   Total columns: {len(df.columns)}")
        print(f"   TuPisos rows: {len(tupisos):,}")
        
        # Check key columns
        print(f"\n🔍 TUPISOS DATA QUALITY:")
        
        if 'price' in tupisos.columns:
            valid_price = tupisos['price'].notna().sum()
            print(f"   • Price column type: {tupisos['price'].dtype}")
            print(f"   • Valid prices: {valid_price:,} / {len(tupisos):,} ({valid_price/len(tupisos)*100:.1f}%)")
            print(f"   • NULL prices: {tupisos['price'].isna().sum():,}")
            if valid_price > 0:
                print(f"   • Sample valid price: {tupisos[tupisos['price'].notna()]['price'].iloc[0]}")
            if tupisos['price'].isna().sum() > 0:
                print(f"   • Sample with NULL: {tupisos[tupisos['price'].isna()].iloc[0]['url'] if 'url' in tupisos.columns else 'N/A'}")
        
        if 'size' in tupisos.columns:
            valid_size = tupisos['size'].notna().sum()
            print(f"   • Size column type: {tupisos['size'].dtype}")
            print(f"   • Valid sizes: {valid_size:,} / {len(tupisos):,} ({valid_size/len(tupisos)*100:.1f}%)")
        elif 'size_m2' in tupisos.columns:
            valid_size = tupisos['size_m2'].notna().sum()
            print(f"   • size_m2 column type: {tupisos['size_m2'].dtype}")
            print(f"   • Valid size_m2: {valid_size:,} / {len(tupisos):,} ({valid_size/len(tupisos)*100:.1f}%)")
        
        if 'bathrooms' in tupisos.columns:
            valid_baths = tupisos['bathrooms'].notna().sum()
            print(f"   • Valid bathrooms: {valid_baths:,} / {len(tupisos):,} ({valid_baths/len(tupisos)*100:.1f}%)")
        elif 'baths' in tupisos.columns:
            valid_baths = tupisos['baths'].notna().sum()
            print(f"   • Valid baths: {valid_baths:,} / {len(tupisos):,} ({valid_baths/len(tupisos)*100:.1f}%)")
        
        # Show first 3 TuPisos records
        print(f"\n📄 FIRST 3 TUPISOS RECORDS:")
        cols_to_show = ['price', 'size', 'size_m2', 'bathrooms', 'baths', 'url']
        cols_available = [c for c in cols_to_show if c in tupisos.columns]
        print(tupisos[cols_available].head(3).to_string(index=False))
        
    except Exception as e:
        print(f"❌ Error reading file: {e}")

# Now check BigQuery
print(f"\n{'=' * 80}")
print("BigQuery: housing_joined table")
print("=" * 80)

try:
    from google.cloud import bigquery
    
    key_path = "data/chromatic-hue-477018-u1-32f382cf2eac.json"
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = key_path
    
    client = bigquery.Client(project="chromatic-hue-477018-u1")
    
    query = """
    SELECT price, size, bathrooms, url
    FROM `chromatic-hue-477018-u1.housing_prices.housing_joined`
    WHERE url LIKE '%pisos.com%'
    LIMIT 5
    """
    
    result = client.query(query).to_dataframe()
    
    print(f"\n📊 TUPISOS IN BIGQUERY:")
    print(f"   Sample of 5 records:")
    print(result.to_string(index=False))
    
    # Count stats
    stats_query = """
    SELECT 
        COUNT(*) as total,
        COUNTIF(price IS NOT NULL) as valid_prices,
        COUNTIF(size IS NOT NULL) as valid_sizes,
        COUNTIF(bathrooms IS NOT NULL) as valid_bathrooms
    FROM `chromatic-hue-477018-u1.housing_prices.housing_joined`
    WHERE url LIKE '%pisos.com%'
    """
    
    stats = client.query(stats_query).to_dataframe().iloc[0]
    print(f"\n   • Total: {stats['total']:,}")
    print(f"   • Valid prices: {stats['valid_prices']:,} ({stats['valid_prices']/stats['total']*100:.1f}%)")
    print(f"   • Valid sizes: {stats['valid_sizes']:,} ({stats['valid_sizes']/stats['total']*100:.1f}%)")
    print(f"   • Valid bathrooms: {stats['valid_bathrooms']:,} ({stats['valid_bathrooms']/stats['total']*100:.1f}%)")
    
except Exception as e:
    print(f"❌ Error querying BigQuery: {e}")

print("\n" + "=" * 80)
