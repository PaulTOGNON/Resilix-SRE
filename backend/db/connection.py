import sys
import logging
import json
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime
from backend.config import settings

logger = logging.getLogger("resilix.db")
logging.basicConfig(level=logging.INFO)

# In-memory storage for offline / local demo fallback when DB connection is not present
_IN_MEMORY_INCIDENTS: Dict[str, Dict[str, Any]] = {}
_IN_MEMORY_MEMORIES: List[Dict[str, Any]] = []
_IN_MEMORY_AUDIT_LOGS: List[Dict[str, Any]] = []

USE_MOCK_DB = False

def check_db_connection() -> bool:
    global USE_MOCK_DB
    try:
        import psycopg
        conn = psycopg.connect(settings.DATABASE_URL, connect_timeout=3)
        conn.close()
        logger.info("Successfully connected to CockroachDB cluster.")
        USE_MOCK_DB = False
        return True
    except Exception as e:
        logger.warning(f"Could not connect to CockroachDB cluster ({e}). Operating with resilient In-Memory CockroachDB Memory Engine.")
        USE_MOCK_DB = True
        return False

def init_db():
    if check_db_connection():
        try:
            import psycopg
            with psycopg.connect(settings.DATABASE_URL) as conn:
                with conn.cursor() as cur:
                    with open("backend/db/schema.sql", "r") as f:
                        schema_sql = f.read()
                    cur.execute(schema_sql)
                    conn.commit()
            logger.info("CockroachDB schema initialized successfully.")
        except Exception as e:
            logger.error(f"Error initializing CockroachDB schema: {e}")
            global USE_MOCK_DB
            USE_MOCK_DB = True

class IncidentRepository:
    @staticmethod
    def create_incident(title: str, severity: str, affected_service: str, error_signature: str, metrics: Dict[str, Any]) -> str:
        incident_id = str(uuid.uuid4())
        created_at = datetime.utcnow().isoformat()
        if not USE_MOCK_DB:
            try:
                import psycopg
                with psycopg.connect(settings.DATABASE_URL) as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO incidents (incident_id, title, status, severity, affected_service, error_signature, metrics_snapshot, created_at)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                            """,
                            (incident_id, title, "TRIGGERED", severity, affected_service, error_signature, json.dumps(metrics), created_at)
                        )
                        conn.commit()
                return incident_id
            except Exception as e:
                logger.error(f"DB Error create_incident: {e}")

        # Fallback in-memory
        _IN_MEMORY_INCIDENTS[incident_id] = {
            "incident_id": incident_id,
            "title": title,
            "status": "TRIGGERED",
            "severity": severity,
            "affected_service": affected_service,
            "error_signature": error_signature,
            "metrics_snapshot": metrics,
            "created_at": created_at,
            "resolved_at": None
        }
        return incident_id

    @staticmethod
    def update_incident_status(incident_id: str, status: str) -> bool:
        resolved_at = datetime.utcnow().isoformat() if status in ["RESOLVED", "MITIGATED"] else None
        if not USE_MOCK_DB:
            try:
                import psycopg
                with psycopg.connect(settings.DATABASE_URL) as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            "UPDATE incidents SET status = %s, resolved_at = %s WHERE incident_id = %s",
                            (status, resolved_at, incident_id)
                        )
                        conn.commit()
                return True
            except Exception as e:
                logger.error(f"DB Error update_incident_status: {e}")

        if incident_id in _IN_MEMORY_INCIDENTS:
            _IN_MEMORY_INCIDENTS[incident_id]["status"] = status
            if resolved_at:
                _IN_MEMORY_INCIDENTS[incident_id]["resolved_at"] = resolved_at
            return True
        return False

    @staticmethod
    def get_incident(incident_id: str) -> Optional[Dict[str, Any]]:
        if not USE_MOCK_DB:
            try:
                import psycopg
                with psycopg.connect(settings.DATABASE_URL) as conn:
                    with conn.cursor() as cur:
                        cur.execute("SELECT incident_id, title, status, severity, affected_service, error_signature, metrics_snapshot, created_at, resolved_at FROM incidents WHERE incident_id = %s", (incident_id,))
                        row = cur.fetchone()
                        if row:
                            return {
                                "incident_id": row[0], "title": row[1], "status": row[2],
                                "severity": row[3], "affected_service": row[4],
                                "error_signature": row[5], "metrics_snapshot": row[6],
                                "created_at": str(row[7]), "resolved_at": str(row[8]) if row[8] else None
                            }
            except Exception as e:
                logger.error(f"DB Error get_incident: {e}")

        return _IN_MEMORY_INCIDENTS.get(incident_id)

    @staticmethod
    def list_incidents() -> List[Dict[str, Any]]:
        if not USE_MOCK_DB:
            try:
                import psycopg
                with psycopg.connect(settings.DATABASE_URL) as conn:
                    with conn.cursor() as cur:
                        cur.execute("SELECT incident_id, title, status, severity, affected_service, error_signature, metrics_snapshot, created_at, resolved_at FROM incidents ORDER BY created_at DESC LIMIT 50")
                        rows = cur.fetchall()
                        return [
                            {
                                "incident_id": r[0], "title": r[1], "status": r[2],
                                "severity": r[3], "affected_service": r[4],
                                "error_signature": r[5], "metrics_snapshot": r[6],
                                "created_at": str(r[7]), "resolved_at": str(r[8]) if r[8] else None
                            }
                            for r in rows
                        ]
            except Exception as e:
                logger.error(f"DB Error list_incidents: {e}")

        return list(_IN_MEMORY_INCIDENTS.values())

class MemoryRepository:
    @staticmethod
    def add_memory(service_name: str, summary: str, root_cause: str, remediation_steps: List[str], embedding: List[float], incident_id: Optional[str] = None) -> str:
        memory_id = str(uuid.uuid4())
        created_at = datetime.utcnow().isoformat()
        if not USE_MOCK_DB:
            try:
                import psycopg
                with psycopg.connect(settings.DATABASE_URL) as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO incident_memories (memory_id, incident_id, service_name, summary, root_cause, remediation_steps, embedding, created_at)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                            """,
                            (memory_id, incident_id, service_name, summary, root_cause, json.dumps(remediation_steps), str(embedding), created_at)
                        )
                        conn.commit()
                return memory_id
            except Exception as e:
                logger.error(f"DB Error add_memory: {e}")

        _IN_MEMORY_MEMORIES.append({
            "memory_id": memory_id,
            "incident_id": incident_id,
            "service_name": service_name,
            "summary": summary,
            "root_cause": root_cause,
            "remediation_steps": remediation_steps,
            "embedding": embedding,
            "success_rate": 1.0,
            "created_at": created_at
        })
        return memory_id

    @staticmethod
    def search_memories(query_embedding: List[float], service_filter: Optional[str] = None, top_k: int = 3) -> List[Dict[str, Any]]:
        # Vector cosine similarity
        if not USE_MOCK_DB:
            try:
                import psycopg
                with psycopg.connect(settings.DATABASE_URL) as conn:
                    with conn.cursor() as cur:
                        sql = """
                        SELECT memory_id, service_name, summary, root_cause, remediation_steps, success_rate, 
                               1 - (embedding <=> %s::vector) as similarity
                        FROM incident_memories
                        """
                        params = [str(query_embedding)]
                        if service_filter:
                            sql += " WHERE service_name = %s"
                            params.append(service_filter)
                        sql += " ORDER BY embedding <=> %s::vector LIMIT %s"
                        params.extend([str(query_embedding), top_k])

                        cur.execute(sql, params)
                        rows = cur.fetchall()
                        return [
                            {
                                "memory_id": r[0], "service_name": r[1], "summary": r[2],
                                "root_cause": r[3], "remediation_steps": r[4],
                                "success_rate": r[5], "similarity_score": round(float(r[6]), 4)
                            }
                            for r in rows
                        ]
            except Exception as e:
                logger.error(f"DB Error search_memories: {e}")

        # In-memory cosine similarity fallback
        import math
        def cosine_similarity(v1, v2):
            dot = sum(a * b for a, b in zip(v1, v2))
            norm1 = math.sqrt(sum(a * a for a in v1))
            norm2 = math.sqrt(sum(b * b for b in v2))
            return dot / (norm1 * norm2) if norm1 and norm2 else 0.0

        results = []
        for mem in _IN_MEMORY_MEMORIES:
            if service_filter and mem["service_name"] != service_filter:
                continue
            sim = cosine_similarity(query_embedding, mem["embedding"])
            results.append({
                "memory_id": mem["memory_id"],
                "service_name": mem["service_name"],
                "summary": mem["summary"],
                "root_cause": mem["root_cause"],
                "remediation_steps": mem["remediation_steps"],
                "success_rate": mem["success_rate"],
                "similarity_score": round(sim, 4)
            })

        results.sort(key=lambda x: x["similarity_score"], reverse=True)
        return results[:top_k]

