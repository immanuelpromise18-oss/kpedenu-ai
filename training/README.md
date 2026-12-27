# Train Your Own `Kpedenu-1.7B` / `Kpedenu-4B` Custom Model

Kpedenu AI includes a zero-cost, **Apache-2.0** fine-tuning pipeline built on **Qwen3-1.7B** (~1.1 GB quantized) and **Qwen3-4B** (~2.5 GB quantized). Because fine-tuning runs on a **free Google Colab T4 GPU (15 GB VRAM)**, you can train your own custom brain even on a CPU-only laptop.

| Model | Base Weights (Apache-2.0) | Quantized Size (`Q4_K_M`) | Best For |
| --- | --- | --- | --- |
| **`Kpedenu-1.7B`** | `Qwen3-1.7B` | ~1.1 GB | Everyday laptops, CPU-only Built-In Brain & Android |
| **`Kpedenu-4B`** | `Qwen3-4B` | ~2.5 GB | Desktop Pro (stronger reasoning & multi-step tool calls) |

## 4-Step Workflow

### 1. Generate the Training Dataset Locally
Pure Python stdlib — zero extra packages required. Auto-reads all **28 specialists** (`agents/`) and **29 skills** (`skills/`), plus tool-calling, anti-hallucination, Draft-First, and Sentinel safety examples:

```bash
python3 training/generate_dataset.py
```

Outputs `training/data/train.jsonl`, `training/data/val.jsonl`, and `training/data/stats.json` (gitignored automatically).

### 2. Fine-Tune Free on Google Colab T4
1. Open [`Kpedenu_1_7B_Colab_FineTune.ipynb`](./Kpedenu_1_7B_Colab_FineTune.ipynb) in [Google Colab](https://colab.research.google.com/).
2. Select **Runtime -> Change runtime type -> T4 GPU**.
3. Pick `MODEL_SIZE = "1.7B"` (or `"4B"`).
4. Click **Runtime -> Run all**. It trains with **Unsloth + QLoRA**, runs 4 live sanity checks, and exports `kpedenu-1.7b-q4_k_m.gguf`.

### 3. Install into Kpedenu AI (Zero Ollama, Zero API Keys)
Download `kpedenu-1.7b-q4_k_m.gguf` from Colab and run:

```bash
python3 training/install_gguf.py ~/Downloads/kpedenu-1.7b-q4_k_m.gguf
```

`EmbeddedBrainManager` automatically prioritizes any `kpedenu*.gguf` file inside `~/.kpedenu-ai/models/` (or `resources/models/`) ahead of legacy `openskill*.gguf` and generic GGUF models.

### 4. Optional: Register with Ollama
```bash
python3 training/install_gguf.py ~/Downloads/kpedenu-1.7b-q4_k_m.gguf --ollama
# or manually with the included Modelfile:
ollama create kpedenu:1.7b -f training/Modelfile.kpedenu
```

## Files in `training/`
- `generate_dataset.py` — Pure-stdlib dataset generator & secret/schema validator
- `Kpedenu_1_7B_Colab_FineTune.ipynb` — Free Colab T4 QLoRA notebook + GGUF export
- `install_gguf.py` — 1-command local installer into `~/.kpedenu-ai/models/`
- `Modelfile.kpedenu` — Ready-to-use Ollama Modelfile
