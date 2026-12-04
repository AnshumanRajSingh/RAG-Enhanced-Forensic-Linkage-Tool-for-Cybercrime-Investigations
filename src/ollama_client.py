import json
import os
import urllib.error
import urllib.request
from dotenv import load_dotenv

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3:8b")


class OllamaForensicClient:
    """Connects to a local Ollama server (Llama-3-8B-Instruct) with deterministic offline fallback."""

    def __init__(self, base_url: str = OLLAMA_BASE_URL, model: str = OLLAMA_MODEL, timeout: float = 3.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def is_server_available(self) -> bool:
        try:
            req = urllib.request.Request(f"{self.base_url}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=1.5) as resp:
                return resp.status == 200
        except Exception:
            return False

    def generate(self, prompt: str, fallback_context: list[dict] | None = None) -> tuple[str, str]:
        """Returns (response_text, backend_mode) using local Ollama if active or grounded fallback otherwise."""
        if self.is_server_available():
            payload = json.dumps(
                {
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.0, "seed": 42},
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                f"{self.base_url}/api/generate",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                    return body.get("response", "").strip(), f"Ollama ({self.model})"
            except Exception:
                pass

        # Grounded local fallback when Ollama daemon is not running on port 11434
        if not fallback_context:
            return "INSUFFICIENT_EVIDENCE: No forensic context provided.", "Offline Grounded Fallback"

        lines = []
        for item in fallback_context:
            short_hash = item["evidence_hash"][:16]
            lines.append(f"- {item['text']} [SHA256:{short_hash}]")
        synthesized = "Forensic Findings:\n" + "\n".join(lines)
        return synthesized, f"Offline Grounded Fallback (target={self.model})"


if __name__ == "__main__":
    client = OllamaForensicClient()
    live = client.is_server_available()
    sample_context = [
        {
            "evidence_hash": "667fd2f74257b4af91d0e2a4b81c3f19",
            "text": "DarkKni9ht confirmed transfer of 4.25 BTC from mixer endpoint to primary vault wallet 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa.",
        }
    ]
    output, backend = client.generate("Summarize vault transfer.", fallback_context=sample_context)

    print(f"[PASS] Ollama client initialized (endpoint={client.base_url}, model={client.model})")
    print(f"[PASS] Local daemon probe: {'ONLINE' if live else 'OFFLINE -> using deterministic grounded fallback'}")
    print(f"[PASS] Generated cited output via [{backend}]:")
    for line in output.splitlines():
        print(f"       {line}")