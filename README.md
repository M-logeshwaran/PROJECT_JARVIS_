<div align="center">

<img src="./assets/jarvis_hero.svg" alt="PROJECT_JARVIS_ Animated Banner" width="100%" />

# 🤖 PROJECT_JARVIS_

**Multi-project workspace for the J.A.R.V.I.S. personal AI ecosystem — local LLM terminal assistant, robotics control, embedded firmware, and custom local models.**

[![Active Project](https://img.shields.io/badge/Active-jarvis__kernel%20v12.0-22d3ee?style=for-the-badge)](./jarvis_kernel/README.md)
[![Planned Projects](https://img.shields.io/badge/Planned-3%20Modules-fbbf24?style=for-the-badge)](#-projects)
[![License](https://img.shields.io/badge/License-MIT-4ade80?style=for-the-badge)](./jarvis_kernel/LICENSE)

[Projects](#-projects) • [Quick Start](#-quick-start-jarvis_kernel) • [Repository Structure](#-repository-structure) • [License](./jarvis_kernel/LICENSE)

</div>

---

## 📦 Projects

Each component of the J.A.R.V.I.S. ecosystem lives in its own top-level folder. Only implemented projects have folders on disk; planned modules are listed below without empty placeholder directories.

| Project | Status | Description | Documentation |
| :--- | :---: | :--- | :--- |
| **`jarvis_kernel`** | 🟢 **Active** | Linux AI terminal & voice assistant (`v12.0`, `jarvis_final.py`) powered by local Ollama models (`llama3.1` & `qwen2.5-coder:7b`), voice I/O, live web/RSS search, persistent memory, and approval-gated shell execution. Includes archived `ver_1`–`ver_5` scripts and full PDF/Markdown documentation. | [`jarvis_kernel/README.md`](./jarvis_kernel/README.md) |
| **`jarvis_rover`** | 🟡 **Planned** | Autonomous & teleoperated rover control stack integration. | *In development* |
| **`jarvis_embedded`** | 🟡 **Planned** | Low-level embedded firmware for Arduino, ESP32, and STM32 microcontrollers. | *In development* |
| **`jarvis_llm`** | 🟡 **Planned** | Custom local language model setup, tuning, and serving pipeline. | *In development* |

---

## ⚡ Quick Start (`jarvis_kernel`)

```bash
git clone https://github.com/M-logeshwaran/PROJECT_JARVIS_.git
cd PROJECT_JARVIS_/jarvis_kernel

# Create a virtual environment and install Python packages (Linux / Ubuntu)
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Launch J.A.R.V.I.S. v12.0 (requires Ollama running with llama3.1)
python3 jarvis_final.py
```

For full system packages (`mpg123`, `portaudio19-dev`, `yt-dlp`), Ollama model setup, slash commands, privacy notes, and troubleshooting, see [`jarvis_kernel/README.md`](./jarvis_kernel/README.md).

---

## 📂 Repository Structure

```text
PROJECT_JARVIS_/
├── README.md                          ← Project index (you are here)
├── assets/                            ← Shared animated SVG banners & diagrams ([README](./assets/README.md))
│   ├── jarvis_hero.svg
│   ├── jarvis_pipeline.svg
│   ├── jarvis_evolution.svg
│   └── jarvis_memory_safety.svg
└── jarvis_kernel/                     ← Active project: terminal & voice AI assistant
    ├── README.md                      ← Setup, run steps, commands & architecture
    ├── LICENSE                        ← MIT License
    ├── requirements.txt               ← Python dependencies for jarvis_kernel
    ├── jarvis_final.py                ← Latest assistant release (v12.0, 5,060 lines)
    ├── archive/                       ← Historical builds: jarvis_ver_1.py .. jarvis_ver_5.py
    │   └── README.md
    └── docs/                          ← PDF manual & original JARVIS branch guides
        ├── README.md
        ├── JARVIS_DOCUMENTATION.md.pdf
        ├── INSTALL_GUIDE_ORIGINAL.md
        └── V12_MANUAL_ORIGINAL.md
```

---

## 📜 History Note

- All active work is consolidated on **`main`**.
- The full commit history of the former `JARVIS` branch is preserved in `git log` (imported into `jarvis_kernel/` via `git subtree add`).

---

Released under the [MIT License](./jarvis_kernel/LICENSE).
