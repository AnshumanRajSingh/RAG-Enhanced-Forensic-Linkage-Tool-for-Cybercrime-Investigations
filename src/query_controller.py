from dataclasses import dataclass

from citation_validator import CitationAuditResult, verify_response_citations
from cypher_prompts import synthesize_deterministic_cypher
from cypher_validator import validate_read_only_cypher
from hallucination_guard import build_grounded_prompt
from hybrid_engine import ForensicHybridRetriever
from ollama_client import OllamaForensicClient


@dataclass
class InvestigationResult:
    question: str
    validated_cypher: str
    backend: str
    response_text: str
    audit: CitationAuditResult
    evidence_records: list[dict]


def execute_forensic_investigation(question: str, top_k: int = 2) -> InvestigationResult:
    """Runs end-to-end hybrid retrieval, validated Cypher tracing, LLM generation, and citation auditing."""
    validated_cypher = validate_read_only_cypher(synthesize_deterministic_cypher(question))

    retriever = ForensicHybridRetriever(top_k=top_k)
    nodes = retriever.retrieve(question)

    evidence_records = [
        {
            "evidence_hash": n.node.metadata["evidence_hash"],
            "channel": n.node.metadata["channel"],
            "score": round(float(n.score), 4),
            "text": n.node.text,
        }
        for n in nodes
    ]

    prompt = build_grounded_prompt(question, evidence_records)
    llm = OllamaForensicClient()
    response_text, backend = llm.generate(prompt, fallback_context=evidence_records)
    audit = verify_response_citations(response_text, evidence_records)

    return InvestigationResult(
        question=question,
        validated_cypher=validated_cypher,
        backend=backend,
        response_text=response_text,
        audit=audit,
        evidence_records=evidence_records,
    )


if __name__ == "__main__":
    sample_q = "Which suspect owns the Bitcoin vault wallet and what evidence mentions it?"
    res = execute_forensic_investigation(sample_q)
    print(f"[PASS] Query controller executed investigation via [{res.backend}]")
    print(f"[PASS] Validated Cypher: {res.validated_cypher.splitlines()[0]} ...")
    print(f"[PASS] Citation Audit: valid={res.audit.is_valid} | {res.audit.reason}")
    print(f"[PASS] Retrieved {len(res.evidence_records)} SHA-256 anchored evidence records")
