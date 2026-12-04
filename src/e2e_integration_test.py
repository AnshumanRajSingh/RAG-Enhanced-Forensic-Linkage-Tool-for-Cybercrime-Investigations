from graph_visualizer import build_forensic_graph_elements
from pdf_reporter import generate_court_ready_pdf
from query_controller import execute_forensic_investigation
from storage_volume_verifier import verify_docker_airgap_and_volumes


def run_full_stack_integration_test() -> None:
    """Executes an end-to-end verification across container specs, hybrid RAG, guardrails, graph UI, and PDF export."""
    # 1. Container & persistent volume audit
    infra = verify_docker_airgap_and_volumes()
    assert infra["airgap_internal_network"] is True
    print(f"[PASS] [Stage 1/4] Docker air-gap & persistent volume config verified ({len(infra['persistent_mounts'])} mounts)")

    # 2. Hybrid Retrieval + Read-Only Cypher + Citation Audit
    query = "Which suspect owns the Bitcoin vault wallet and what evidence mentions it?"
    inv = execute_forensic_investigation(query, top_k=2)
    assert "MATCH" in inv.validated_cypher.upper()
    assert inv.audit.is_valid is True, f"Citation audit failed: {inv.audit.reason}"
    assert len(inv.evidence_records) >= 1
    print(f"[PASS] [Stage 2/4] Hybrid RAG & SHA-256 citation guard verified ({len(inv.evidence_records)} records, valid={inv.audit.is_valid})")

    # 3. Interactive Graph Topology
    nodes, edges, _ = build_forensic_graph_elements()
    assert len(nodes) >= 4 and len(edges) >= 4
    print(f"[PASS] [Stage 3/4] Interactive graph topology verified ({len(nodes)} nodes, {len(edges)} edges)")

    # 4. Court-Ready PDF Generation
    pdf_bytes = generate_court_ready_pdf(inv, output_path="reports/e2e_verified_report.pdf")
    assert pdf_bytes.startswith(b"%PDF") and len(pdf_bytes) > 1000
    print(f"[PASS] [Stage 4/4] Court-ready PDF report verified ({len(pdf_bytes)} bytes)")
    print("[PASS] END-TO-END SYSTEM INTEGRATION SUITE COMPLETED SUCCESSFULLY")


if __name__ == "__main__":
    run_full_stack_integration_test()
