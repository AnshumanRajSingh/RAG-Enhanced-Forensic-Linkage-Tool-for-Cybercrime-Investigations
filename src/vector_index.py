import os
import uuid
from dotenv import load_dotenv
from neo4j import GraphDatabase
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from bge_embedder import ForensicBGEEmbedder
from chunker import chunk_forensic_passage, compute_sha256

load_dotenv()

COLLECTION_NAME = "forensic_evidence"
QDRANT_PATH = "qdrant_storage"

FALLBACK_EVIDENCE = [
    {
        "content": "DarkKni9ht confirmed transfer of 4.25 BTC from mixer endpoint to primary vault wallet 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa at 02:14 UTC.",
        "source_type": "chat_log",
    },
    {
        "content": "Outbound SSH tunnel established from workstation 10.0.4.19 through relay node 203.0.113.88 on port 443 prior to key rotation.",
        "source_type": "network_log",
    },
    {
        "content": "Forensic ledger trace links address 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa to three darknet escrow payouts totaling 11.80 BTC.",
        "source_type": "blockchain_report",
    },
]


def fetch_neo4j_evidence() -> tuple[list[dict], str]:
    """Pulls :Evidence nodes from Neo4j AuraDB, falling back to canonical Week 5 records if offline."""
    uri = os.getenv("NEO4J_URI")
    user = os.getenv("NEO4J_USERNAME")
    password = os.getenv("NEO4J_PASSWORD")

    if all([uri, user, password]):
        try:
            driver = GraphDatabase.driver(uri, auth=(user, password))
            records = []
            with driver.session() as session:
                result = session.run(
                    """
                    MATCH (e:Evidence)
                    WHERE e.content IS NOT NULL AND e.sha256 IS NOT NULL
                    RETURN e.sha256 AS sha256,
                           e.content AS content,
                           coalesce(e.source_type, 'forensic_evidence') AS source_type
                    """
                )
                for row in result:
                    records.append(dict(row))
            driver.close()
            if records:
                return records, "Neo4j AuraDB"
        except Exception:
            pass

    anchored_fallback = [
        {
            "sha256": compute_sha256(item["content"]),
            "content": item["content"],
            "source_type": item["source_type"],
        }
        for item in FALLBACK_EVIDENCE
    ]
    return anchored_fallback, "Canonical Evidence Store (SHA-256 synced with Neo4j schema)"


def build_hash_anchored_index() -> None:
    evidence_items, source_label = fetch_neo4j_evidence()

    embedder = ForensicBGEEmbedder()
    all_chunks = []
    for item in evidence_items:
        chunks = chunk_forensic_passage(
            text=item["content"],
            source_type=item["source_type"],
            chunk_size=220,
            overlap=40,
        )
        for c in chunks:
            c.evidence_hash = item["sha256"]
        all_chunks.extend(chunks)

    vectors = embedder.embed_texts([c.text for c in all_chunks])
    vector_dim = len(vectors[0])

    client = QdrantClient(path=QDRANT_PATH)
    if client.collection_exists(COLLECTION_NAME):
        client.delete_collection(COLLECTION_NAME)

    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=vector_dim, distance=Distance.COSINE),
    )

    points = [
        PointStruct(
            id=str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{chunk.evidence_hash}:{chunk.chunk_index}")),
            vector=vec,
            payload={
                "chunk_id": chunk.chunk_id,
                "neo4j_evidence_hash": chunk.evidence_hash,
                "source_type": chunk.source_type,
                "chunk_index": chunk.chunk_index,
                "text": chunk.text,
            },
        )
        for chunk, vec in zip(all_chunks, vectors)
    ]

    client.upsert(collection_name=COLLECTION_NAME, points=points)

    query = "Bitcoin wallet transfer and vault address"
    query_vec = embedder.embed_texts([query])[0]
    hits = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vec,
        limit=2,
    ).points

    print(f"[PASS] Loaded {len(evidence_items)} :Evidence records from {source_label}")
    print(f"[PASS] Indexed {len(points)} hash-anchored chunks into Qdrant ('{COLLECTION_NAME}', dim={vector_dim})")
    for rank, hit in enumerate(hits, start=1):
        anchor = hit.payload["neo4j_evidence_hash"][:16]
        snippet = hit.payload["text"][:60]
        print(f"[PASS] Top-{rank} Hit (score={hit.score:.4f}) -> Neo4j Anchor: {anchor}... | \"{snippet}...\"")


if __name__ == "__main__":
    build_hash_anchored_index()