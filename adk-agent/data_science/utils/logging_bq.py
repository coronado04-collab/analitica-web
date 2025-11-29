import os
import uuid
import datetime as dt
from typing import Any, Dict, Optional, List

from google.cloud import bigquery


_bq_client: Optional[bigquery.Client] = None
_table_ready: bool = False
_conversation_logs_table_ready: bool = False


def _client() -> bigquery.Client:
    global _bq_client
    if _bq_client is None:
        project = os.getenv("BQ_COMPUTE_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")
        _bq_client = bigquery.Client(project=project)
    return _bq_client


def _target_table() -> str:
    data_project = os.getenv("BQ_DATA_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")
    dataset = os.getenv("LOG_DATASET_ID") or os.getenv("BQ_DATASET_ID") or "agente_adk_bigquery_datascience"
    table = os.getenv("LOG_TABLE_ID") or "agent_conversations"
    return f"{data_project}.{dataset}.{table}"


def _target_conversation_table() -> str:
    data_project = os.getenv("BQ_DATA_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")
    dataset = os.getenv("LOG_DATASET_ID") or os.getenv("BQ_DATASET_ID") or "agente_adk_bigquery_datascience"
    table = os.getenv("CONVERSATION_LOG_TABLE_ID") or "conversation_summaries"
    return f"{data_project}.{dataset}.{table}"


def _ensure_table_exists() -> None:
    global _table_ready
    if _table_ready:
        return
    client = _client()
    table_ref = _target_table()
    dataset_ref = ".".join(table_ref.split(".")[:2])
    # Create dataset if missing
    try:
        client.get_dataset(dataset_ref)
    except Exception:
        # create_dataset expects a Dataset or DatasetReference, not a string
        dataset = bigquery.Dataset(dataset_ref)
        client.create_dataset(dataset, exists_ok=True)

    # Create table if missing
    try:
        client.get_table(table_ref)
    except Exception:
        schema = [
            bigquery.SchemaField("timestamp", "TIMESTAMP"),
            bigquery.SchemaField("session_id", "STRING"),
            bigquery.SchemaField("event", "STRING"),
            bigquery.SchemaField("agent", "STRING"),
            bigquery.SchemaField("tool", "STRING"),
            bigquery.SchemaField("user_input", "STRING"),
            bigquery.SchemaField("response", "STRING"),
            bigquery.SchemaField("extra", "STRING"),
            # New optional fields
            bigquery.SchemaField("user_message", "STRING"),
            bigquery.SchemaField("model", "STRING"),
            bigquery.SchemaField("latency_ms", "FLOAT"),
        ]
        table = bigquery.Table(table_ref, schema=schema)
        client.create_table(table)
    else:
        # Ensure new columns exist (schema evolution: add nullable fields)
        table = client.get_table(table_ref)
        existing = {f.name for f in table.schema}
        desired = [
            bigquery.SchemaField("user_message", "STRING"),
            bigquery.SchemaField("model", "STRING"),
            bigquery.SchemaField("latency_ms", "FLOAT"),
        ]
        to_add = [f for f in desired if f.name not in existing]
        if to_add:
            new_schema = list(table.schema) + to_add
            table.schema = new_schema
            client.update_table(table, ["schema"])
    _table_ready = True


def _ensure_conversation_table_exists() -> None:
    global _conversation_logs_table_ready
    if _conversation_logs_table_ready:
        return
    client = _client()
    table_ref = _target_conversation_table()
    dataset_ref = ".".join(table_ref.split(".")[:2])
    
    # Create dataset if missing
    try:
        client.get_dataset(dataset_ref)
    except Exception:
        dataset = bigquery.Dataset(dataset_ref)
        client.create_dataset(dataset, exists_ok=True)

    # Create conversation summary table if missing
    try:
        client.get_table(table_ref)
    except Exception:
        schema = [
            bigquery.SchemaField("timestamp", "TIMESTAMP"),
            bigquery.SchemaField("session_id", "STRING"),
            bigquery.SchemaField("conversation_start", "TIMESTAMP"),
            bigquery.SchemaField("conversation_end", "TIMESTAMP"),
            bigquery.SchemaField("total_messages", "INTEGER"),
            bigquery.SchemaField("user_messages", "STRING"),  # JSON array of user messages
            bigquery.SchemaField("agent_responses", "STRING"),  # JSON array of agent responses
            bigquery.SchemaField("tools_used", "STRING"),  # JSON array of tools used
            bigquery.SchemaField("final_response", "STRING"),
            bigquery.SchemaField("conversation_summary", "STRING"),
            bigquery.SchemaField("total_latency_ms", "FLOAT"),
            bigquery.SchemaField("models_used", "STRING"),  # JSON array of models used
        ]
        table = bigquery.Table(table_ref, schema=schema)
        client.create_table(table)
    _conversation_logs_table_ready = True


def get_or_create_session_id(state: Dict[str, Any]) -> str:
    sid = state.get("session_id")
    if not sid:
        sid = str(uuid.uuid4())
        state["session_id"] = sid
        # Initialize conversation tracking
        state["conversation_start"] = dt.datetime.utcnow()
        state["conversation_messages"] = []
        state["conversation_tools"] = []
        state["conversation_models"] = []
        state["conversation_latency"] = 0.0
    return sid


