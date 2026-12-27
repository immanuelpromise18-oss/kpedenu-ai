"""Built-in Embedded Brain manager (llama.cpp llama-server + free open-weight GGUF model).

Works with ZERO Ollama and ZERO API keys:
1. Checks bundled `resources/models/*.gguf` (for offline installers) or `~/.kpedenu-ai/models/*.gguf`.
2. Can download a compact (<1.2 GB) open-weight GGUF model on first run (no login/key required).
3. Launches `llama-server` on 127.0.0.1:11435/v1 (OpenAI-compatible) with lean 4K CPU context.
"""

from __future__ import annotations

import asyncio
import os
import shutil
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_GGUF_NAME = "qwen2.5-1.5b-instruct-q4_k_m.gguf"
DEFAULT_GGUF_URL = (
    "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/"
    "qwen2.5-1.5b-instruct-q4_k_m.gguf"
)


@dataclass
class EmbeddedBrainStatus:
    server_binary: str | None
    model_path: str | None
    ready: bool
    endpoint: str
    default_model_name: str


class EmbeddedBrainManager:
    def __init__(self, repo_root: Path, port: int = 11435) -> None:
        self.repo_root = repo_root.resolve()
        self.port = port
        self.models_dir = Path(
            os.environ.get("KPEDENU_MODELS_DIR")
            or os.environ.get("OPENSKILL_MODELS_DIR")
            or str(Path.home() / ".kpedenu-ai" / "models")
        )
        self.bundled_models_dir = self.repo_root / "resources" / "models"
        self.bundled_bin_dir = self.repo_root / "resources" / "bin"
        self._proc: asyncio.subprocess.Process | None = None

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    def find_server_binary(self) -> Path | None:
        for name in ("llama-server", "llama-server.exe"):
            candidate = self.bundled_bin_dir / name
            if candidate.is_file():
                return candidate
        system_bin = shutil.which("llama-server")
        return Path(system_bin) if system_bin else None

    def find_model_file(self) -> Path | None:
        for directory in (self.bundled_models_dir, self.models_dir):
            if directory.is_dir():
                ggufs = sorted(directory.glob("*.gguf"))
                if ggufs:
                    custom = [p for p in ggufs if p.name.lower().startswith("kpedenu")]
                    if custom:
                        return custom[0]
                    legacy = [p for p in ggufs if p.name.lower().startswith("openskill")]
                    return legacy[0] if legacy else ggufs[0]
        return None

    def status(self) -> EmbeddedBrainStatus:
        srv = self.find_server_binary()
        mdl = self.find_model_file()
        return EmbeddedBrainStatus(
            server_binary=str(srv) if srv else None,
            model_path=str(mdl) if mdl else None,
            ready=bool(srv and mdl),
            endpoint=self.base_url,
            default_model_name=DEFAULT_GGUF_NAME,
        )

    def build_command(self, server_bin: Path, model_file: Path, ctx_size: int = 4096) -> list[str]:
        return [
            str(server_bin),
            "-m",
            str(model_file),
            "--host",
            "127.0.0.1",
            "--port",
            str(self.port),
            "--ctx-size",
            str(ctx_size),
        ]

    async def download_default_model(self) -> Path:
        self.models_dir.mkdir(parents=True, exist_ok=True)
        dest = self.models_dir / DEFAULT_GGUF_NAME
        if dest.is_file():
            return dest

        def _fetch() -> None:
            tmp = dest.with_suffix(".gguf.part")
            urllib.request.urlretrieve(DEFAULT_GGUF_URL, str(tmp))
            tmp.replace(dest)

        await asyncio.to_thread(_fetch)
        return dest

    async def ensure_running(self) -> dict[str, Any]:
        if self._proc and self._proc.returncode is None:
            return {"ok": True, "endpoint": self.base_url, "already_running": True}
        st = self.status()
        if not st.server_binary or not st.model_path:
            return {
                "ok": False,
                "endpoint": self.base_url,
                "error": "Built-in llama-server binary or GGUF model not installed yet.",
                "status": st.__dict__,
            }
        cmd = self.build_command(Path(st.server_binary), Path(st.model_path))
        self._proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        return {"ok": True, "endpoint": self.base_url, "pid": self._proc.pid}

    async def stop(self) -> None:
        if self._proc and self._proc.returncode is None:
            self._proc.terminate()
            try:
                await asyncio.wait_for(self._proc.wait(), timeout=3.0)
            except asyncio.TimeoutError:
                self._proc.kill()
        self._proc = None
