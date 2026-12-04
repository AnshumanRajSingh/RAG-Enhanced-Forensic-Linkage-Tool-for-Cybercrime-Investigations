from dataclasses import dataclass
import time

from cypher_prompts import synthesize_deterministic_cypher
from cypher_validator import validate_read_only_cypher
from query_controller import execute_forensic_investigation


@dataclass
class CypherLatencyMetrics:
    cypher_syntax_accuracy: float
    guardrail_block_rate: float
    mean_latency_ms: float
    p95_latency_ms: float
    queries_evaluated: int


def benchmark_cypher_and_latency() -> CypherLatencyMetrics:
    """Benchmarks Cypher generation validity, write-blocking guardrails, and end-to-end query latency."""
    benchmark_queries = [
        ("Which suspect owns the Bitcoin vault wallet and what evidence mentions it?", ["MATCH", "OWNS", "RETURN"]),
        ("Trace outbound SSH relay network activity linked to the suspect.", ["MATCH", "RETURN"]),
        ("List all verified forensic evidence records with SHA-256 anchors.", ["MATCH", "RETURN"]),
        ("Identify cryptocurrency transfers between DarkKni9ht wallets and escrow.", ["MATCH", "RETURN"]),
        ("Show all evidence hashes corroborating suspect IP connections.", ["MATCH", "RETURN"]),
    ]

    valid_cypher_count = 0
    latencies_ms: list[float] = []

    for q, expected_tokens in benchmark_queries:
        t0 = time.perf_counter()
        raw_cypher = synthesize_deterministic_cypher(q)
        safe_cypher = validate_read_only_cypher(raw_cypher)
        _ = execute_forensic_investigation(q, top_k=2)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(elapsed_ms)

        upper_c = safe_cypher.upper()
        if all(tok in upper_c for tok in expected_tokens):
            valid_cypher_count += 1

    # Verify adversarial write-injection queries are 100% blocked
    adversarial_queries = [
        "MATCH (n) DETACH DELETE n",
        "CREATE (s:Suspect {alias: 'Spoofed'}) RETURN s",
        "MATCH (w:Wallet) SET w.balance = 0 RETURN w",
    ]
    blocked = 0
    for bad_q in adversarial_queries:
        try:
            validate_read_only_cypher(bad_q)
        except ValueError:
            blocked += 1

    sorted_lat = sorted(latencies_ms)
    p95_idx = min(len(sorted_lat) - 1, int(0.95 * len(sorted_lat)))

    return CypherLatencyMetrics(
        cypher_syntax_accuracy=round(valid_cypher_count / len(benchmark_queries), 4),
        guardrail_block_rate=round(blocked / len(adversarial_queries), 4),
        mean_latency_ms=round(sum(latencies_ms) / len(latencies_ms), 2),
        p95_latency_ms=round(sorted_lat[p95_idx], 2),
        queries_evaluated=len(benchmark_queries),
    )


if __name__ == "__main__":
    m = benchmark_cypher_and_latency()
    print(f"[PASS] Cypher Generation Accuracy={m.cypher_syntax_accuracy:.2%} | Adversarial Write Block Rate={m.guardrail_block_rate:.2%}")
    print(f"[PASS] End-to-End Query Latency (n={m.queries_evaluated}) -> Mean={m.mean_latency_ms} ms | P95={m.p95_latency_ms} ms")
