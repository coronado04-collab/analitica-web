# Sistema de Logging Automático para ADK

Este sistema permite guardar automáticamente todas las conversaciones del ADK en BigQuery, replicando la funcionalidad del botón de descarga de la interfaz web.

## 🚀 Características

- **Logging automático**: Captura todas las interacciones en tiempo real
- **Resúmenes de conversación**: Crea resúmenes completos de cada sesión
- **Exportación**: Permite exportar conversaciones en CSV o JSON
- **Monitoreo en tiempo real**: Sistema de monitoreo continuo de conversaciones
- **Integración nativa**: Se integra directamente con el ADK usando callbacks

## 📊 Estructura de Datos

### Tabla: `agent_conversations` (logs detallados)
- `timestamp`: Timestamp del evento
- `session_id`: ID único de la sesión
- `event`: Tipo de evento (tool_call, tool_result, etc.)
- `agent`: Agente que ejecutó la acción
- `tool`: Herramienta utilizada
- `user_input`: Input del usuario
- `response`: Respuesta del agente
- `extra`: Información adicional
- `user_message`: Mensaje del usuario
- `model`: Modelo utilizado
- `latency_ms`: Latencia en milisegundos

### Tabla: `conversation_summaries` (resúmenes de conversación)
- `timestamp`: Timestamp del resumen
- `session_id`: ID único de la sesión
- `conversation_start`: Inicio de la conversación
- `conversation_end`: Fin de la conversación
- `total_messages`: Total de mensajes
- `user_messages`: Array de mensajes del usuario
- `agent_responses`: Array de respuestas del agente
- `tools_used`: Array de herramientas utilizadas
- `final_response`: Respuesta final
- `conversation_summary`: Resumen de la conversación
- `total_latency_ms`: Latencia total
- `models_used`: Array de modelos utilizados

## 🔧 Configuración

### Variables de Entorno

```bash
# BigQuery
BQ_DATA_PROJECT_ID=tu-proyecto
BQ_COMPUTE_PROJECT_ID=tu-proyecto
BQ_DATASET_ID=agente_adk_bigquery_datascience
LOG_DATASET_ID=agente_adk_bigquery_datascience

# Logging
LOG_BQ_DEBUG=1  # Para debugging
LOG_TABLE_ID=agent_conversations
CONVERSATION_LOG_TABLE_ID=conversation_summaries

# Auto-logging
LOG_INTERVAL_SECONDS=30
CLEANUP_INTERVAL_SECONDS=300
```

### Instalación

```bash
# Instalar dependencias
pip install google-cloud-bigquery python-dotenv

# Configurar autenticación
gcloud auth application-default login
```

## 📝 Uso

### 1. Logging Automático (Recomendado)

El sistema se activa automáticamente cuando usas el ADK. Solo necesitas:

```python
# El agente ya tiene configurados los callbacks
from data_science.agent import root_agent

# Los logs se guardan automáticamente en cada interacción
response = await root_agent.generate_content_async("Tu pregunta aquí")
```

### 2. Exportar Conversaciones

```python
from data_science.utils.export_conversations import ConversationExporter

exporter = ConversationExporter()

# Exportar conversación específica
exporter.export_conversation_to_csv("session_id_123")
exporter.export_conversation_to_json("session_id_123")

# Exportar conversaciones recientes
exporter.export_recent_conversations(days_back=7, format="csv")
```

### 3. Monitoreo en Tiempo Real

```python
from data_science.utils.auto_logger import ConversationMonitor

monitor = ConversationMonitor()

def on_new_conversation(session_id, conv_data):
    print(f"Nueva conversación: {session_id}")

monitor.monitor_conversations(callback_func=on_new_conversation)
```

### 4. Servicio de Auto-Logging

```python
from data_science.utils.auto_logger import create_auto_logger_service

# Crear servicio que corre en background
auto_logger = create_auto_logger_service()

# El servicio automáticamente:
# - Trackea sesiones activas
# - Detecta sesiones inactivas
# - Crea resúmenes de conversación
# - Limpia sesiones completadas
```

