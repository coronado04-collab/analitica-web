"""
Investigate Floor Values
========================
Check what en, ss, st, sm mean in property descriptions.
"""

from google.cloud import bigquery
import os

# Set credentials
key_path = "data/chromatic-hue-477018-u1-32f382cf2eac.json"
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = key_path

client = bigquery.Client(project="chromatic-hue-477018-u1")

print("=" * 80)
print("INVESTIGATING FLOOR VALUE MEANINGS")
print("=" * 80)

# Check samples for each mysterious code
codes = ['en', 'ss', 'st', 'sm']

for code in codes:
    print(f"\n{'=' * 80}")
    print(f"CODE: '{code}'")
    print("=" * 80)
    
    query = f"""
    SELECT floor, address, description, url
    FROM `chromatic-hue-477018-u1.housing_prices.housing_joined`
    WHERE floor = '{code}'
    LIMIT 3
    """
    
    result = client.query(query).to_dataframe()
    
    for idx, row in result.iterrows():
        print(f"\n[Sample {idx+1}]")
        print(f"Floor value: {row['floor']}")
        print(f"Address: {row['address']}")
        print(f"URL: {row['url']}")
        
        # Show relevant parts of description
        desc = str(row['description'])
        if len(desc) > 300:
            desc = desc[:300] + "..."
        print(f"Description excerpt: {desc}")
        print("-" * 80)

# Count occurrences of each floor type
print(f"\n{'=' * 80}")
print("FLOOR VALUE DISTRIBUTION")
print("=" * 80)

count_query = """
SELECT floor, COUNT(*) as count
FROM `chromatic-hue-477018-u1.housing_prices.housing_joined`
WHERE floor IS NOT NULL
GROUP BY floor
ORDER BY count DESC
"""

counts = client.query(count_query).to_dataframe()
print("\nTop 30 floor values by frequency:")
print(counts.head(30).to_string(index=False))

print("\n" + "=" * 80)
print("PROPOSED MAPPING")
print("=" * 80)
print("""
Based on Spanish real estate terminology:

• en  → 0.5  (Entresuelo: between ground and 1st floor)
• ss  → -0.5 (Semisótano: semi-basement, half underground)
• st  → -1   (Sótano: basement, fully underground)
• sm  → -0.5 (Semisótano: alternative abbreviation)
• Bajo → 0   (Ground floor)
• -1   → -1  (Already numeric basement)

Number + "ª planta" → Extract number (e.g., "3ª planta" → 3)
"Más de 20 planta" → 20 (conservative estimate)
""")

print("=" * 80)
