import pandas as pd

print("="*70)
print("COMPARING DATASETS 3 vs 4")
print("="*70)

# Load both datasets
df3 = pd.read_csv("data/3-dataset_procesado_VertexAPI_18480.csv", sep=';')
df4 = pd.read_csv("data/4-dataset_procesado_VertexAPI_removed_18480.csv", sep=';')

print("\n=== DATASET 3 (3-dataset_procesado_VertexAPI_18480.csv) ===")
print(f"Total rows: {len(df3):,}")
print(f"Total columns: {len(df3.columns)}")
print(f"\nColumns ({len(df3.columns)}):")
for col in sorted(df3.columns):
    print(f"  - {col}")

print("\n=== DATASET 4 (4-dataset_procesado_VertexAPI_removed_18480.csv) ===")
print(f"Total rows: {len(df4):,}")
print(f"Total columns: {len(df4.columns)}")
print(f"\nColumns ({len(df4.columns)}):")
for col in sorted(df4.columns):
    print(f"  - {col}")

# Find differences
cols_only_in_3 = set(df3.columns) - set(df4.columns)
cols_only_in_4 = set(df4.columns) - set(df3.columns)

print("\n" + "="*70)
print("DIFFERENCES")
print("="*70)

if cols_only_in_3:
    print(f"\n✓ Columns ONLY in dataset 3 ({len(cols_only_in_3)}):")
    for col in sorted(cols_only_in_3):
        print(f"  - {col}")
else:
    print("\n✓ No unique columns in dataset 3")

if cols_only_in_4:
    print(f"\n✓ Columns ONLY in dataset 4 ({len(cols_only_in_4)}):")
    for col in sorted(cols_only_in_4):
        print(f"  - {col}")
else:
    print("\n✓ No unique columns in dataset 4")

# Check data by source
print("\n" + "="*70)
print("DATA BY SOURCE")
print("="*70)

for name, df in [("Dataset 3", df3), ("Dataset 4", df4)]:
    print(f"\n{name}:")
    if 'origin' in df.columns:
        print(f"  Idealista: {(df['origin'] == 'idealista').sum():,}")
        print(f"  TuPisos: {(df['origin'] == 'pisos').sum():,}")
        
        # Check TuPisos price and size
        tupisos = df[df['origin'] == 'pisos']
        if len(tupisos) > 0:
            print(f"  TuPisos with valid price: {tupisos['price'].notna().sum():,} ({tupisos['price'].notna().sum()/len(tupisos)*100:.1f}%)")
            print(f"  TuPisos with valid size: {tupisos['size'].notna().sum():,} ({tupisos['size'].notna().sum()/len(tupisos)*100:.1f}%)")
    else:
        print("  ⚠️ No 'origin' column found")

# Check LLM columns
llm_cols = ['hasPiscina', 'hasCalefaccion', 'hasAire', 'Ocupada', 'NudaPropiedad']
print("\n" + "="*70)
print("LLM COLUMNS PRESENCE")
print("="*70)

for name, df in [("Dataset 3", df3), ("Dataset 4", df4)]:
    print(f"\n{name}:")
    for col in llm_cols:
        if col in df.columns:
            not_null = df[col].notna().sum()
            print(f"  ✓ {col}: {not_null:,} ({not_null/len(df)*100:.1f}%) not null")
        else:
            print(f"  ✗ {col}: NOT PRESENT")
