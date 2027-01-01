<div align="center">

<img src="./assets/jarvis_hero.svg" alt="PROJECT_JARVIS_ Animated Banner" width="100%" />

# 🤖 PROJECT_JARVIS_

**A **Linux** AI terminal & voice assistant powered by local Ollama models (`llama3.1` & `qwen2.5-coder:7b`), voice I/O (`SpeechRecognition` + `edge-tts`), live web/RSS search, and approval-gated shell execution.**

[![Ollama](https://img.shields.io/badge/LLM-Ollama%20Local-22d3ee?style=for-the-badge)](./JARVIS_INSTALL_GUIDE/README.md)
[![Version](https://img.shields.io/badge/Latest-J.A.R.V.I.S%20v12.0-fbbf24?style=for-the-badge)](./JARVIS_INSTALL_GUIDE/PYTHON_TUNED_CODES/FINAL_VER/README.md)
[![Commands](https://img.shields.io/badge/Slash%20Commands-27-38bdf8?style=for-the-badge)](./JARVIS_INSTALL_GUIDE/PYTHON_TUNED_CODES/FINAL_VER/README.md)
[![Privacy](https://img.shields.io/badge/Cloud%20Required-No%20(Optional%20Live%20Search)-4ade80?style=for-the-badge)](./JARVIS_INSTALL_GUIDE/PYTHON_TUNED_CODES/FINAL_VER/README.md)

[Quick Start](#-quick-start) • [Features](#-what-jarvis-can-do) • [Architecture](#-architecture--evolution) • [Repository Map](#-repository-map) • [Improve & Extend](#-how-to-use--improve-it-for-yourself)

</div>

---

**Platform:** Designed for **Linux** (tested on Ubuntu — imports `readline`, which standard Python on Windows does not include, and setup uses `apt`).

> **Privacy:** The AI models run locally with Ollama. Voice input, voice output and web search use online services.

> **Safety:** Read every command before pressing `y`, especially with `sudo`.

---

## What is this?
**J.A.R.V.I.S.** (*Just A Rather Very Intelligent System*) is a personal Python AI assistant that runs **on your own computer** using **Ollama** instead of paid cloud chat APIs. You can talk to it by **typing or speaking**, let it read/write files or run terminal commands **with your approval**, search live web & news feeds, play songs/videos, and remember past facts and fixes between sessions.

## Which file should I run?
- I want the **full latest assistant (`v12.0`)** → [open `FINAL_VER/` (`jarvis_final.py`)](./JARVIS_INSTALL_GUIDE/PYTHON_TUNED_CODES/FINAL_VER/README.md)
- I want to **set up Ollama, Python & voice audio** first → [open `JARVIS_INSTALL_GUIDE/`](./JARVIS_INSTALL_GUIDE/README.md)
- I want to **compare earlier lightweight builds (`ver_1`–`ver_5`)** → [open `PYTHON_TUNED_CODES/`](./JARVIS_INSTALL_GUIDE/PYTHON_TUNED_CODES/README.md)
- I want the **full PDF reference manual** → [open `MY_JARVIS_DOCUMENTATION/`](./MY_JARVIS_DOCUMENTATION/README.md)

---

## ⚡ Quick Start

### Get the code
```bash
git clone https://github.com/M-logeshwaran/PROJECT_JARVIS_.git
cd PROJECT_JARVIS_
```

<details open>
<summary><b>1. Install Ollama & pull the local AI models</b></summary>

```bash
# Linux / macOS: https://ollama.com
ollama pull llama3.1
ollama pull qwen2.5-coder:7b
```
</details>

<details>
<summary><b>2. Install Python & system audio packages</b></summary>

```bash
sudo apt install python3-venv python3-dev mpg123 portaudio19-dev
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Optional: enable NewsAPI inside /live mode
export NEWSAPI_KEY=your_key_here
```
</details>

<details>
<summary><b>3. Launch J.A.R.V.I.S. v12.0</b></summary>

```bash
python3 JARVIS_INSTALL_GUIDE/PYTHON_TUNED_CODES/FINAL_VER/jarvis_final.py
```
Type `/help` inside JARVIS to browse all 27 slash commands!
</details>

---

## 🌟 What JARVIS Can Do

| Capability | Details |
| :--- | :--- |
| **Dual Local LLMs** | Picks between `llama3.1` (general reasoning) and `qwen2.5-coder:7b` (coding tasks) via Ollama — handles both old and new `ollama-python` APIs. |
| **Voice In + Neural Voice Out** | Mic STT (`SpeechRecognition` + `pyaudio`), neural TTS (`edge-tts` + `mpg123`), separate `/voicein` & `/voiceout` toggles, and a **dark Tkinter Voice Waveform Window**. |
| **Brain-First Pipeline** | Routes each message across Knowledge, Local Tools, Live Mode (`RSS` + `DDGS` + optional `NEWSAPI_KEY`), or Web Search — then synthesizes via Ollama. |
| **Safe Terminal Agent** | Pre-execution `compile()` syntax check, **press `'e'` to edit any command before running**, 5-type error classifier, max 1 retry, and SHA-256 file change tracking. |
| **Persistent Memory** | Automatically stores facts, sessions, command DB, error fixes, hashes & sysinfo across **7 `.jarvis_*.json` files**. |
| **Media & Diagrams** | Plays songs (Spotify → YouTube fallback), opens videos/URLs in Firefox, and renders structured ASCII flowcharts & diagrams. |

---

## 🧱 Architecture & Evolution

<img src="./assets/jarvis_pipeline.svg" alt="JARVIS Brain-First Request Pipeline" width="100%" />

### Version Progression (`ver_1` → `v12.0 Final`)
<img src="./assets/jarvis_evolution.svg" alt="JARVIS Evolution Timeline" width="100%" />

### Safe Execution State Machine & 7 Memory Files
<img src="./assets/jarvis_memory_safety.svg" alt="JARVIS Safe Execution and Memory" width="100%" />

---

## 📂 Repository Map

```text
PROJECT_JARVIS_/
├── README.md                                          ← You are here
├── LICENSE                                            ← MIT License
├── requirements.txt                                   ← Python dependencies
├── assets/                                            ← 4 fresh animated SVGs ([README](./assets/README.md))
├── JARVIS_INSTALL_GUIDE/                              ← Ollama + Python + Audio setup ([README](./JARVIS_INSTALL_GUIDE/README.md))
│   └── PYTHON_TUNED_CODES/                            ← All 5 iterative builds ([README](./JARVIS_INSTALL_GUIDE/PYTHON_TUNED_CODES/README.md))
│       ├── jarvis_ver_1.py .. jarvis_ver_5.py
│       └── FINAL_VER/                                 ← Latest v12.0 assistant ([README](./JARVIS_INSTALL_GUIDE/PYTHON_TUNED_CODES/FINAL_VER/README.md))
│           └── jarvis_final.py                        (5,060 lines)
└── MY_JARVIS_DOCUMENTATION/                           ← Complete PDF manual ([README](./MY_JARVIS_DOCUMENTATION/README.md))
    └── JARVIS_DOCUMENTATION.md.pdf                    (~817 KB)
```

---

## 🔧 How to Use & Improve It for Yourself

- **Run on modest hardware:** Swap `llama3.1` / `qwen2.5-coder:7b` for smaller Ollama tags (e.g., `llama3.2:3b` or `qwen2.5-coder:3b`) using `/model` right inside JARVIS.
- **Modularize `jarvis_final.py`:** Splitting the 5,060-line script into `voice.py`, `memory.py`, `web.py`, `executor.py`, and `ui_wave.py` makes adding new tools or unit tests effortless.
- **Add offline STT:** Swap `SpeechRecognition`'s online recognizer for `faster-whisper` or `vosk` for 100% air-gapped voice control.

---

Released under the [MIT License](./LICENSE).