class AuditRepository:
    @staticmethod
    def log_action(incident_id: str, agent_name: str, tool_used: str, action_payload: Dict[str, Any], human_approved: bool = False, approved_by: Optional[str] = None, result: Optional[Dict[str, Any]] = None) -> str:
        action_id = str(uuid.uuid4())
        executed_at = datetime.utcnow().isoformat()
        if not USE_MOCK_DB:
            try:
                import psycopg
                with psycopg.connect(settings.DATABASE_URL) as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO agent_action_logs (action_id, incident_id, agent_name, tool_used, action_payload, human_approved, approved_by, execution_result, executed_at)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """,
                            (action_id, incident_id, agent_name, tool_used, json.dumps(action_payload), human_approved, approved_by, json.dumps(result or {}), executed_at)
                        )
                        conn.commit()
                return action_id
            except Exception as e:
                logger.error(f"DB Error log_action: {e}")

        _IN_MEMORY_AUDIT_LOGS.append({
            "action_id": action_id,
            "incident_id": incident_id,
            "agent_name": agent_name,
            "tool_used": tool_used,
            "action_payload": action_payload,
            "human_approved": human_approved,
            "approved_by": approved_by,
            "execution_result": result or {},
            "executed_at": executed_at
        })
        return action_id

    @staticmethod
    def get_logs_for_incident(incident_id: str) -> List[Dict[str, Any]]:
        if not USE_MOCK_DB:
            try:
                import psycopg
                with psycopg.connect(settings.DATABASE_URL) as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            "SELECT action_id, agent_name, tool_used, action_payload, human_approved, approved_by, execution_result, executed_at FROM agent_action_logs WHERE incident_id = %s ORDER BY executed_at ASC",
                            (incident_id,)
                        )
                        rows = cur.fetchall()
                        return [
                            {
                                "action_id": r[0], "agent_name": r[1], "tool_used": r[2],
                                "action_payload": r[3], "human_approved": r[4],
                                "approved_by": r[5], "execution_result": r[6],
                                "executed_at": str(r[7])
                            }
                            for r in rows
                        ]
            except Exception as e:
                logger.error(f"DB Error get_logs_for_incident: {e}")

        return [log for log in _IN_MEMORY_AUDIT_LOGS if log["incident_id"] == incident_id]
