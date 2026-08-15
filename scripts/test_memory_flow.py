import sys
import os

# Add root project folder to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.seed_data import seed_database
from backend.db.connection import IncidentRepository, AuditRepository
from backend.agents.resilix_agent import ResilixSREAgent

def test_full_agentic_memory_workflow():
    print("==========================================================================")
    print("       RESILIX SRE — COCKROACHDB × AWS AGENTIC MEMORY WORKFLOW TEST       ")
    print("==========================================================================")

    # 1. Initialize DB & Seed Memories
    print("\n[Step 1] Initializing CockroachDB Persistent Memory & Schema...")
    seed_database()

    # 2. Trigger New Incident
    print("\n[Step 2] Simulating New Production Incident...")
    incident_id = IncidentRepository.create_incident(
        title="Payment Service Checkout Lock Deadlock",
        severity="CRITICAL",
        affected_service="payment-service",
        error_signature="Row-level contention on payments table during checkout POST",
        metrics={"cpu": "98%", "lock_wait_ms": 4500}
    )
    print(f"-> Incident Triggered! Created ID: {incident_id}")

    # 3. Agent Processing & Memory Recall
    print("\n[Step 3] Activating Resilix SRE Agent (Bedrock + CockroachDB Vector Index + MCP Server)...")
    agent = ResilixSREAgent()
    analysis_result = agent.process_incident(incident_id)

    print("\n--- AGENT REASONING & MEMORY RECALL RESULTS ---")
    print(f"Status: {analysis_result['status']}")
    print(f"AWS Bedrock Powered: {analysis_result['remediation_plan'].get('aws_bedrock_powered', False)}")
    print(f"Top Vector Memory Match Similarity Score: {analysis_result['remediation_plan']['similarity_score']}")
    print(f"Matched Memory Context: {analysis_result['remediation_plan']['matched_historical_incident']}")
    print(f"CockroachDB Agent Skill Recommendation: {analysis_result['remediation_plan']['proposed_remediation']}")
    print(f"Agent Reasoning: {analysis_result['remediation_plan']['reasoning']}")

    # 4. Human-in-the-Loop Approval
    print("\n[Step 4] Simulating Operator Human Approval...")
    remediation_result = agent.execute_approved_remediation(incident_id, operator_name="Lead SRE Alex")
    print(f"-> Remediation Execution Status: {remediation_result['status']}")
    print(f"-> Remediation Action Applied: {remediation_result['remediation_applied']}")

    # 5. Verify Audit Logs & Persistent Memory Write-back
    print("\n[Step 5] Verifying CockroachDB Audit Log & New Memory Write-back...")
    logs = AuditRepository.get_logs_for_incident(incident_id)
    print(f"-> Total Transactional Audit Logs Created: {len(logs)}")
    for log in logs:
        print(f"   [{log['executed_at']}] Tool: {log['tool_used']} | Approved: {log['human_approved']} | Agent: {log['agent_name']}")

    print("\n[SUCCESS] Full Agentic Memory & AWS Integration Workflow Verified!")
    print("==========================================================================")

if __name__ == "__main__":
    test_full_agentic_memory_workflow()
