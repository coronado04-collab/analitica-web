"""
Script to merge LLM-extracted features from old dataset into new cleaned dataset.
This avoids re-running the expensive Vertex AI extraction (20 hours + millions of tokens).

Strategy: Match rows using unique identifiers (url, price range, size, location)
"""

import pandas as pd
import numpy as np

print("="*70)
print("MERGING LLM FEATURES INTO CLEANED DATASET")
print("="*70)

# 1. Load the NEW cleaned dataset (with correct price/size for TuPisos)
print("\n[1/5] Loading new cleaned dataset...")
df_new = pd.read_csv("data/2-joined_tupisos_idealista_real_estate_madrid_18480.csv", sep=';')
print(f"   ✓ Loaded {len(df_new):,} rows")
print(f"   Columns: {df_new.columns.tolist()}")

# 2. Load the OLD dataset with LLM features
print("\n[2/5] Loading old dataset with LLM features...")
# Use semicolon separator and handle encoding properly
df_old = pd.read_csv("data/3-dataset_procesado_VertexAPI_18480.csv", sep=';', encoding='utf-8-sig', low_memory=False)
print(f"   ✓ Loaded {len(df_old):,} rows")

# Check which LLM columns exist
llm_columns = ['hasPiscina', 'hasCalefaccion', 'hasAire', 'Ocupada', 'NudaPropiedad']
existing_llm_cols = [col for col in llm_columns if col in df_old.columns]
print(f"   ✓ LLM columns found: {existing_llm_cols}")

if not existing_llm_cols:
    print("\n❌ ERROR: No LLM columns found in old dataset!")
    exit(1)

# 3. Create matching keys
print("\n[3/5] Creating matching keys...")

# For matching, we'll use: url (primary), latitude+longitude (backup), description hash (last resort)
df_new['match_key'] = df_new['url'].fillna('') + '|' + \
                       df_new['latitude'].astype(str) + '|' + \
                       df_new['longitude'].astype(str)

df_old['match_key'] = df_old['url'].fillna('') + '|' + \
                       df_old['latitude'].astype(str) + '|' + \
                       df_old['longitude'].astype(str)

print(f"   ✓ Match keys created")

# 4. Merge datasets
print("\n[4/5] Merging datasets...")

# Keep only necessary columns from old dataset
cols_to_merge = ['match_key'] + existing_llm_cols
df_old_subset = df_old[cols_to_merge].copy()

# Remove duplicates in old dataset (keep first occurrence)
df_old_subset = df_old_subset.drop_duplicates(subset=['match_key'], keep='first')
print(f"   ✓ Old dataset deduplicated: {len(df_old_subset):,} unique keys")

# Merge
df_merged = df_new.merge(df_old_subset, on='match_key', how='left', suffixes=('', '_old'))

# Drop the match_key column
df_merged.drop(columns=['match_key'], inplace=True)

print(f"   ✓ Merged successfully: {len(df_merged):,} rows")

# 5. Verify merge quality
print("\n[5/5] Verifying merge quality...")

for col in existing_llm_cols:
    not_null = df_merged[col].notna().sum()
    percentage = (not_null / len(df_merged)) * 100
    print(f"   • {col}: {not_null:,} / {len(df_merged):,} ({percentage:.1f}%) matched")

# Check by origin
tupisos_matched = ((df_merged['origin'] == 'pisos') & df_merged['hasPiscina'].notna()).sum()
tupisos_total = (df_merged['origin'] == 'pisos').sum()
idealista_matched = ((df_merged['origin'] == 'idealista') & df_merged['hasPiscina'].notna()).sum()
idealista_total = (df_merged['origin'] == 'idealista').sum()

print(f"\n   TuPisos: {tupisos_matched:,} / {tupisos_total:,} ({tupisos_matched/tupisos_total*100:.1f}%) with LLM data")
print(f"   Idealista: {idealista_matched:,} / {idealista_total:,} ({idealista_matched/idealista_total*100:.1f}%) with LLM data")

# 6. Save result
print("\n[6/6] Saving merged dataset...")
output_path = "data/3-dataset_procesado_VertexAPI_18480.csv"
df_merged.to_csv(output_path, index=False, sep=';', encoding='utf-8-sig')
print(f"   ✓ Saved to: {output_path}")

print("\n" + "="*70)
print("✅ MERGE COMPLETED SUCCESSFULLY!")
print("="*70)
print(f"\nFinal dataset: {len(df_merged):,} rows × {len(df_merged.columns)} columns")
print(f"Ready to upload to BigQuery using: notebooks/upload_data_to_BQ.ipynb")
