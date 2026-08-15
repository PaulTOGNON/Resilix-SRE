import random
import logging
from backend.db.connection import check_db_connection, init_db, IncidentRepository, MemoryRepository

logger = logging.getLogger("resilix.seed")
logging.basicConfig(level=logging.INFO)

# Synthetic embedding generator for demo consistency (1536-dimensional)
def generate_synthetic_embedding(seed_str: str) -> list:
    random.seed(hash(seed_str) % (2**32))
    base = [random.uniform(-0.1, 0.1) for _ in range(1536)]
    # Normalize
    norm = sum(x*x for x in base) ** 0.5
    return [x/norm for x in base]

HISTORICAL_INCIDENTS = [
    {
        "title": "CockroachDB Transaction Deadlock on Payment Schema",
        "service_name": "payment-service",
        "summary": "High latency and cascading transaction retries caused by unindexed foreign key queries during peak checkout volume.",
        "root_cause": "Missing secondary index on `payments.checkout_id` leading to full table scans and row-level write lock contention under concurrent load.",
        "remediation_steps": [
            "Execute CockroachDB Agent Skill: Identify lock contention via SHOW LEASES and crdb_internal.locks",
            "Apply DDL Migration: CREATE INDEX CONCURRENTLY idx_payments_checkout_id ON payments(checkout_id)",
            "Adjust connection pool max_conns to 50 to prevent client starvation"
        ]
    },
    {
        "title": "Connection Pool Exhaustion in User Auth Microservice",
        "service_name": "user-auth-service",
        "summary": "HTTP 504 Gateway Timeouts across auth API instances due to leaked DB connections during OAuth token refresh spikes.",
        "root_cause": "Missing connection timeout parameter in gRPC client pool, leaving orphan connections open on idle nodes.",
        "remediation_steps": [
            "Trigger CockroachDB Managed MCP Server inspection: SELECT * FROM crdb_internal.node_sessions WHERE idle_time > '5m'",
            "Issue KILL STATEMENT for idle sessions over 300 seconds",
            "Update service config: set max_idle_lifetime = 60s"
        ]
    },
    {
        "title": "Distributed Query Latency Spike on Analytics Pipeline",
        "service_name": "analytics-engine",
        "summary": "Analytical OLAP queries causing node CPU saturation and cross-region network traffic overhead.",
        "root_cause": "Large table join executing full scan across multi-region range leases without localized vector index filtering.",
        "remediation_steps": [
            "Query CockroachDB Distributed Vector Index for cached query plans",
            "Pin table lease preferences to local region using ALTER TABLE analytics LOCALITY REGIONAL BY ROW",
            "Enable vector search result caching in memory engine"
        ]
    },
    {
        "title": "Kubernetes Pod OOMKilled on Order Processing Agent",
        "service_name": "order-processor",
        "summary": "Agent worker pods restarted repeatedly due to memory leak in async event consumer queue.",
        "root_cause": "Unbounded event buffer accumulating failed payload retry objects without exponential backoff or dead-letter queue.",
        "remediation_steps": [
            "Purge failed queue items into Amazon S3 dead-letter bucket",
            "Restart order-processor deployment with memory limit 2Gi",
            "Apply circuit breaker pattern to prevent retry loops"
        ]
    }
]

def seed_database():
    logger.info("Initializing CockroachDB Database & Schema...")
    init_db()

    logger.info("Seeding historical SRE incident memories...")
    for item in HISTORICAL_INCIDENTS:
        # Create past incident record
        inc_id = IncidentRepository.create_incident(
            title=item["title"],
            severity="HIGH",
            affected_service=item["service_name"],
            error_signature=item["root_cause"],
            metrics={"cpu_utilization": "92%", "db_connections": 180, "p99_latency_ms": 2450}
        )
        IncidentRepository.update_incident_status(inc_id, "RESOLVED")

        # Create vector memory
        embedding = generate_synthetic_embedding(item["summary"] + " " + item["root_cause"])
        MemoryRepository.add_memory(
            service_name=item["service_name"],
            summary=item["summary"],
            root_cause=item["root_cause"],
            remediation_steps=item["remediation_steps"],
            embedding=embedding,
            incident_id=inc_id
        )

    logger.info(f"Successfully seeded {len(HISTORICAL_INCIDENTS)} incident memories into CockroachDB Vector Memory Store!")

if __name__ == "__main__":
    seed_database()
