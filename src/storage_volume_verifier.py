from pathlib import Path
import re


def verify_docker_airgap_and_volumes(
    dockerfile_path: str = "Dockerfile",
    compose_path: str = "docker-compose.yml",
) -> dict:
    """Validates Dockerfile and docker-compose.yml for air-gapped isolation and persistent storage."""
    df_text = Path(dockerfile_path).read_text(encoding="utf-8")
    dc_text = Path(compose_path).read_text(encoding="utf-8")

    required_services = ["neo4j:", "qdrant:", "ollama:", "forensic-ui:"]
    missing_services = [s.rstrip(":") for s in required_services if s not in dc_text]
    if missing_services:
        raise AssertionError(f"Missing required services in docker-compose.yml: {missing_services}")

    required_volumes = [
        "neo4j_data:/data",
        "neo4j_logs:/logs",
        "qdrant_storage:/qdrant/storage",
        "ollama_models:/root/.ollama",
        "forensic_reports:/app/reports",
    ]
    missing_volumes = [v for v in required_volumes if v not in dc_text]
    if missing_volumes:
        raise AssertionError(f"Missing persistent volume mounts: {missing_volumes}")

    if "internal: true" not in dc_text:
        raise AssertionError("Air-gapped internal network flag (internal: true) not configured.")

    if "EXPOSE 8501" not in df_text or "dashboard_app.py" not in df_text:
        raise AssertionError("Dockerfile missing Streamlit port 8501 or dashboard entrypoint.")

    declared_top_volumes = re.findall(r"^\s{2}([a-z0-9_]+):\s*$", dc_text, flags=re.MULTILINE)
    return {
        "services": [s.rstrip(":") for s in required_services],
        "persistent_mounts": required_volumes,
        "declared_volumes": declared_top_volumes,
        "airgap_internal_network": True,
    }


if __name__ == "__main__":
    audit = verify_docker_airgap_and_volumes()
    print(f"[PASS] Verified container services in docker-compose.yml: {audit['services']}")
    print(f"[PASS] Verified persistent storage volumes for Neo4j & Qdrant: {audit['persistent_mounts']}")
    print(f"[PASS] Verified air-gapped network isolation (internal=True) & Streamlit Dockerfile entrypoint")
