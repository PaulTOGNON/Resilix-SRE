# 🪳 Resilix SRE — Autonomous Self-Healing & Incident Memory Agent

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![CockroachDB](https://img.shields.io/badge/CockroachDB-Cloud%20Managed%20MCP%20%2B%20Vector-6933FF)](https://cockroachlabs.cloud/)
[![AWS](https://img.shields.io/badge/AWS-Amazon%20Bedrock%20%2B%20App%20Runner-FF9900)](https://aws.amazon.com/)

> **Submission for CockroachDB × AWS Hackathon — Build with Agentic Memory**  
> *Agents that think. Agents that act. Agents that remember; reliably, globally, at any scale.*

---

## 💡 What is Resilix SRE?

**Resilix SRE** is an autonomous DevOps and Site Reliability Engineering agent designed to solve the critical problem of **AI Agent Amnesia** in cloud infrastructure management.

When production incidents occur (deadlocks, spike in query latencies, connection pool exhaustion), traditional chatbots re-examine logs from scratch without any historical memory. **Resilix SRE** uses **CockroachDB** as a multi-layered persistent memory engine to:

1. **Remember Past Incidents**: Perform hybrid vector + SQL searches across historic post-mortems and incident signatures stored in CockroachDB.
2. **Inspect System Health Live**: Interrogate CockroachDB cluster telemetry and active queries via the **CockroachDB Cloud Managed MCP Server**.
3. **Execute Optimized Remediations**: Apply SQL tuning and diagnostic procedures using the **CockroachDB Agent Skills Repo**.
4. **Require Human-in-the-Loop Approval**: Present actionable remediation proposals to site reliability engineers with single-click authorization.
5. **Persist State & Audit Trail**: Guarantee ACID transactionality for incident workflows so that if an agent container restarts, state is restored seamlessly without data loss.

---

## 🛠️ CockroachDB Tools Used (3 Tools Integrated)

1. **CockroachDB Distributed Vector Indexing**  
   - Stores 1536-dimensional vector embeddings of past post-mortems and incident dumps directly in CockroachDB using native HNSW vector indexes (`pgvector` format).
   - Enables hybrid vector similarity + SQL filtering in a single distributed transaction without a separate vector DB.

2. **CockroachDB Cloud Managed MCP Server** (`https://cockroachlabs.cloud/mcp`)  
   - Connects Resilix SRE directly to the CockroachDB Cloud control plane to inspect live cluster health, running queries, and database locks with zero custom proxy setup and full audit logging.

3. **CockroachDB Agent Skills Repo**  
   - Integrates machine-executable agent skills encoding CockroachDB query tuning, lock detection, and schema optimization expertise.

---

## ☁️ AWS Services Used

1. **Amazon Bedrock**  
   - Powers the ReAct reasoning engine using **Claude 3.5 Sonnet** and generates vector embeddings via **Amazon Titan Text Embeddings**.

2. **AWS App Runner / ECS**  
   - Hosts the containerized FastAPI backend agent runtime with high availability and seamless scalability.

3. **Amazon S3**  
   - Stores raw incident log dumps, diagnostic artifacts, and generated post-mortem reports.

---

## 📐 System Architecture

```
                                  ┌───────────────────────────┐
                                  │    Resilix SRE Dashboard  │
                                  │   (Next.js 14 App Router) │
                                  └─────────────┬─────────────┘
                                                │ REST / WebSockets
                                                ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                   AWS AGENT RUNTIME                                    │
│                                                                                        │
│   ┌────────────────────────┐    ┌──────────────────────────┐    ┌──────────────────┐   │
│   │     AWS App Runner     │    │     Amazon Bedrock       │    │    Amazon S3     │   │
│   │ (FastAPI Agent Core &  │ ──►│ (Claude 3.5 Sonnet Engine│ ──►│ (Incident Dumps  │   │
│   │   Orchestrator Engine) │    │  + Titan Embeddings)     │    │   & Artifacts)   │   │
│   └───────────┬────────────┘    └──────────────────────────┘    └──────────────────┘   │
└───────────────┼────────────────────────────────────────────────────────────────────────┘
                │ SQL (psycopg3 / pgvector) + MCP SSE Client
                ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                              COCKROACHDB PERSISTENT MEMORY                             │
│                                                                                        │
│  ├── 1. SQL Transactional State (Incidents, Action Audit Logs, Approvals)              │
│  ├── 2. Distributed Vector Indexing (HNSW Cosine Vector Indexing for Incident Dumps)   │
│  ├── 3. Cloud Managed MCP Server Endpoint (Live Cluster Diagnostics & Metrics)         │
│  └── 4. CockroachDB Agent Skills (SQL Lock & Query Performance Diagnostic Skills)      │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quickstart & Local Setup

### Prerequisites
- Python 3.10+
- Node.js 18+
- CockroachDB (Cloud Serverless cluster OR local single-node via Docker OR zero-setup fallback)

### 1. Clone & Set Up Environment

```bash
git clone https://github.com/PaulTOGNON/Resilix-SRE.git
cd Resilix-SRE
```

Create a `.env` file in the root:

```env
# CockroachDB Connection String (Cloud Serverless or Local)
# Option A (CockroachDB Cloud): postgresql://<user>:<password>@<cluster_name>.cockroachlabs.cloud:26257/resilix_sre?sslmode=verify-full
# Option B (Local Docker): postgresql://root@localhost:26257/resilix_sre?sslmode=disable
DATABASE_URL=postgresql://root@localhost:26257/resilix_sre?sslmode=disable

# AWS Credentials for Amazon Bedrock Claude 3.5 & Titan Text Embeddings
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key

# CockroachDB Cloud Managed MCP Server Endpoint
COCKROACH_MCP_URL=https://cockroachlabs.cloud/mcp
```

### 2. Launch CockroachDB & Backend Server

```bash
# Option A: Connect to CockroachDB Cloud Serverless (Free at https://cockroachlabs.cloud/signup)
# Simply paste your Cloud connection string into DATABASE_URL in .env

# Option B: Run local CockroachDB via Docker
docker-compose up cockroachdb -d

# Option C: Zero-Setup (App automatically runs in resilient in-memory mode if DB is offline)

# Install Python dependencies & initialize schema
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Seed database schema & historical incident memories
python seed_data.py

# Start FastAPI Agent Backend
uvicorn main:app --reload --port 8000
```

### 3. Launch Frontend Control Dashboard

```bash
cd ../frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) (or `http://localhost:5173`) to interact with the Resilix SRE Control Dashboard.

---

## 🧪 Testing Memory Persistence & Resilience

Run the automated test suite to verify that incident state, vector recall, MCP telemetry, and Agent Skills function end-to-end:

```bash
python scripts/test_memory_flow.py
```

---

## 📜 License

Distributed under the MIT License. See [`LICENSE`](./LICENSE) for details.
