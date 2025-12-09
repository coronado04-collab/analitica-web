# Madrid Housing Analytics App

This is a Streamlit application that visualizes the results of the Madrid Housing Market analysis. It connects to BigQuery to fetch historical data, model insights, and identified investment opportunities.

## 🚀 Local Development

### Prerequisites
1.  Python 3.9+
2.  Google Cloud Credentials (JSON key file) placed in `../data/chromatic-hue-477018-u1-32f382cf2eac.json` (relative to this folder) or set via `GOOGLE_APPLICATION_CREDENTIALS` environment variable.

### Installation

1.  Navigate to the app directory:
    ```bash
    cd app
    ```

2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

### Running the App

Run the Streamlit server:
```bash
streamlit run main.py
```

The app will be available at `http://localhost:8501`.

## ☁️ Deploy to Google Cloud Run

### 1. Build the Container Image

Submit the build to Google Cloud Build (replace `chromatic-hue-477018-u1` with your Project ID if different):

```bash
gcloud config set project chromatic-hue-477018-u1

gcloud services enable cloudbuild.googleapis.com run.googleapis.com

gcloud builds submit --tag gcr.io/chromatic-hue-477018-u1/madrid-housing-app

gcloud run deploy madrid-housing-app `
  --image gcr.io/chromatic-hue-477018-u1/madrid-housing-app `
  --platform managed `
  --region europe-west1 `
  --allow-unauthenticated
```

### Important Note on Permissions
The Cloud Run service uses the default Compute Engine service account by default. Ensure this service account has the **BigQuery Data Viewer** and **BigQuery Job User** roles to access the datasets.

Dashboard LInk: https://madrid-housing-app-442062627995.europe-west1.run.app/