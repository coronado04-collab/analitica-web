import os
from google.cloud import storage

BUCKET = "cloud-samples-data"
PREFIX = "adk-samples/data-science/bqml/"
DEST = "bqml-data"

os.makedirs(DEST, exist_ok=True)

client = storage.Client.create_anonymous_client()
bucket = client.bucket(BUCKET)

blobs = client.list_blobs(BUCKET, prefix=PREFIX)
count = 0
for blob in blobs:
    if blob.name.endswith("/"):  # directorio
        continue
    rel_path = blob.name[len(PREFIX):]
    local_path = os.path.join(DEST, rel_path)
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    blob.download_to_filename(local_path)
    count += 1
    if count % 25 == 0:
        print(f"Descargados {count} archivos... {local_path}")
print(f"Total descargados: {count}")