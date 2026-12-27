#!/usr/bin/env python3
"""Install a trained Kpedenu GGUF model into Kpedenu AI's Built-In Brain.

Copies the `.gguf` file into `KPEDENU_MODELS_DIR` (falling back to legacy
`OPENSKILL_MODELS_DIR`, defaulting to `~/.kpedenu-ai/models/`) so
`EmbeddedBrainManager` automatically detects and prioritizes it on port 11435
with zero Ollama and zero API keys required.

Optionally registers the model with local Ollama when `--ollama` is passed.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_OLLAMA_TAG = "kpedenu:1.7b"


def resolve_models_dir(override: Path | None = None) -> Path:
    if override is not None:
        return override.expanduser().resolve()
    env_dir = os.environ.get("KPEDENU_MODELS_DIR") or os.environ.get("OPENSKILL_MODELS_DIR")
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    return (Path.home() / ".kpedenu-ai" / "models").resolve()


def validate_gguf_file(src_path: Path, allow_mock: bool = False) -> None:
    if not src_path.is_file():
        raise FileNotFoundError(f"GGUF file not found: {src_path}")
    if src_path.suffix.lower() != ".gguf":
        raise ValueError(f"Expected a .gguf file, got: {src_path.name}")
    if not allow_mock:
        with src_path.open("rb") as fh:
            header = fh.read(4)
        if header != b"GGUF":
            raise ValueError(f"Invalid GGUF header in {src_path.name}: expected b'GGUF', got {header!r}")


def install_gguf(
    src_path: Path,
    models_dir: Path | None = None,
    register_ollama: bool = False,
    ollama_tag: str = DEFAULT_OLLAMA_TAG,
    allow_mock: bool = False,
) -> Path:
    source = src_path.expanduser().resolve()
    validate_gguf_file(source, allow_mock=allow_mock)

    dest_dir = resolve_models_dir(models_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / source.name

    tmp = dest.with_suffix(".gguf.part")
    shutil.copy2(source, tmp)
    tmp.replace(dest)

    if register_ollama:
        ollama_bin = shutil.which("ollama")
        if not ollama_bin:
            raise RuntimeError("Ollama CLI not found on PATH; omit --ollama to use Built-In Brain only.")
        modelfile = dest_dir / "Modelfile.kpedenu.installed"
        modelfile.write_text(
            f"FROM {dest}\n\n"
            "PARAMETER temperature 0.4\n"
            "PARAMETER num_ctx 4096\n\n"
            'SYSTEM """You are Kpedenu-1.7B, the offline-first AI partner inside Kpedenu AI."""\n',
            encoding="utf-8",
        )
        subprocess.run([ollama_bin, "create", ollama_tag, "-f", str(modelfile)], check=True)

    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install a trained Kpedenu GGUF model locally.")
    parser.add_argument("gguf_path", type=Path, help="Path to kpedenu-1.7b-q4_k_m.gguf")
    parser.add_argument("--models-dir", type=Path, default=None, help="Override target models directory")
    parser.add_argument("--ollama", action="store_true", help="Also register with local Ollama")
    parser.add_argument("--tag", default=DEFAULT_OLLAMA_TAG, help="Ollama tag (default: kpedenu:1.7b)")
    parser.add_argument("--allow-mock", action="store_true", help="Skip GGUF magic header check (for tests)")
    args = parser.parse_args(argv)

    installed = install_gguf(
        src_path=args.gguf_path,
        models_dir=args.models_dir,
        register_ollama=args.ollama,
        ollama_tag=args.tag,
        allow_mock=args.allow_mock,
    )
    print(f"Installed Kpedenu model -> {installed}")
    print("Restart Kpedenu AI to activate it automatically in the Built-In Brain.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
