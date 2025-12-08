"""
Clean Dataset 3 to Generate Dataset 4
======================================
This script removes duplicate and broken LLM columns from dataset 3
to create the final cleaned dataset 4 ready for BigQuery upload.
"""

import pandas as pd
import os

def clean_dataset_3_to_4():
    """
    Load dataset 3, remove duplicate/broken LLM columns, and save as dataset 4.
    """
    print("=" * 70)
    print("CLEANING DATASET 3 → DATASET 4")
    print("=" * 70)
    
    # File paths
    input_file = "data/3-dataset_procesado_VertexAPI_18480.csv"
    output_file = "data/4-dataset_procesado_VertexAPI_removed_18480.csv"
    
    # Step 1: Load dataset 3
    print(f"\n[1/4] Loading dataset 3...")
    if not os.path.exists(input_file):
        print(f"❌ Error: File not found: {input_file}")
        return
    
    df = pd.read_csv(input_file, sep=';', encoding='utf-8-sig', low_memory=False)
    print(f"✓ Loaded {len(df):,} rows × {len(df.columns)} columns")
    
    # Step 2: Identify broken/duplicate LLM columns
    print(f"\n[2/4] Identifying duplicate LLM columns...")
    broken_llm_cols = [
        'haspiscina', 'hasCalef', 'hasare', 'Nuda',
        'hasCalefacc', 'hasAre', 'oCupada', 'nudaPropiedad',
        'oUada', 'nudaPropId'
    ]
    
    cols_to_drop = [col for col in broken_llm_cols if col in df.columns]
    print(f"✓ Found {len(cols_to_drop)} duplicate columns to remove:")
    for col in cols_to_drop:
        print(f"  - {col}")
    
    # Step 3: Remove duplicate columns
    print(f"\n[3/4] Removing duplicate columns...")
    df_clean = df.drop(columns=cols_to_drop)
    print(f"✓ Removed {len(cols_to_drop)} columns")
    
    # Verify correct LLM columns remain
    correct_llm_cols = ['hasPiscina', 'hasCalefaccion', 'hasAire', 'Ocupada', 'NudaPropiedad']
    remaining_llm = [col for col in correct_llm_cols if col in df_clean.columns]
    print(f"✓ Verified {len(remaining_llm)}/5 correct LLM columns remain:")
    for col in remaining_llm:
        non_null = df_clean[col].notna().sum()
        print(f"  - {col}: {non_null:,} non-null values ({non_null/len(df_clean)*100:.1f}%)")
    
    # Step 4: Save dataset 4
    print(f"\n[4/4] Saving cleaned dataset 4...")
    df_clean.to_csv(output_file, index=False, sep=';', encoding='utf-8-sig')
    print(f"✓ Saved to: {output_file}")
    
    # Final summary
    print("\n" + "=" * 70)
    print("✅ DATASET 4 GENERATED SUCCESSFULLY!")
    print("=" * 70)
    print(f"Final dataset: {len(df_clean):,} rows × {len(df_clean.columns)} columns")
    print(f"Columns removed: {len(cols_to_drop)}")
    print(f"LLM columns preserved: {len(remaining_llm)}/5")
    print(f"\n📤 Ready to upload to BigQuery using upload_data_to_BQ.ipynb")
    print("=" * 70)

if __name__ == "__main__":
    clean_dataset_3_to_4()
