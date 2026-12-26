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
    fallback_models: list[str] = field(default_factory=list)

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
    max_steps: int = 30
    approval_timeout_s: float = 24.0
    providers: list[ProviderEndpoint] = field(default_factory=list)

    @classmethod
    def default(cls, repo_root: Path | None = None, workspace_dir: Path | None = None) -> "EngineConfig":
        root = (repo_root or Path(__file__).resolve().parents[3]).resolve()
        _load_dotenv(root / ".env")
        ws = (workspace_dir or root).resolve()
        data_dir = Path(os.environ.get("MYAGENT_DATA_DIR", str(root / ".myagent_data"))).resolve()
        data_dir.mkdir(parents=True, exist_ok=True)

        has_cloud_key = bool(os.environ.get("OMNIROUTE_API_KEY", "").strip())

        cloud_model = os.environ.get("OMNIROUTE_MODEL", "auto")
        cloud_base = os.environ.get("OMNIROUTE_BASE_URL", "http://127.0.0.1:20128/v1")
        raw_fallbacks = os.environ.get("OMNIROUTE_FALLBACK_MODELS", "").strip()
        if raw_fallbacks:
            fallback_models = [m.strip() for m in raw_fallbacks.split(",") if m.strip() and m.strip() != cloud_model]
        elif "generativelanguage.googleapis.com" in cloud_base:
            fallback_models = [
                m
                for m in (
                    "models/gemini-3.1-flash-lite",
                    "models/gemini-3-flash-preview",
                    "models/gemini-3.1-flash-lite-preview",
                )
                if m != cloud_model
            ]
        else:
            fallback_models = []

        cloud_ep = ProviderEndpoint(
            name="omniroute",
            base_url=cloud_base,
            model=cloud_model,
            api_key_env="OMNIROUTE_API_KEY",
            is_local=False,
            timeout_s=15.0,
            fallback_models=fallback_models,
        )
        embedded_ep = ProviderEndpoint(
            name="embedded-brain",
            base_url=os.environ.get("EMBEDDED_LLM_URL", "http://127.0.0.1:11435/v1"),
            model=os.environ.get("EMBEDDED_LLM_MODEL", "qwen2.5-1.5b-instruct"),
            is_local=True,
            timeout_s=120.0,
        )
        ollama_fast_ep = ProviderEndpoint(
            name="ollama-fast",
            base_url=os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1"),
            model=os.environ.get("OLLAMA_FAST_MODEL", "qwen3:1.7b"),
            is_local=True,
            timeout_s=60.0,
        )
        ollama_coder_ep = ProviderEndpoint(
            name="ollama-coder",
            base_url=os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1"),
            model=os.environ.get("OLLAMA_CODER_MODEL", "qwen3.5:4b"),
            is_local=True,
            timeout_s=90.0,
        )

        # If user has NOT added an API key yet, Built-In Embedded Brain is FIRST!
        if has_cloud_key:
            providers = [cloud_ep, embedded_ep, ollama_fast_ep, ollama_coder_ep]
        else:
            providers = [embedded_ep, ollama_fast_ep, ollama_coder_ep, cloud_ep]

        return cls(
            repo_root=root,
            workspace_dir=ws,
            db_path=data_dir / "myagent.db",
            memory_dir=root / "memory",
            skills_dir=root / "skills",
            agents_dir=root / "agents",
            providers=providers,
        )
