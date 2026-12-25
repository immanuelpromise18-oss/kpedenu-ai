"""Configuration for MyAgent's offline-first engine."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ProviderEndpoint:
    name: str
    base_url: str
    model: str
    api_key_env: str = ""
    is_local: bool = False
    timeout_s: float = 45.0

    @property
    def api_key(self) -> str:
        if not self.api_key_env:
            return "local"
        return os.environ.get(self.api_key_env, "") or "local"


def _load_dotenv(env_path: Path) -> None:
    """Load simple KEY=VALUE pairs from repo .env without overriding existing env vars."""
    if not env_path.is_file():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


@dataclass
class EngineConfig:
    repo_root: Path
    workspace_dir: Path
    db_path: Path
    memory_dir: Path
    skills_dir: Path
    agents_dir: Path
    max_steps: int = 20
    approval_timeout_s: float = 24.0
    providers: list[ProviderEndpoint] = field(default_factory=list)

    @classmethod
    def default(cls, repo_root: Path | None = None, workspace_dir: Path | None = None) -> "EngineConfig":
        root = (repo_root or Path(__file__).resolve().parents[3]).resolve()
        _load_dotenv(root / ".env")
        ws = (workspace_dir or root).resolve()
        data_dir = Path(os.environ.get("MYAGENT_DATA_DIR", str(root / ".myagent_data"))).resolve()
        data_dir.mkdir(parents=True, exist_ok=True)

        providers = [
            # 1. Primary online router: OmniRoute (pools both Google accounts + free providers)
            ProviderEndpoint(
                name="omniroute",
                base_url=os.environ.get("OMNIROUTE_BASE_URL", "http://127.0.0.1:20128/v1"),
                model=os.environ.get("OMNIROUTE_MODEL", "auto"),
                api_key_env="OMNIROUTE_API_KEY",
                is_local=False,
                timeout_s=15.0,
            ),
            # 2. Ultra-fast <2GB local CPU Ollama model (1.4 GB, responsive offline 6 AM - 7 PM)
            ProviderEndpoint(
                name="ollama-fast",
                base_url=os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1"),
                model=os.environ.get("OLLAMA_FAST_MODEL", "qwen3:1.7b"),
                is_local=True,
                timeout_s=120.0,
            ),
            # 3. Secondary local Ollama model
            ProviderEndpoint(
                name="ollama-coder",
                base_url=os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1"),
                model=os.environ.get("OLLAMA_CODER_MODEL", "qwen3.5:4b"),
                is_local=True,
                timeout_s=180.0,
            ),
        ]

        return cls(
            repo_root=root,
            workspace_dir=ws,
            db_path=data_dir / "myagent.db",
            memory_dir=root / "memory",
            skills_dir=root / "skills",
            agents_dir=root / "agents",
            providers=providers,
        )