## 🎯 Casos de Uso

### Caso 1: Logging Automático Completo
```python
# No necesitas hacer nada extra
# El sistema captura automáticamente:
# - Cada interacción del usuario
# - Cada respuesta del agente
# - Cada herramienta utilizada
# - Resumen completo de la conversación
```

### Caso 2: Exportación Manual
```python
# Para obtener logs como en la interfaz web
exporter = ConversationExporter()

# Obtener conversación específica
csv_file = exporter.export_conversation_to_csv("session_id")
json_file = exporter.export_conversation_to_json("session_id")

# Obtener todas las conversaciones recientes
files = exporter.export_recent_conversations(days_back=1)
```

### Caso 3: Análisis de Conversaciones
```python
# Crear reporte detallado
report = exporter.create_conversation_report("session_id")

print(f"Total eventos: {report['analysis']['total_events']}")
print(f"Mensajes del usuario: {report['analysis']['user_messages']}")
print(f"Herramientas utilizadas: {report['analysis']['tools_used']}")
```

## 🔍 Consultas BigQuery Útiles

### Ver todas las conversaciones
```sql
SELECT * FROM `proyecto.dataset.conversation_summaries`
ORDER BY conversation_end DESC
LIMIT 100
```

### Buscar conversaciones por fecha
```sql
SELECT * FROM `proyecto.dataset.conversation_summaries`
WHERE conversation_end >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
```

### Analizar uso de herramientas
```sql
SELECT 
  tools_used,
  COUNT(*) as usage_count
FROM `proyecto.dataset.conversation_summaries`
GROUP BY tools_used
ORDER BY usage_count DESC
```

### Ver conversaciones largas
```sql
SELECT 
  session_id,
  total_messages,
  total_latency_ms,
  conversation_summary
FROM `proyecto.dataset.conversation_summaries`
WHERE total_messages > 10
ORDER BY total_messages DESC
```

## 🚨 Troubleshooting

### Problema: No se crean las tablas
```bash
# Verificar permisos
gcloud auth application-default login
gcloud config set project TU_PROYECTO

# Verificar variables de entorno
echo $BQ_DATA_PROJECT_ID
echo $BQ_DATASET_ID
```

### Problema: Logs no se guardan
```bash
# Activar debug
export LOG_BQ_DEBUG=1

# Verificar conexión a BigQuery
python -c "from google.cloud import bigquery; print('OK')"
```

### Problema: Callbacks no funcionan
```python
# Verificar que el agente tenga los callbacks configurados
print(root_agent.before_agent_callback)
print(root_agent.after_agent_callback)
```

## 📈 Monitoreo y Métricas

### Métricas Automáticas
- Total de conversaciones por día
- Duración promedio de conversaciones
- Herramientas más utilizadas
- Modelos más utilizados
- Latencia promedio

### Alertas Recomendadas
- Conversaciones que fallan
- Latencia alta
- Errores de BigQuery
- Sesiones muy largas

## 🔒 Seguridad

- Los logs nunca contienen información sensible del usuario
- Las respuestas se truncan para evitar logs muy grandes
- El sistema es "best-effort" y nunca rompe el agente
- Los permisos de BigQuery se heredan del contexto de ejecución

## 🚀 Despliegue en Cloud Run

Para desplegar con logging automático:

```bash
# El sistema ya está integrado en el Dockerfile
# Solo asegúrate de tener las variables de entorno correctas

gcloud run deploy data-science-agent \
  --set-env-vars LOG_BQ_DEBUG=1 \
  --set-env-vars BQ_DATA_PROJECT_ID=tu-proyecto \
  --set-env-vars BQ_DATASET_ID=agente_adk_bigquery_datascience
```

## 📚 Referencias

- [Google Cloud BigQuery](https://cloud.google.com/bigquery)
- [ADK Callbacks](https://github.com/google/adk)
- [BigQuery Schema](https://cloud.google.com/bigquery/docs/schemas)

---

**Nota**: Este sistema replica completamente la funcionalidad del botón de descarga de la interfaz web del ADK, pero de forma automática y en tiempo real. 