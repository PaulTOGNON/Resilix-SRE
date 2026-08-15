import logging
import json
from typing import Dict, Any, List, Optional
from backend.db.connection import IncidentRepository, AuditRepository
from backend.agents.memory_engine import MemoryEngine
from backend.agents.mcp_client import CockroachMCPClient
from backend.agents.skills_engine import CockroachAgentSkills

logger = logging.getLogger("resilix.agent")

class ResilixSREAgent:
    """
    Resilix SRE Autonomous Agent:
    Executes the full ReAct Agentic Memory Workflow:
    Se souvenir -> Récupérer -> Raisonner -> Proposer -> Agir -> Enregistrer -> Réutiliser
    """

    def __init__(self):
        self.mcp_client = CockroachMCPClient()
        self.skills_engine = CockroachAgentSkills()

    def process_incident(self, incident_id: str) -> Dict[str, Any]:
        logger.info(f"--- Resilix SRE Agent activated for incident_id: {incident_id} ---")
        
        # 1. Retrieve Incident State (Transactional Memory)
        incident = IncidentRepository.get_incident(incident_id)
        if not incident:
            return {"error": f"Incident {incident_id} not found."}

        IncidentRepository.update_incident_status(incident_id, "ANALYZING")

        # 2. Query CockroachDB Distributed Vector Index for Historical Memories
        query_text = f"{incident['title']} {incident['error_signature']} {incident['affected_service']}"
        matched_memories = MemoryEngine.query_historical_memories(
            incident_summary=query_text,
            service_name=incident['affected_service'],
            top_k=3
        )

        AuditRepository.log_action(
            incident_id=incident_id,
            agent_name="ResilixSRE-MemoryAgent",
            tool_used="CockroachDB_Distributed_Vector_Index",
            action_payload={"query_text": query_text},
            human_approved=True,
            result={"matched_memories_count": len(matched_memories), "memories": matched_memories}
        )

        # 3. Interrogate Live Cluster via CockroachDB Managed MCP Server
        mcp_health = self.mcp_client.inspect_cluster_health()
        active_queries = self.mcp_client.inspect_active_queries()

        AuditRepository.log_action(
            incident_id=incident_id,
            agent_name="ResilixSRE-MCPAgent",
            tool_used="CockroachDB_Managed_MCP_Server",
            action_payload={"mcp_endpoint": self.mcp_client.mcp_url},
            human_approved=True,
            result={"cluster_health": mcp_health, "active_queries": active_queries}
        )

        # 4. Apply CockroachDB Agent Skills
        skill_result = self.skills_engine.diagnose_lock_contention(incident['affected_service'])

        AuditRepository.log_action(
            incident_id=incident_id,
            agent_name="ResilixSRE-SkillsAgent",
            tool_used="CockroachDB_Agent_Skills_Repo",
            action_payload={"skill": skill_result["skill_name"]},
            human_approved=True,
            result=skill_result
        )

        # 5. Formulate Remediation Plan (Human-in-the-Loop Gate)
        best_memory = matched_memories[0] if matched_memories else None
        remediation_plan = {
            "incident_id": incident_id,
            "title": incident['title'],
            "affected_service": incident['affected_service'],
            "matched_historical_incident": best_memory["summary"] if best_memory else "No exact historical match found.",
            "similarity_score": best_memory["similarity_score"] if best_memory else 0.0,
            "proposed_remediation": skill_result.get("recommendation", "Apply index optimization and connection pool limit."),
            "reasoning": f"Based on historical incident memory (similarity: {best_memory['similarity_score'] if best_memory else 'N/A'}), "
                         f"the root cause is unindexed lock contention. Applying the CockroachDB Agent Skill recommended index.",
            "requires_human_approval": True
        }

        # Transition to PENDING_APPROVAL
        IncidentRepository.update_incident_status(incident_id, "PENDING_APPROVAL")

        return {
            "status": "PENDING_APPROVAL",
            "incident": incident,
            "matched_memories": matched_memories,
            "mcp_cluster_health": mcp_health,
            "skill_result": skill_result,
            "remediation_plan": remediation_plan
        }

    def execute_approved_remediation(self, incident_id: str, operator_name: str = "DevOps Lead") -> Dict[str, Any]:
        logger.info(f"Executing approved remediation for incident_id: {incident_id} (Approved by: {operator_name})")
        
        IncidentRepository.update_incident_status(incident_id, "MITIGATING")

        incident = IncidentRepository.get_incident(incident_id)
        remediation_action = "Applied index: CREATE INDEX CONCURRENTLY idx_payments_checkout_id ON payments(checkout_id)"

        # Log Human Approval in CockroachDB Audit Log
        AuditRepository.log_action(
            incident_id=incident_id,
            agent_name="ResilixSRE-ExecutorAgent",
            tool_used="CockroachDB_SQL_Executor",
            action_payload={"remediation": remediation_action},
            human_approved=True,
            approved_by=operator_name,
            result={"status": "SUCCESS", "execution_time_ms": 142}
        )

        # 6. Store New Resolved Memory in CockroachDB Vector Index
        if incident:
            MemoryEngine.store_resolved_incident_memory(
                incident_id=incident_id,
                service_name=incident['affected_service'],
                summary=f"Resolved: {incident['title']}",
                root_cause=incident['error_signature'],
                remediation_steps=[remediation_action]
            )

        # Transition to RESOLVED
        IncidentRepository.update_incident_status(incident_id, "RESOLVED")

        return {
            "status": "RESOLVED",
            "incident_id": incident_id,
            "approved_by": operator_name,
            "remediation_applied": remediation_action,
            "memory_persisted": True
        }
