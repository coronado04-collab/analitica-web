# Data Science Multi‑Agent (BigQuery + BQML + NL2SQL + NL2Py)

Guía reproducible (copiar / pegar) para ejecutar localmente y desplegar la UI en Cloud Run usando Google ADK sin depender de Docker local (usa Cloud Build). Incluye cómo evitar que en la UI aparezcan directorios internos como `sub_agents` o `utils`.

## 0. Entorno virtual (PowerShell, recomendado)
Antes de instalar dependencias, crea y activa un virtual env en la raíz de este paquete (`data-science/`).

```powershell
# Crear venv (usa Python 3.12 si lo tienes)
# py -3.12 -m venv .venv  # si falla, prueba: python -m venv .venv

# (Opcional) Si PowerShell bloquea scripts, ejecuta y vuelve a activar:
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
.\.venv\Scripts\Activate.ps1

# (Opcional) Actualiza pip
python -m pip install -U pip
```

## 1. Activar APIs (una sola vez)
```powershell
gcloud services enable aiplatform.googleapis.com bigquery.googleapis.com run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com
```

## 2. Variables de entorno (PowerShell)
```powershell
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

# Opcional
# $env:BQML_RAG_CORPUS_NAME = 'projects/<p>/locations/europe-west1/ragCorpora/<id>'
# $env:CODE_INTERPRETER_EXTENSION_NAME = 'projects/<p>/locations/europe-west1/extensions/<id>'

gcloud config set project $env:GOOGLE_CLOUD_PROJECT
```

## 3. Cargar datos de ejemplo en BigQuery
```powershell
python data_science\utils\create_bq_table.py
```

## 4. (Opcional) Crear corpus RAG BQML
```powershell
python data_science\utils\reference_guide_RAG.py
```


## 5. Ejecución local (UI ADK)
```powershell
# Activa virtual env
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
.\.venv\Scripts\Activate.ps1

pip install -e .
# Opción A (oculta sub_agents y utils):
adk web
# Opción B (muestra todos los submódulos):
# adk web data_science
```
Nota: llamar con el archivo `agent.py` limita la lista a un único agente raíz.

## 6. Repositorio de Artifact Registry (una vez)
```powershell
gcloud artifacts repositories create agents --repository-format=DOCKER --location=europe-west1 --description="Agents images" || echo "ya existe"
```

## 7. Dockerfile para UI en Cloud Run (layout /app/apps)
Para ocultar directorios internos en la UI sin pasar explícitamente `agent.py`, usamos un layout donde sólo existe un paquete de primer nivel dentro de `/app/apps`.

`python/agents/data-science/Dockerfile` (ya incluido):
```dockerfile
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /app/apps
COPY data_science /app/apps/data_science
RUN pip install --no-cache-dir -r /app/apps/data_science/requirements.txt && pip cache purge || true
EXPOSE 8080
WORKDIR /app/apps
CMD ["adk", "web", "--host", "0.0.0.0", "--port", "8080"]
```
Al ejecutar `adk web` desde `/app/apps`, sólo aparece `data_science` (sus subcarpetas ya no son paquetes hermanos). 

## 8. Build (Cloud Build) + Push + Despliegue Cloud Run
Si quieres construir desde la raíz del monorepo usando el Dockerfile de la subcarpeta:
```powershell
gcloud builds submit agent-data-science `
    --tag europe-west1-docker.pkg.dev/$env:GOOGLE_CLOUD_PROJECT/agents/data-science-ui:apps

gcloud run deploy data-science-ui `
    --image europe-west1-docker.pkg.dev/$env:GOOGLE_CLOUD_PROJECT/agents/data-science-ui:apps `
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
    --set-env-vars NL2SQL_METHOD=$env:NL2SQL_METHOD
```

### 9.1. Permisos de ejecución (Vertex AI y BigQuery)
La primera invocación crea/usa el Code Interpreter de Vertex AI. Si ves 403 `aiplatform.extensions.import denied`, asigna roles a la service account de Cloud Run (por defecto: `<PROJECT_NUMBER>-compute@developer.gserviceaccount.com`).

```powershell
$PROJECT_NUMBER = (gcloud projects describe $env:GOOGLE_CLOUD_PROJECT --format "value(projectNumber)")
$RUN_SA = "$PROJECT_NUMBER-compute@developer.gserviceaccount.com"

gcloud projects add-iam-policy-binding $env:GOOGLE_CLOUD_PROJECT `
    --member serviceAccount:$RUN_SA `
    --role roles/aiplatform.admin --condition=None

