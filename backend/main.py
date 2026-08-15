import logging
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List, Optional

from backend.config import settings
from backend.db.connection import IncidentRepository, MemoryRepository, AuditRepository, init_db
from backend.seed_data import seed_database
from backend.agents.resilix_agent import ResilixSREAgent

logger = logging.getLogger("resilix.api")
logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Resilix SRE API",
    description="Autonomous Self-Healing & Incident Memory Agent for CockroachDB x AWS Hackathon",
    version="1.0.0"
)

# CORS middleware for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

agent = ResilixSREAgent()

# Startup Event
@app.on_event("startup")
def on_startup():
    logger.info("Initializing Resilix SRE Backend...")
    seed_database()

class TriggerIncidentRequest(BaseModel):
    title: str
    affected_service: str
    severity: str = "HIGH"
    error_signature: str

class ApproveRemediationRequest(BaseModel):
    operator_name: str = "DevOps Lead"

@app.get("/")
def read_root():
    return {
        "status": "ONLINE",
        "app": settings.APP_NAME,
        "cockroachdb_mcp_url": settings.COCKROACH_MCP_URL,
        "aws_region": settings.AWS_REGION
    }

@app.post("/api/seed")
def seed_endpoint():
    seed_database()
    return {"status": "SUCCESS", "message": "CockroachDB schema and memories seeded."}

@app.get("/api/incidents")
def list_incidents():
    return IncidentRepository.list_incidents()

@app.get("/api/incidents/{incident_id}")
def get_incident(incident_id: str):
    inc = IncidentRepository.get_incident(incident_id)
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    return inc

@app.post("/api/incidents/trigger")
def trigger_incident(req: TriggerIncidentRequest):
    incident_id = IncidentRepository.create_incident(
        title=req.title,
        severity=req.severity,
        affected_service=req.affected_service,
        error_signature=req.error_signature,
        metrics={"cpu_utilization": "95%", "p99_latency_ms": 3200, "active_locks": 14}
    )
    return {"status": "TRIGGERED", "incident_id": incident_id}

@app.post("/api/incidents/{incident_id}/analyze")
def analyze_incident(incident_id: str):
    result = agent.process_incident(incident_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result

@app.post("/api/incidents/{incident_id}/approve")
def approve_remediation(incident_id: str, req: ApproveRemediationRequest):
    result = agent.execute_approved_remediation(incident_id, operator_name=req.operator_name)
    return result

@app.get("/api/memories")
def list_memories(service: Optional[str] = None):
    # Dummy embedding vector for listing all
    dummy_vec = [0.01] * 1536
    return MemoryRepository.search_memories(dummy_vec, service_filter=service, top_k=20)

@app.get("/api/incidents/{incident_id}/audit")
def get_incident_audit(incident_id: str):
    return AuditRepository.get_logs_for_incident(incident_id)
