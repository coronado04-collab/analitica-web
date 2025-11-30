
```powershell
# (Opcional) Si PowerShell bloquea scripts, ejecuta y vuelve a activar:
cd .\adk-agent\
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
.\.venv\Scripts\Activate.ps1

# Configura las variables de tu aplicación en el archivo .env
# Solo necesitamos definir estas variables en la terminal para los comandos de gcloud (build/deploy):
$env:GOOGLE_CLOUD_PROJECT      = "chromatic-hue-477018-u1"
$env:GOOGLE_CLOUD_LOCATION     = "europe-southwest1"

gcloud config set project $env:GOOGLE_CLOUD_PROJECT

# Crear repositorio en Artifact Registry (si no existe)
gcloud artifacts repositories create agents `
    --repository-format=DOCKER `
    --location=$env:GOOGLE_CLOUD_LOCATION `
    --description="Agents images"

## Build (Cloud Build) + Push + Despliegue Cloud Run
# Si quieres construir desde la raíz del monorepo usando el Dockerfile de la subcarpeta:
gcloud builds submit . `
    --tag europe-southwest1-docker.pkg.dev/$env:GOOGLE_CLOUD_PROJECT/agents/data-science-ui-viviendas:apps

# Leer variables del .env para pasarlas a Cloud Run
$envVars = (Get-Content .env | Where-Object { $_ -match '=' -and $_ -notmatch '^#' } | ForEach-Object { $_.Trim() }) -join ","
    
gcloud run deploy data-science-ui-viviendas `
  --image europe-southwest1-docker.pkg.dev/chromatic-hue-477018-u1/agents/data-science-ui-viviendas:apps `
  --region europe-southwest1 `
  --platform managed `
  --allow-unauthenticated `
  --memory 4Gi `
  --timeout 900 `
  --max-instances 10 `
  --command adk `
  --args "web,--host,0.0.0.0,--port,8080" `
  --set-env-vars "GOOGLE_GENAI_USE_VERTEXAI=1,GOOGLE_CLOUD_PROJECT=chromatic-hue-477018-u1,GOOGLE_CLOUD_LOCATION=europe-southwest1,ROOT_AGENT_MODEL=gemini-2.5-flash,ANALYTICS_AGENT_MODEL=gemini-2.5-flash,BIGQUERY_AGENT_MODEL=gemini-2.5-flash,BASELINE_NL2SQL_MODEL=gemini-2.5-flash,CHASE_NL2SQL_MODEL=gemini-2.5-flash,BQML_AGENT_MODEL=gemini-2.5-flash,BQ_COMPUTE_PROJECT_ID=chromatic-hue-477018-u1,BQ_DATA_PROJECT_ID=chromatic-hue-477018-u1,BQ_DATASET_ID=housing_prices,NL2SQL_METHOD=BASELINE,CODE_INTERPRETER_EXTENSION_NAME=,BQML_RAG_CORPUS_NAME=projects/442062627995/locations/europe-southwest1/ragCorpora/6917529027641081856,LOG_DATASET_ID=agente_adk_bigquery_datascience,LOG_TABLE_ID=conversations"
```
