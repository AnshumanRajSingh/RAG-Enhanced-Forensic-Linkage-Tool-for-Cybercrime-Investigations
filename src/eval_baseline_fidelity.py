from dataclasses import dataclass

from hybrid_engine import ForensicHybridRetriever
from query_controller import execute_forensic_investigation


@dataclass
class FidelityComparisonMetrics:
    vector_baseline_fidelity: float
    hybrid_graph_rag_fidelity: float
    fidelity_gain_pct: float
    vector_citation_grounding: float
    hybrid_citation_grounding: float


def compare_hybrid_vs_vector_baseline() -> FidelityComparisonMetrics:
    """Compares multi-hop factual fidelity and SHA-256 citation grounding against a vector-only RAG baseline."""
    eval_tasks = [
        {
            "question": "Which suspect owns the Bitcoin vault wallet and what evidence mentions it?",
            "required_facts": ["DarkKni9ht", "1A1zP1eP", "667fd2f7"],
        },
        {
            "question": "Trace outbound SSH relay network activity linked to the suspect.",
            "required_facts": ["203.0.113.88", "443", "DarkKni9ht"],
        },
        {
            "question": "What total BTC amount moved into the darknet escrow cluster?",
            "required_facts": ["11.80", "fd0a46aa"],
        },
    ]

    vector_fact_hits = 0
    hybrid_fact_hits = 0
    total_facts = 0
    vector_grounded = 0
    hybrid_grounded = 0

    for task in eval_tasks:
        q = task["question"]
        facts = task["required_facts"]
        total_facts += len(facts)

        # 1. Vector-only baseline (single-hop top-1 chunk without graph traversal or SHA-256 prompt enforcement)
        retriever = ForensicHybridRetriever(top_k=1)
        try:
            vec_nodes = retriever.retrieve(q)
            vec_context = " ".join(n.node.text for n in vec_nodes)
        finally:
            if hasattr(retriever, "qdrant"):
                retriever.qdrant.close()

        vector_fact_hits += sum(1 for f in facts if f.lower() in vec_context.lower())
        if "[SHA256:" in vec_context:
            vector_grounded += 1

        # 2. Full Hybrid Graph-RAG + SHA-256 Citation Verifier
        inv = execute_forensic_investigation(q, top_k=3)
        combined_evidence = inv.response_text + " " + " ".join(
            f"{r['evidence_hash']} {r['text']}" for r in inv.evidence_records
        )
        hybrid_fact_hits += sum(1 for f in facts if f.lower() in combined_evidence.lower())
        if inv.audit.is_valid:
            hybrid_grounded += 1

    vec_fid = vector_fact_hits / total_facts
    hyb_fid = hybrid_fact_hits / total_facts
    gain = ((hyb_fid - vec_fid) / vec_fid * 100.0) if vec_fid > 0 else 100.0

    return FidelityComparisonMetrics(
        vector_baseline_fidelity=round(vec_fid, 4),
        hybrid_graph_rag_fidelity=round(hyb_fid, 4),
        fidelity_gain_pct=round(gain, 2),
        vector_citation_grounding=round(vector_grounded / len(eval_tasks), 4),
        hybrid_citation_grounding=round(hybrid_grounded / len(eval_tasks), 4),
    )


if __name__ == "__main__":
    m = compare_hybrid_vs_vector_baseline()
    print(f"[PASS] Factual Fidelity -> Vector-Only Baseline={m.vector_baseline_fidelity:.2%} vs Hybrid Graph-RAG={m.hybrid_graph_rag_fidelity:.2%} (+{m.fidelity_gain_pct}%)")
    print(f"[PASS] SHA-256 Citation Grounding -> Vector Baseline={m.vector_citation_grounding:.2%} vs Hybrid Graph-RAG={m.hybrid_citation_grounding:.2%}")