gcloud projects add-iam-policy-binding $env:GOOGLE_CLOUD_PROJECT `
    --member serviceAccount:$RUN_SA `
    --role roles/bigquery.user --condition=None

gcloud projects add-iam-policy-binding $env:GOOGLE_CLOUD_PROJECT `
    --member serviceAccount:$RUN_SA `
    --role roles/bigquery.dataViewer --condition=None
```
Nota: en producción reduce privilegios si lo deseas (p.ej., `roles/aiplatform.user` + roles específicos de extensiones) y/o usa una service account dedicada en Cloud Run.
El `--command/--args` garantiza que, aunque el servicio ya existiera con otra configuración previa, se use el modo sin argumento de path (aprovechando el WORKDIR) y así se oculte contenido interno.

### 9.2. Permisos BQML (crear modelos)
Para poder ejecutar CREATE MODEL / ML.FORECAST en BigQuery desde Cloud Run, concede a la service account de ejecución los roles necesarios:

```powershell
$PROJECT_NUMBER = (gcloud projects describe $env:GOOGLE_CLOUD_PROJECT --format "value(projectNumber)")
$RUN_SA = "$PROJECT_NUMBER-compute@developer.gserviceaccount.com"

# Permiso para modificar datos y crear modelos en BigQuery
gcloud projects add-iam-policy-binding $env:GOOGLE_CLOUD_PROJECT `
    --member serviceAccount:$RUN_SA `
    --role roles/bigquery.dataEditor

# Permiso para lanzar jobs de BigQuery
gcloud projects add-iam-policy-binding $env:GOOGLE_CLOUD_PROJECT `
    --member serviceAccount:$RUN_SA `
    --role roles/bigquery.jobUser
```

Nota: si prefieres mínimo privilegio, en lugar de roles a nivel de proyecto, puedes otorgar permisos sólo en el dataset `agente_adk_bigquery_datascience` desde la consola (IAM del dataset) o usando IAM del recurso.

Si más tarde sólo cambias variables (no código) puedes redeplegar sin reconstruir (mantén los flags separados):
```powershell
gcloud run deploy data-science-ui `
    --image europe-west1-docker.pkg.dev/$env:GOOGLE_CLOUD_PROJECT/agents/data-science-ui:apps `
    --region $env:GOOGLE_CLOUD_LOCATION `
    --allow-unauthenticated `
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
    --set-env-vars NL2SQL_METHOD=$env:NL2SQL_METHOD
```
Abre la URL; si ves caché de UI antigua, fuerza recarga (Ctrl+Shift+R).

## 10. Cambiar modelos o dataset
Simplemente ajusta variables y redepliega (usa siempre el mismo `--command/--args` para mantener la UI limpia). Ver ejemplo arriba.

## 11. Tests
```powershell
pip install -e .[dev]
pytest tests
```

## 12. Troubleshooting
| Problema | Causa | Acción |
|----------|-------|--------|
| UI muestra `sub_agents` y `utils` | Se ejecuta en directorio con varios paquetes de primer nivel | Usar layout `/app/apps` + `adk web` sin path o pasar explícitamente `agent.py` |
| BigQuery permisos | SA runtime sin roles | Añadir roles: bigquery.user, bigquery.dataViewer |
| Model not found / el bot no responde y ves `ValidationError for LlmAgent` | Variables concatenadas por `--set-env-vars` en PowerShell | Redeploy usando flags separados (arriba) y verifica envs del servicio: `gcloud run services describe data-science-ui --region $env:GOOGLE_CLOUD_LOCATION --format "value(spec.template.spec.containers[0].env)"` |
| 403 `aiplatform.extensions.import denied` | Falta de permisos Vertex AI en la SA de Cloud Run | Ejecuta el paso 9.1 para conceder `roles/aiplatform.admin` (o mínimos equivalentes) y vuelve a intentar |
| Inicio lento | Primera descarga libs | Esperar / aumentar timeout |

## 13. Limpieza
```powershell
gcloud run services delete data-science-ui --region $env:GOOGLE_CLOUD_LOCATION
gcloud artifacts docker images delete europe-west1-docker.pkg.dev/$env:GOOGLE_CLOUD_PROJECT/agents/data-science-ui:latest --quiet
```

## 14. Notas
Ejemplo educativo; añadir seguridad, observabilidad y control de costes antes de producción.

---
Si necesitas volver a mostrar todos los submódulos, puedes: (a) usar `adk web data_science` localmente, o (b) cambiar la imagen para que ejecute `adk web /app/apps/data_science` directamente.
