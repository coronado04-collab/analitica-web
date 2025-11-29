## Vertex AI Extensions region support

If you enable the Code Interpreter (Vertex AI Extension), the Extension Registry Service is not available in all regions. For example, `europe-west3` is not supported and will raise: "Extension service is not available in region: europe-west3".

Recommended regions to use:

- `us-central1` (default, broadest support)
- `europe-west1` (EU data residency)

How to set the region:

- Local (PowerShell): set the environment variable before starting the app:
    - $env:GOOGLE_CLOUD_LOCATION = 'us-central1'
- Cloud Run/Deploy: set `GOOGLE_CLOUD_LOCATION` in the service/container environment variables to a supported region.

Notes:

- Google doesn’t publish a single canonical list for Extensions regions; availability can change. If you must stay in the EU, prefer `europe-west1`.
- If you still see initialization errors from the analytics agent (Code Executor), switch to `us-central1` and retry.

```powershell
# (Opcional) Si PowerShell bloquea scripts, ejecuta y vuelve a activar:
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
.\.venv\Scripts\Activate.ps1


$env:GOOGLE_GENAI_USE_VERTEXAI = "1"
$env:GOOGLE_CLOUD_PROJECT      = "chromatic-hue-477018-u1"
$env:GOOGLE_CLOUD_LOCATION     = "europe-west1"

$env:ROOT_AGENT_MODEL      = "gemini-2.5-flash"
$env:ANALYTICS_AGENT_MODEL = "gemini-2.5-flash"
$env:BIGQUERY_AGENT_MODEL  = "gemini-2.5-flash"
$env:BASELINE_NL2SQL_MODEL = "gemini-2.5-flash"
$env:CHASE_NL2SQL_MODEL    = "gemini-2.5-flash"
$env:BQML_AGENT_MODEL      = "gemini-2.5-flash"

$env:BQ_COMPUTE_PROJECT_ID = $env:GOOGLE_CLOUD_PROJECT
$env:BQ_DATA_PROJECT_ID    = $env:GOOGLE_CLOUD_PROJECT
$env:BQ_DATASET_ID         = "agente_adk_bigquery_datascience"
$env:NL2SQL_METHOD         = "BASELINE"   # o CHASE

$env:CODE_INTERPRETER_EXTENSION_NAME=''

# RAG Corpus (already provisioned)
$env:BQML_RAG_CORPUS_NAME=''

gcloud config set project $env:GOOGLE_CLOUD_PROJECT

## Build (Cloud Build) + Push + Despliegue Cloud Run
# Si quieres construir desde la raíz del monorepo usando el Dockerfile de la subcarpeta:
gcloud builds submit adk-agent `
    --tag europe-west1-docker.pkg.dev/$env:GOOGLE_CLOUD_PROJECT/agents/data-science-ui-coches:apps

 
    
gcloud run deploy data-science-ui-coches `
    --image europe-west1-docker.pkg.dev/$env:GOOGLE_CLOUD_PROJECT/agents/data-science-ui-coches:apps `
    --region $env:GOOGLE_CLOUD_LOCATION `
    --platform managed `
    --allow-unauthenticated `
    --memory 4Gi `
    --timeout 900 `
    --max-instances 10 `
    --command adk `
    --args "web,--host,0.0.0.0,--port,8080" `
    --set-env-vars GOOGLE_GENAI_USE_VERTEXAI=1 `
    --set-env-vars GOOGLE_CLOUD_PROJECT=$env:GOOGLE_CLOUD_PROJECT `
    --set-env-vars GOOGLE_CLOUD_LOCATION=$env:GOOGLE_CLOUD_LOCATION `
    --set-env-vars ROOT_AGENT_MODEL=$env:ROOT_AGENT_MODEL `
    --set-env-vars ANALYTICS_AGENT_MODEL=$env:ANALYTICS_AGENT_MODEL `
    --set-env-vars BIGQUERY_AGENT_MODEL=$env:BIGQUERY_AGENT_MODEL `
    --set-env-vars BASELINE_NL2SQL_MODEL=$env:BASELINE_NL2SQL_MODEL `
    --set-env-vars CHASE_NL2SQL_MODEL=$env:CHASE_NL2SQL_MODEL `
    --set-env-vars BQML_AGENT_MODEL=$env:BQML_AGENT_MODEL `
    --set-env-vars BQ_COMPUTE_PROJECT_ID=$env:BQ_COMPUTE_PROJECT_ID `
    --set-env-vars BQ_DATA_PROJECT_ID=$env:BQ_DATA_PROJECT_ID `
    --set-env-vars BQ_DATASET_ID=$env:BQ_DATASET_ID `
    --set-env-vars NL2SQL_METHOD=$env:NL2SQL_METHOD `
    --set-env-vars CODE_INTERPRETER_EXTENSION_NAME=$env:CODE_INTERPRETER_EXTENSION_NAME `
    --set-env-vars BQML_RAG_CORPUS_NAME=$env:BQML_RAG_CORPUS_NAME
```
