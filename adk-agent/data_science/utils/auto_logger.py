#!/usr/bin/env python3
"""
Sistema de logging automático para conversaciones ADK.
Este módulo proporciona funcionalidades para logging automático y en tiempo real.
"""

import os
import time
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from google.cloud import bigquery
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from .logging_bq import (
    _client, 
    _target_table, 
    _target_conversation_table,
    get_or_create_session_id
)


class AutoLogger:
    """Sistema de logging automático para conversaciones ADK."""
    
    def __init__(self):
        self.client = _client()
        self.active_sessions = {}  # Track active sessions
        self.log_interval = int(os.getenv("LOG_INTERVAL_SECONDS", "30"))
        self.cleanup_interval = int(os.getenv("CLEANUP_INTERVAL_SECONDS", "300"))
        
    def start_session_tracking(self, session_id: str, initial_data: Dict[str, Any]):
        """Inicia el tracking de una nueva sesión."""
        self.active_sessions[session_id] = {
            "start_time": datetime.utcnow(),
            "last_activity": datetime.utcnow(),
            "data": initial_data,
            "message_count": 0,
            "tool_calls": 0
        }
        print(f"[AUTO-LOGGER] Started tracking session: {session_id}")
    
    def update_session_activity(self, session_id: str, event_data: Dict[str, Any]):
        """Actualiza la actividad de una sesión."""
        if session_id in self.active_sessions:
            self.active_sessions[session_id]["last_activity"] = datetime.utcnow()
            self.active_sessions[session_id]["message_count"] += 1
            
            if event_data.get("event") == "tool_call":
                self.active_sessions[session_id]["tool_calls"] += 1
    
    def get_inactive_sessions(self, timeout_minutes: int = 5) -> List[str]:
        """Obtiene sesiones inactivas basadas en timeout."""
        now = datetime.utcnow()
        timeout = timedelta(minutes=timeout_minutes)
        
        inactive = []
        for session_id, session_data in self.active_sessions.items():
            if now - session_data["last_activity"] > timeout:
                inactive.append(session_id)
        
        return inactive
    
    def cleanup_inactive_sessions(self):
        """Limpia sesiones inactivas y las marca como completadas."""
        inactive_sessions = self.get_inactive_sessions()
        
        for session_id in inactive_sessions:
            try:
                # Get final conversation data
                session_data = self.active_sessions[session_id]
                
                # Create conversation summary
                summary = {
                    "session_id": session_id,
                    "conversation_start": session_data["start_time"],
                    "conversation_end": session_data["last_activity"],
                    "total_messages": session_data["message_count"],
                    "total_tool_calls": session_data["tool_calls"],
                    "conversation_summary": f"Session with {session_data['message_count']} messages and {session_data['tool_calls']} tool calls"
                }
                
                # Log to conversation summaries table
                self._log_conversation_summary(summary)
                
                # Remove from active sessions
                del self.active_sessions[session_id]
                
                print(f"[AUTO-LOGGER] Completed and logged session: {session_id}")
                
            except Exception as e:
                print(f"[AUTO-LOGGER] Error cleaning up session {session_id}: {e}")
    
    def _log_conversation_summary(self, summary: Dict[str, Any]):
        """Logs conversation summary to BigQuery."""
        try:
            table_ref = _target_conversation_table()
            
            row = {
                "timestamp": datetime.utcnow().isoformat(timespec="seconds") + "Z",
                "session_id": summary["session_id"],
                "conversation_start": summary["conversation_start"].isoformat(timespec="seconds") + "Z",
                "conversation_end": summary["conversation_end"].isoformat(timespec="seconds") + "Z",
                "total_messages": summary["total_messages"],
                "user_messages": "[]",  # Placeholder
                "agent_responses": "[]",  # Placeholder
                "tools_used": "[]",  # Placeholder
                "final_response": summary["conversation_summary"],
                "conversation_summary": summary["conversation_summary"],
                "total_latency_ms": 0.0,
                "models_used": "[]"
            }
            
            self.client.insert_rows_json(table_ref, [row], ignore_unknown_values=True)
            
        except Exception as e:
            print(f"[AUTO-LOGGER] Failed to log conversation summary: {e}")
    
    async def run_cleanup_loop(self):
        """Ejecuta el loop de limpieza en background."""
        while True:
            try:
                self.cleanup_inactive_sessions()
                await asyncio.sleep(self.cleanup_interval)
            except Exception as e:
                print(f"[AUTO-LOGGER] Error in cleanup loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error
    
    def start_background_cleanup(self):
        """Inicia el proceso de limpieza en background."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            loop.run_until_complete(self.run_cleanup_loop())
        except KeyboardInterrupt:
            print("[AUTO-LOGGER] Cleanup loop stopped")
        finally:
            loop.close()


class ConversationMonitor:
    """Monitorea conversaciones en tiempo real desde BigQuery."""
    
    def __init__(self):
        self.client = _client()
        self.project_id = os.getenv("BQ_DATA_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")
        self.dataset_id = os.getenv("LOG_DATASET_ID") or os.getenv("BQ_DATASET_ID") or "agente_adk_bigquery_datascience"
        self.last_check = datetime.utcnow()
    
    def get_new_conversations(self, minutes_back: int = 5) -> List[Dict[str, Any]]:
        """Obtiene conversaciones nuevas desde la última verificación."""
        table_ref = f"{self.project_id}.{self.dataset_id}.agent_conversations"
        
        query = f"""
        SELECT DISTINCT session_id, 
               MIN(timestamp) as first_event,
               MAX(timestamp) as last_event,
               COUNT(*) as event_count
        FROM `{table_ref}`
        WHERE timestamp >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL @minutes MINUTE)
        GROUP BY session_id
        ORDER BY last_event DESC
        """
        
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("minutes", "INTEGER", minutes_back),
            ]
        )
        
        try:
            query_job = self.client.query(query, job_config=job_config)
            results = [dict(row.items()) for row in query_job]
            
            # Filter only new conversations since last check
            new_conversations = []
            for result in results:
                last_event = datetime.fromisoformat(result["last_event"].replace("Z", "+00:00"))
                if last_event > self.last_check:
                    new_conversations.append(result)
            
            self.last_check = datetime.utcnow()
            return new_conversations
            
        except Exception as e:
            print(f"[MONITOR] Error getting new conversations: {e}")
            return []
    
    def monitor_conversations(self, callback_func=None):
        """Monitorea conversaciones continuamente."""
        print("[MONITOR] Starting conversation monitoring...")
        
        while True:
            try:
                new_conversations = self.get_new_conversations()
                
                if new_conversations:
                    print(f"[MONITOR] Found {len(new_conversations)} new conversations")
                    
                    for conv in new_conversations:
                        session_id = conv["session_id"]
                        print(f"[MONITOR] New conversation: {session_id} ({conv['event_count']} events)")
                        
                        if callback_func:
                            callback_func(session_id, conv)
                
                time.sleep(30)  # Check every 30 seconds
                
            except KeyboardInterrupt:
                print("[MONITOR] Monitoring stopped")
                break
            except Exception as e:
                print(f"[MONITOR] Error in monitoring loop: {e}")
                time.sleep(60)


def create_auto_logger_service():
    """Crea y configura el servicio de auto-logging."""
    auto_logger = AutoLogger()
    
    # Start background cleanup
    import threading
    cleanup_thread = threading.Thread(target=auto_logger.start_background_cleanup, daemon=True)
    cleanup_thread.start()
    
    return auto_logger


def main():
    """Función principal para testing."""
    print("=== Auto Logger Service ===")
    print("1. Start auto logger service")
    print("2. Monitor conversations")
    print("3. Test session tracking")
    
    choice = input("Select option (1-3): ").strip()
    
    if choice == "1":
        auto_logger = create_auto_logger_service()
        print("Auto logger service started. Press Ctrl+C to stop.")
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("Service stopped")
    
    elif choice == "2":
        monitor = ConversationMonitor()
        monitor.monitor_conversations()
    
    elif choice == "3":
        auto_logger = AutoLogger()
        
        # Test session tracking
        test_session = "test_session_123"
        auto_logger.start_session_tracking(test_session, {"test": "data"})
        
        # Simulate activity
        for i in range(3):
            auto_logger.update_session_activity(test_session, {
                "event": "tool_call",
                "tool": f"test_tool_{i}"
            })
            time.sleep(2)
        
        print("Test completed. Check logs for session completion.")
    
    else:
        print("Invalid option")


if __name__ == "__main__":
    main() 