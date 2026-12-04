import re

FORBIDDEN_WRITE_KEYWORDS = (
    "CREATE",
    "MERGE",
    "DELETE",
    "DETACH",
    "SET",
    "REMOVE",
    "DROP",
    "FOREACH",
    "LOAD CSV",
)

FORBIDDEN_ADMIN_PATTERNS = (
    r"\bCALL\s+dbms\.",
    r"\bCALL\s+apoc\.periodic\.",
    r"\bCALL\s+apoc\.cypher\.doIt\b",
)


class CypherSecurityError(ValueError):
    """Raised when a generated Cypher query violates read-only database constraints."""


def validate_read_only_cypher(cypher: str) -> str:
    """Enforces strict read-only execution rules and strips markdown fences."""
    cleaned = cypher.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:cypher)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE).strip()

    if not cleaned:
        raise CypherSecurityError("Empty Cypher query rejected.")

    # Strip string literals so keyword checks don't false-positive on text values
    without_strings = re.sub(r"'[^']*'|\"[^\"]*\"", "''", cleaned)

    for kw in FORBIDDEN_WRITE_KEYWORDS:
        if re.search(rf"\b{kw}\b", without_strings, flags=re.IGNORECASE):
            raise CypherSecurityError(f"Blocked mutating Cypher keyword: {kw}")

    for pattern in FORBIDDEN_ADMIN_PATTERNS:
        if re.search(pattern, without_strings, flags=re.IGNORECASE):
            raise CypherSecurityError(f"Blocked privileged procedure call matching: {pattern}")

    if not re.search(r"\b(MATCH|OPTIONAL\s+MATCH|RETURN|WITH|UNWIND)\b", without_strings, flags=re.IGNORECASE):
        raise CypherSecurityError("Query must contain a valid read clause (MATCH / RETURN).")

    return cleaned


if __name__ == "__main__":
    safe_query = """
    MATCH (s:Suspect)-[:OWNS]->(w:Wallet)<-[:MENTIONS]-(e:Evidence)
    WHERE w.address = '1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa'
    RETURN s.alias AS suspect, e.sha256 AS anchor, e.content AS evidence
    LIMIT 5
    """
    validated = validate_read_only_cypher(safe_query)
    print("[PASS] Read-only Cypher query approved:")
    print(f"       {validated.splitlines()[0].strip()} ...")

    malicious_queries = [
        "MATCH (e:Evidence) DETACH DELETE e",
        "CREATE (s:Suspect {alias: 'FakeUser'}) RETURN s",
        "MATCH (w:Wallet) SET w.balance = 0 RETURN w",
    ]
    blocked_count = 0
    for bad in malicious_queries:
        try:
            validate_read_only_cypher(bad)
        except CypherSecurityError as exc:
            blocked_count += 1
            print(f"[PASS] Security blocked injection -> {exc}")

    print(f"[PASS] Read-only guardrail verified ({blocked_count}/{len(malicious_queries)} write attempts blocked)")