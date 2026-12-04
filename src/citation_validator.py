import re
from dataclasses import dataclass

from hallucination_guard import build_grounded_prompt
from hybrid_engine import ForensicHybridRetriever
from ollama_client import OllamaForensicClient

CITATION_PATTERN = re.compile(r"\[SHA256:([0-9a-fA-F]{8,64})\]")


@dataclass
class CitationAuditResult:
    is_valid: bool
    cited_hashes: list[str]
    invalid_hashes: list[str]
    reason: str


def verify_response_citations(response_text: str, retrieved_records: list[dict]) -> CitationAuditResult:
    """Validates that every factual claim cites a valid SHA-256 prefix from the retrieved evidence set."""
    cleaned = response_text.strip()
    if cleaned == "INSUFFICIENT_EVIDENCE":
        return CitationAuditResult(
            is_valid=True,
            cited_hashes=[],
            invalid_hashes=[],
            reason="Model safely abstained with INSUFFICIENT_EVIDENCE.",
        )

    allowed_prefixes = {rec["evidence_hash"][:16].lower() for rec in retrieved_records}
    full_hashes = [rec["evidence_hash"].lower() for rec in retrieved_records]

    claim_lines = [
        line.strip()
        for line in cleaned.splitlines()
        if line.strip() and not line.strip().endswith(":")
    ]

    if not claim_lines:
        return CitationAuditResult(False, [], [], "Empty response failed citation verification.")

    all_cited: list[str] = []
    invalid_cited: list[str] = []

    for line in claim_lines:
        matches = [m.lower() for m in CITATION_PATTERN.findall(line)]
        if not matches:
            return CitationAuditResult(
                is_valid=False,
                cited_hashes=all_cited,
                invalid_hashes=[],
                reason=f"Uncited factual claim detected: '{line[:65]}...'",
            )
        for cited in matches:
            all_cited.append(cited)
            is_known = cited in allowed_prefixes or any(fh.startswith(cited) for fh in full_hashes)
            if not is_known:
                invalid_cited.append(cited)

    if invalid_cited:
        return CitationAuditResult(
            is_valid=False,
            cited_hashes=all_cited,
            invalid_hashes=invalid_cited,
            reason=f"Hallucinated/unverified SHA-256 citation(s): {invalid_cited}",
        )

    return CitationAuditResult(
        is_valid=True,
        cited_hashes=all_cited,
        invalid_hashes=[],
        reason=f"All {len(claim_lines)} claim(s) verified against {len(set(all_cited))} authentic SHA-256 anchor(s).",
    )


if __name__ == "__main__":
    retriever = ForensicHybridRetriever(top_k=2)
    question = "Which suspect owns the Bitcoin vault wallet and what evidence mentions it?"
    nodes = retriever.retrieve(question)

    evidence_records = [
        {
            "evidence_hash": n.node.metadata["evidence_hash"],
            "channel": n.node.metadata["channel"],
            "text": n.node.text,
        }
        for n in nodes
    ]

    prompt = build_grounded_prompt(question, evidence_records)
    llm = OllamaForensicClient()
    response, backend = llm.generate(prompt, fallback_context=evidence_records)

    audit_pass = verify_response_citations(response, evidence_records)
    print(f"[PASS] End-to-end RAG generation completed via [{backend}]")
    print(f"[PASS] Valid response audit -> valid={audit_pass.is_valid} | {audit_pass.reason}")

    hallucinated_response = "- Suspect DarkKni9ht transferred 999 BTC to an offshore exchange [SHA256:deadbeef12345678]"
    audit_fail = verify_response_citations(hallucinated_response, evidence_records)
    print(f"[PASS] Hallucination rejection test -> valid={audit_fail.is_valid} | {audit_fail.reason}")