def log_event(
    state: Dict[str, Any],
    *,
    event: str,
    agent: Optional[str] = None,
    tool: Optional[str] = None,
    user_input: Optional[str] = None,
    response: Optional[str] = None,
    extra: Optional[str] = None,
    user_message: Optional[str] = None,
    model: Optional[str] = None,
    latency_ms: Optional[float] = None,
) -> None:
    try:
        _ensure_table_exists()
        session_id = get_or_create_session_id(state)
        
        # Track conversation data
        # Record any explicit user message as a user turn
        if user_message:
            state["conversation_messages"].append({
                "timestamp": dt.datetime.utcnow().isoformat(),
                "type": "user",
                "message": user_message,
                "agent": agent or "root"
            })
        # Record agent responses both from tools and root agent
        if response and (event == "tool_result" or event == "agent_response"):
            state["conversation_messages"].append({
                "timestamp": dt.datetime.utcnow().isoformat(),
                "type": "agent",
                "message": response[:1000],  # Truncate long responses
                "agent": agent or "root"
            })
        
        if tool and tool not in state["conversation_tools"]:
            state["conversation_tools"].append(tool)
        
        if model and model not in state["conversation_models"]:
            state["conversation_models"].append(model)
        
        if latency_ms:
            state["conversation_latency"] += latency_ms
        
        row = {
            "timestamp": dt.datetime.utcnow().isoformat(timespec="seconds") + "Z",
            "session_id": session_id,
            "event": event,
            "agent": agent or state.get("current_agent") or "root",
            "tool": tool or "",
            "user_input": user_input or "",
            "response": response or "",
            "extra": extra or "",
            "user_message": user_message or "",
            "model": model or "",
            "latency_ms": float(latency_ms) if latency_ms is not None else None,
        }
        # Allow inserts to succeed even if table schema lags behind code
        _client().insert_rows_json(_target_table(), [row], ignore_unknown_values=True)
    except Exception as e:
        # Best-effort logging; never break the agent. Enable debug by LOG_BQ_DEBUG=1
        if os.getenv("LOG_BQ_DEBUG") == "1":
            try:
                print(f"[BQ-LOGGING] Failed to log event to {_target_table()}: {e}")
            except Exception:
                # Avoid any secondary failures
                pass


def log_conversation_summary(state: Dict[str, Any], final_response: str) -> None:
    """Log a complete conversation summary to BigQuery."""
    try:
        _ensure_conversation_table_exists()
        session_id = get_or_create_session_id(state)
        
        # Get conversation data from state
        conversation_start = state.get("conversation_start")
        conversation_end = dt.datetime.utcnow()
        total_messages = len(state.get("conversation_messages", []))
        user_messages = [msg["message"] for msg in state.get("conversation_messages", []) if msg["type"] == "user"]
        agent_responses = [msg["message"] for msg in state.get("conversation_messages", []) if msg["type"] == "agent"]
        tools_used = state.get("conversation_tools", [])
        models_used = state.get("conversation_models", [])
        total_latency = state.get("conversation_latency", 0.0)
        
        # Create conversation summary
        conversation_summary = f"Conversation with {total_messages} messages using {len(tools_used)} tools"
        
        row = {
            "timestamp": conversation_end.isoformat(timespec="seconds") + "Z",
            "session_id": session_id,
            "conversation_start": conversation_start.isoformat(timespec="seconds") + "Z" if conversation_start else None,
            "conversation_end": conversation_end.isoformat(timespec="seconds") + "Z",
            "total_messages": total_messages,
            "user_messages": str(user_messages),  # Convert to string for BigQuery
            "agent_responses": str(agent_responses),
            "tools_used": str(tools_used),
            "final_response": final_response[:2000],  # Truncate very long responses
            "conversation_summary": conversation_summary,
            "total_latency_ms": total_latency,
            "models_used": str(models_used),
        }
        
        _client().insert_rows_json(_target_conversation_table(), [row], ignore_unknown_values=True)
        
        if os.getenv("LOG_BQ_DEBUG") == "1":
            print(f"[BQ-LOGGING] Logged conversation summary for session {session_id}")
            
    except Exception as e:
        if os.getenv("LOG_BQ_DEBUG") == "1":
            try:
                print(f"[BQ-LOGGING] Failed to log conversation summary: {e}")
            except Exception:
                pass


def get_conversation_logs(session_id: str, limit: int = 100) -> List[Dict[str, Any]]:
    """Retrieve conversation logs for a specific session."""
    try:
        _ensure_table_exists()
        query = f"""
        SELECT * FROM `{_target_table()}`
        WHERE session_id = @session_id
        ORDER BY timestamp DESC
        LIMIT @limit
        """
        
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("session_id", "STRING", session_id),
                bigquery.ScalarQueryParameter("limit", "INTEGER", limit),
            ]
        )
        
        query_job = _client().query(query, job_config=job_config)
        results = [dict(row.items()) for row in query_job]
        return results
        
    except Exception as e:
        if os.getenv("LOG_BQ_DEBUG") == "1":
            print(f"[BQ-LOGGING] Failed to retrieve conversation logs: {e}")
        return []
