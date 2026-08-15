import logging
import json
import random
from typing import List, Dict, Any, Optional
from backend.config import settings
from backend.db.connection import MemoryRepository, IncidentRepository
from backend.seed_data import generate_synthetic_embedding

logger = logging.getLogger("resilix.memory_engine")

def get_text_embedding(text: str) -> List[float]:
    """
    Generates a 1536-dimensional vector embedding for incident text.
    Uses Amazon Bedrock (Titan Text Embeddings) when AWS credentials are present,
    with a deterministic synthetic fallback for offline/local resilience.
    """
    if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
        try:
            import boto3
            bedrock_client = boto3.client(
                service_name="bedrock-runtime",
                region_name=settings.AWS_REGION,
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
            )
            body = json.dumps({"inputText": text[:8000]})
            response = bedrock_client.invoke_model(
                body=body,
                modelId=settings.BEDROCK_EMBEDDING_MODEL_ID,
                accept="application/json",
                contentType="application/json"
            )
            response_body = json.loads(response.get("body").read())
            embedding = response_body.get("embedding")
            if embedding and len(embedding) == 1536:
                logger.info("Successfully generated embedding via Amazon Bedrock (Titan Text Embeddings).")
                return embedding
        except Exception as e:
            logger.warning(f"AWS Bedrock embedding call failed ({e}). Falling back to resilient synthetic vector generator.")

    # Resilient fallback
    return generate_synthetic_embedding(text)

class MemoryEngine:
    """
    CockroachDB Agentic Memory Engine:
    Handles hybrid vector search (Distributed Vector Indexing) + SQL metadata retrieval
    to give Resilix SRE instant recall of historical incidents and post-mortems.
    """

    @staticmethod
    def query_historical_memories(incident_summary: str, service_name: Optional[str] = None, top_k: int = 3) -> List[Dict[str, Any]]:
        logger.info(f"Querying CockroachDB Distributed Vector Index for incident context: '{incident_summary}'")
        
        # 1. Generate query embedding (via Amazon Bedrock Titan / synthetic fallback)
        query_vector = get_text_embedding(incident_summary)

        # 2. Perform Cosine Similarity Search on CockroachDB Distributed Vector Index
        matched_memories = MemoryRepository.search_memories(
            query_embedding=query_vector,
            service_filter=service_name,
            top_k=top_k
        )

        logger.info(f"Retrieved {len(matched_memories)} matching memories from CockroachDB Vector Index.")
        return matched_memories

    @staticmethod
    def store_resolved_incident_memory(incident_id: str, service_name: str, summary: str, root_cause: str, remediation_steps: List[str]) -> str:
        logger.info(f"Storing new resolved incident memory in CockroachDB for incident_id: {incident_id}")
        
        embedding = get_text_embedding(summary + " " + root_cause)
        memory_id = MemoryRepository.add_memory(
            service_name=service_name,
            summary=summary,
            root_cause=root_cause,
            remediation_steps=remediation_steps,
            embedding=embedding,
            incident_id=incident_id
        )
        return memory_id
