#!/usr/bin/env python3
"""
Script para exportar conversaciones completas desde BigQuery.
Este script replica la funcionalidad del botón de descarga de la interfaz web del ADK.
"""

import os
import json
import csv
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from google.cloud import bigquery
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class ConversationExporter:
    """Exporta conversaciones completas desde BigQuery."""
    
    def __init__(self):
        self.client = bigquery.Client()
        self.project_id = os.getenv("BQ_DATA_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")
        self.dataset_id = os.getenv("LOG_DATASET_ID") or os.getenv("BQ_DATASET_ID") or "agente_adk_bigquery_datascience"
        
    def get_conversation_summaries(self, 
                                 days_back: int = 7, 
                                 session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Obtiene resúmenes de conversaciones de los últimos N días."""
        table_ref = f"{self.project_id}.{self.dataset_id}.conversation_summaries"
        
        if session_id:
            query = f"""
            SELECT * FROM `{table_ref}`
            WHERE session_id = @session_id
            ORDER BY conversation_end DESC
            """
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("session_id", "STRING", session_id),
                ]
            )
        else:
            query = f"""
            SELECT * FROM `{table_ref}`
            WHERE conversation_end >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL @days DAY)
            ORDER BY conversation_end DESC
            """
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("days", "INTEGER", days_back),
                ]
            )
        
        try:
            query_job = self.client.query(query, job_config=job_config)
            results = [dict(row.items()) for row in query_job]
            return results
        except Exception as e:
            print(f"Error obteniendo resúmenes de conversaciones: {e}")
            return []
    
    def get_conversation_details(self, session_id: str) -> List[Dict[str, Any]]:
        """Obtiene todos los detalles de una conversación específica."""
        table_ref = f"{self.project_id}.{self.dataset_id}.agent_conversations"
        
        query = f"""
        SELECT * FROM `{table_ref}`
        WHERE session_id = @session_id
        ORDER BY timestamp ASC
        """
        
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("session_id", "STRING", session_id),
            ]
        )
        
        try:
            query_job = self.client.query(query, job_config=job_config)
            results = [dict(row.items()) for row in query_job]
            return results
        except Exception as e:
            print(f"Error obteniendo detalles de conversación: {e}")
            return []
    
    def export_conversation_to_csv(self, session_id: str, output_file: Optional[str] = None) -> str:
        """Exporta una conversación específica a CSV."""
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"conversation_{session_id}_{timestamp}.csv"
        
        # Get conversation details
        details = self.get_conversation_details(session_id)
        if not details:
            print(f"No se encontraron detalles para la sesión {session_id}")
            return ""
        
        # Write to CSV
        with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
            if details:
                fieldnames = details[0].keys()
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(details)
        
        print(f"Conversación exportada a {output_file}")
        return output_file
    
    def export_conversation_to_json(self, session_id: str, output_file: Optional[str] = None) -> str:
        """Exporta una conversación específica a JSON."""
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"conversation_{session_id}_{timestamp}.json"
        
        # Get conversation details
        details = self.get_conversation_details(session_id)
        if not details:
            print(f"No se encontraron detalles para la sesión {session_id}")
            return ""
        
        # Get conversation summary
        summaries = self.get_conversation_summaries(session_id=session_id)
        summary = summaries[0] if summaries else {}
        
        # Create complete conversation export
        export_data = {
            "session_id": session_id,
            "export_timestamp": datetime.now().isoformat(),
            "conversation_summary": summary,
            "conversation_details": details
        }
        
        # Write to JSON
        with open(output_file, 'w', encoding='utf-8') as jsonfile:
            json.dump(export_data, jsonfile, indent=2, ensure_ascii=False, default=str)
        
        print(f"Conversación exportada a {output_file}")
        return output_file
    
    def export_recent_conversations(self, days_back: int = 7, format: str = "csv") -> List[str]:
        """Exporta todas las conversaciones recientes."""
        summaries = self.get_conversation_summaries(days_back=days_back)
        exported_files = []
        
        for summary in summaries:
            session_id = summary.get("session_id")
            if session_id:
                if format.lower() == "csv":
                    output_file = self.export_conversation_to_csv(session_id)
                else:
                    output_file = self.export_conversation_to_json(session_id)
                
                if output_file:
                    exported_files.append(output_file)
        
        print(f"Se exportaron {len(exported_files)} conversaciones")
        return exported_files
    
    def create_conversation_report(self, session_id: str) -> Dict[str, Any]:
        """Crea un reporte detallado de una conversación."""
        details = self.get_conversation_details(session_id)
        summaries = self.get_conversation_summaries(session_id=session_id)
        summary = summaries[0] if summaries else {}
        
        # Analyze conversation
        user_messages = [d for d in details if d.get("event") == "tool_call" and d.get("user_message")]
        agent_responses = [d for d in details if d.get("event") == "tool_result" and d.get("response")]
        tools_used = list(set([d.get("tool") for d in details if d.get("tool")]))
        
        report = {
            "session_id": session_id,
            "conversation_summary": summary,
            "analysis": {
                "total_events": len(details),
                "user_messages": len(user_messages),
                "agent_responses": len(agent_responses),
                "tools_used": tools_used,
                "conversation_duration_ms": summary.get("total_latency_ms", 0),
                "models_used": summary.get("models_used", ""),
            },
            "timeline": [
                {
                    "timestamp": d.get("timestamp"),
                    "event": d.get("event"),
                    "agent": d.get("agent"),
                    "tool": d.get("tool"),
                    "user_input": d.get("user_input"),
                    "response": d.get("response"),
                    "latency_ms": d.get("latency_ms")
                }
                for d in details
            ]
        }
        
        return report


def main():
    """Función principal para demostrar el uso del exportador."""
    exporter = ConversationExporter()
    
    print("=== Exportador de Conversaciones ADK ===")
    print("1. Ver conversaciones recientes")
    print("2. Exportar conversación específica")
    print("3. Exportar todas las conversaciones recientes")
    
    choice = input("Selecciona una opción (1-3): ").strip()
    
    if choice == "1":
        days = int(input("Días hacia atrás (default 7): ") or "7")
        summaries = exporter.get_conversation_summaries(days_back=days)
        print(f"\nEncontradas {len(summaries)} conversaciones:")
        for summary in summaries[:10]:  # Show first 10
            print(f"- {summary.get('session_id')}: {summary.get('conversation_summary')}")
    
    elif choice == "2":
        session_id = input("Introduce el session_id: ").strip()
        format_choice = input("Formato (csv/json): ").strip().lower()
        
        if format_choice == "json":
            exporter.export_conversation_to_json(session_id)
        else:
            exporter.export_conversation_to_csv(session_id)
    
    elif choice == "3":
        days = int(input("Días hacia atrás (default 7): ") or "7")
        format_choice = input("Formato (csv/json): ").strip().lower()
        
        if format_choice == "json":
            exporter.export_recent_conversations(days_back=days, format="json")
        else:
            exporter.export_recent_conversations(days_back=days, format="csv")
    
    else:
        print("Opción no válida")


if __name__ == "__main__":
    main() 