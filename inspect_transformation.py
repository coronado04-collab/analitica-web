"""
Inspect Dataset 3 → 4 Transformation
=====================================
Check what happens during the cleaning process from dataset 3 to 4.
"""

import pandas as pd
import os

print("=" * 80)
print("DATASET 3 DETAILED INSPECTION")
print("=" * 80)

# Load dataset 3
ds3_path = "data/3-dataset_procesado_VertexAPI_18480.csv"

if os.path.exists(ds3_path):
    print(f"\n📂 Loading: {ds3_path}")
    df3 = pd.read_csv(ds3_path, sep=';', encoding='utf-8-sig', low_memory=False)
    
    print(f"\n📊 DATASET 3 OVERVIEW:")
    print(f"   • Total rows: {len(df3):,}")
    print(f"   • Total columns: {len(df3.columns)}")
    print(f"   • Column names: {df3.columns.tolist()}")
    
    # Filter TuPisos
    tupisos3 = df3[df3['origin'] == 'pisos']
    
    print(f"\n🔍 TUPISOS IN DATASET 3:")
    print(f"   • TuPisos rows: {len(tupisos3):,}")
    print(f"   • Valid prices: {tupisos3['price'].notna().sum():,} ({tupisos3['price'].notna().sum()/len(tupisos3)*100:.1f}%)")
    print(f"   • Valid sizes: {tupisos3['size'].notna().sum():,} ({tupisos3['size'].notna().sum()/len(tupisos3)*100:.1f}%)")
    print(f"   • Valid bathrooms: {tupisos3['bathrooms'].notna().sum():,} ({tupisos3['bathrooms'].notna().sum()/len(tupisos3)*100:.1f}%)")
    
    print(f"\n📄 SAMPLE OF 10 TUPISOS RECORDS (with prices):")
    sample_with_price = tupisos3[tupisos3['price'].notna()][['url', 'price', 'size', 'bathrooms', 'origin']].head(10)
    print(sample_with_price.to_string(index=False))
    
    print(f"\n📄 SAMPLE OF 5 TUPISOS RECORDS (NULL prices):")
    sample_null_price = tupisos3[tupisos3['price'].isna()][['url', 'price', 'size', 'bathrooms', 'origin']].head(5)
    print(sample_null_price.to_string(index=False))
    
    # Save a sample for comparison
    print(f"\n💾 Saving first 100 rows to dataset3_sample.csv for inspection...")
    df3.head(100).to_csv("data/dataset3_sample.csv", index=False, sep=';', encoding='utf-8-sig')
    print("   ✓ Saved to: data/dataset3_sample.csv")
    
else:
    print(f"❌ File not found: {ds3_path}")

print("\n" + "=" * 80)
print("SIMULATING DATASET 3 → 4 TRANSFORMATION")
print("=" * 80)

# Read the cleaning script
script_path = "clean_dataset_3_to_4.py"
if os.path.exists(script_path):
    print(f"\n📜 Reading script: {script_path}")
    with open(script_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Extract the broken columns list
    if 'broken_llm_cols' in content:
        print("\n🔍 Columns to be removed:")
        import re
        match = re.search(r'broken_llm_cols = \[(.*?)\]', content, re.DOTALL)
        if match:
            cols_str = match.group(1)
            print(f"   {cols_str}")
    
    print(f"\n🔄 Running transformation simulation...")
    
    # Check which columns would be dropped
    broken_llm_cols = [
        'haspiscina', 'hasCalef', 'hasare', 'Nuda',
        'hasCalefacc', 'hasAre', 'oCupada', 'nudaPropiedad',
        'oUada', 'nudaPropId'
    ]
    
    cols_to_drop = [col for col in broken_llm_cols if col in df3.columns]
    
    if cols_to_drop:
        print(f"\n   • Would drop {len(cols_to_drop)} columns: {cols_to_drop}")
        df4_simulated = df3.drop(columns=cols_to_drop)
    else:
        print(f"\n   • No columns to drop (already clean)")
        df4_simulated = df3.copy()
    
    print(f"\n📊 AFTER TRANSFORMATION (simulated dataset 4):")
    print(f"   • Total rows: {len(df4_simulated):,}")
    print(f"   • Total columns: {len(df4_simulated.columns)}")
    print(f"   • Columns removed: {len(cols_to_drop)}")
    
    # Check TuPisos in simulated dataset 4
    tupisos4 = df4_simulated[df4_simulated['origin'] == 'pisos']
    
    print(f"\n🔍 TUPISOS IN SIMULATED DATASET 4:")
    print(f"   • TuPisos rows: {len(tupisos4):,}")
    print(f"   • Valid prices: {tupisos4['price'].notna().sum():,} ({tupisos4['price'].notna().sum()/len(tupisos4)*100:.1f}%)")
    print(f"   • Valid sizes: {tupisos4['size'].notna().sum():,} ({tupisos4['size'].notna().sum()/len(tupisos4)*100:.1f}%)")
    
    print(f"\n📄 SAMPLE OF 10 TUPISOS RECORDS (simulated dataset 4):")
    sample4 = tupisos4[tupisos4['price'].notna()][['url', 'price', 'size', 'bathrooms', 'origin']].head(10)
    print(sample4.to_string(index=False))
    
    # Save simulated dataset 4
    print(f"\n💾 Saving simulated dataset 4...")
    output_path = "data/4-dataset_procesado_VertexAPI_removed_18480.csv"
    df4_simulated.to_csv(output_path, index=False, sep=';', encoding='utf-8-sig')
    print(f"   ✓ Saved to: {output_path}")
    print(f"   • Size: {os.path.getsize(output_path) / 1024 / 1024:.2f} MB")
    
    # Verify it can be read back
    print(f"\n🔍 VERIFYING saved dataset 4 can be read...")
    try:
        df4_verify = pd.read_csv(output_path, sep=';', encoding='utf-8-sig', low_memory=False)
        print(f"   ✓ Successfully read back")
        print(f"   • Rows: {len(df4_verify):,}")
        print(f"   • Columns: {len(df4_verify.columns)}")
        
        tupisos_verify = df4_verify[df4_verify['origin'] == 'pisos']
        valid_prices_verify = tupisos_verify['price'].notna().sum()
        print(f"   • TuPisos with valid price: {valid_prices_verify:,} ({valid_prices_verify/len(tupisos_verify)*100:.1f}%)")
    except Exception as e:
        print(f"   ❌ Error reading back: {e}")

else:
    print(f"❌ Script not found: {script_path}")

print("\n" + "=" * 80)
print("COMPARISON SUMMARY")
print("=" * 80)
print(f"\n📊 TuPisos Valid Prices Evolution:")
print(f"   Dataset 3: {tupisos3['price'].notna().sum():,} / {len(tupisos3):,} ({tupisos3['price'].notna().sum()/len(tupisos3)*100:.1f}%)")
if 'tupisos4' in locals():
    print(f"   Dataset 4: {tupisos4['price'].notna().sum():,} / {len(tupisos4):,} ({tupisos4['price'].notna().sum()/len(tupisos4)*100:.1f}%)")
print(f"   BigQuery:  0 / 5,000 (0.0%) ⚠️ NEEDS UPDATE")

print("\n" + "=" * 80)
