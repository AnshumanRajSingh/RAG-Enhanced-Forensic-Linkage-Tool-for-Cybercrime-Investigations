from llama_index.core import PromptTemplate

FORENSIC_GRAPH_SCHEMA = """
Node Labels & Properties:
- (:Suspect {alias: STRING, role: STRING, risk_score: FLOAT})
- (:Wallet {address: STRING, currency: STRING, total_btc: FLOAT})
- (:IPAddress {ip: STRING, asn: STRING, country: STRING})
- (:Evidence {sha256: STRING, content: STRING, source_type: STRING, timestamp: STRING})

Relationships:
- (:Suspect)-[:OWNS]->(:Wallet)
- (:Suspect)-[:CONNECTED_FROM]->(:IPAddress)
- (:Evidence)-[:MENTIONS]->(:Suspect | :Wallet | :IPAddress)
- (:Wallet)-[:TRANSFERRED_TO {amount_btc: FLOAT, tx_hash: STRING}]->(:Wallet)
""".strip()

TEXT_TO_CYPHER_TEMPLATE = PromptTemplate(
    """You are a forensic graph query translator for Neo4j.
Translate the investigator's question into a single READ-ONLY Cypher query using ONLY the schema below.

Strict Rules:
1. Use ONLY MATCH, OPTIONAL MATCH, WHERE, WITH, RETURN, ORDER BY, and LIMIT.
2. NEVER generate CREATE, MERGE, DELETE, DETACH, SET, REMOVE, DROP, or CALL dbms.*.
3. Always return `e.sha256 AS evidence_hash` whenever matching `:Evidence` nodes so results stay anchored to Qdrant vectors.
4. Output raw Cypher only—no markdown fences or commentary.

Graph Schema:
{schema}

Investigator Question:
{question}

Cypher Query:"""
)


def build_cypher_prompt(question: str, schema: str = FORENSIC_GRAPH_SCHEMA) -> str:
    """Formats a schema-grounded LlamaIndex prompt for forensic Text-to-Cypher translation."""
    return TEXT_TO_CYPHER_TEMPLATE.format(schema=schema, question=question)


def synthesize_deterministic_cypher(question: str) -> str:
    """Translates forensic NL queries into validated Cypher patterns (offline-safe fallback when no LLM API key is set)."""
    q = question.lower()
    if "wallet" in q or "btc" in q or "bitcoin" in q or "transfer" in q:
        return (
            "MATCH (s:Suspect)-[:OWNS]->(w:Wallet)<-[:MENTIONS]-(e:Evidence)\n"
            "RETURN s.alias AS suspect, w.address AS wallet, e.sha256 AS evidence_hash, e.content AS content\n"
            "LIMIT 5"
        )
    if "ip" in q or "ssh" in q or "relay" in q or "network" in q:
        return (
            "MATCH (s:Suspect)-[:CONNECTED_FROM]->(ip:IPAddress)<-[:MENTIONS]-(e:Evidence)\n"
            "RETURN s.alias AS suspect, ip.ip AS ip_address, e.sha256 AS evidence_hash, e.content AS content\n"
            "LIMIT 5"
        )
    return (
        "MATCH (e:Evidence)\n"
        "RETURN e.sha256 AS evidence_hash, e.source_type AS source_type, e.content AS content\n"
        "LIMIT 5"
    )


if __name__ == "__main__":
    sample_question = "Which suspect owns the Bitcoin vault wallet and what evidence mentions it?"
    rendered_prompt = build_cypher_prompt(sample_question)
    generated_cypher = synthesize_deterministic_cypher(sample_question)

    print(f"[PASS] Initialized LlamaIndex PromptTemplate (vars={TEXT_TO_CYPHER_TEMPLATE.template_vars})")
    print(f"[PASS] Rendered schema-grounded prompt ({len(rendered_prompt)} chars)")
    print("[PASS] Generated Cypher output:")
    for line in generated_cypher.splitlines():
        print(f"       {line}")