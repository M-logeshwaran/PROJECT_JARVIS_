<div align="center">

<img src="../assets/jarvis_pipeline.svg" alt="JARVIS v12.0 Brain-First Pipeline" width="100%" />

# 🧠 `jarvis_kernel` — J.A.R.V.I.S. v12.0

**A Linux AI terminal & voice assistant powered by local Ollama models (`llama3.1` & `qwen2.5-coder:7b`), voice I/O (`SpeechRecognition` + `edge-tts`), live web/RSS search, persistent memory, and approval-gated shell execution.**

> **Navigation:** [← Repository Root](../README.md) • [Archived Versions (`archive/`)](./archive/README.md) • [Documentation (`docs/`)](./docs/README.md)

[![Ollama](https://img.shields.io/badge/LLM-Ollama%20Local-22d3ee?style=for-the-badge)](https://ollama.com)
[![Version](https://img.shields.io/badge/Latest-J.A.R.V.I.S%20v12.0-fbbf24?style=for-the-badge)](#%EF%B8%8F-what-jarvis_kernel-can-do)
[![Commands](https://img.shields.io/badge/Slash%20Commands-27-38bdf8?style=for-the-badge)](#%EF%B8%8F-all-27-slash-commands)
[![Platform](https://img.shields.io/badge/Platform-Linux%20(Ubuntu)-4ade80?style=for-the-badge)](#-setup--installation)

</div>

---

**Platform:** Designed for **Linux** (tested on Ubuntu — imports `readline`, which standard Python on Windows does not include, and system setup uses `apt`).

> **Privacy:** The AI models (`llama3.1`, `qwen2.5-coder:7b`) run locally via Ollama. Voice input (`SpeechRecognition` → `recognize_google`), voice output (`edge-tts`), and web/news search (`ddgs`, RSS, optional `NEWSAPI_KEY`) use online services.

> **Safety:** Every shell command requires explicit confirmation before execution. Read every command carefully before pressing `y` (or press `e` to edit it first), especially with `sudo`.

---

## 📁 Folder Layout

| Path | Role |
| :--- | :--- |
| `jarvis_final.py` | Latest flagship release (**v12.0 Brain-First Intelligence Edition**, 5,060 lines) |
| `requirements.txt` | Python package dependencies for `jarvis_kernel` |
| [`archive/`](./archive/README.md) | Earlier standalone builds (`jarvis_ver_1.py` – `jarvis_ver_5.py`) kept for reference |
| [`docs/`](./docs/README.md) | Full PDF manual (`JARVIS_DOCUMENTATION.md.pdf`) and original `JARVIS` branch guides |

---

## 🚀 Setup & Installation

### 1. Install Ollama & pull the local models
Install Ollama from https://ollama.com, ensure the server is running (`ollama serve`), and pull the default models configured in `jarvis_final.py`:

```bash
ollama pull llama3.1
ollama pull qwen2.5-coder:7b
ollama list
```

### 2. Install system packages (Ubuntu / Debian)
```bash
sudo apt install python3-venv python3-dev mpg123 portaudio19-dev
# Optional: Python Tkinter for the dark voice waveform window
sudo apt install python3-tk
# Optional: yt-dlp for YouTube video/song playback helpers
pip install yt-dlp
```

- `mpg123` — used by `VoiceEngine` to play synthesized `edge-tts` MP3 audio.
- `portaudio19-dev` — required to build/install `pyaudio` for microphone input.
- `yt-dlp`, `spotify`, `xdg-open` — optional CLI/desktop helpers invoked by media/browser actions.

### 3. Create a virtual environment & install Python dependencies
From the `jarvis_kernel/` directory:

```bash
cd jarvis_kernel
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

*(Note: `requirements.txt` covers `jarvis_final.py`. Legacy `archive/jarvis_ver_1.py` and `archive/jarvis_ver_2.py` also use `pyttsx3` instead of `edge-tts`.)*

### 4. Optional: NewsAPI key for `/live` mode
No API key is required for core chat, local tools, RSS feeds, or DuckDuckGo search (`ddgs`). To enable NewsAPI as a secondary source inside `/live` mode, export it in your shell (never hardcode keys in source):

```bash
export NEWSAPI_KEY=your_key_here
```

---

## ▶ Running `jarvis_kernel`

```bash
cd jarvis_kernel
source .venv/bin/activate
python3 jarvis_final.py
```

On startup, `jarvis_final.py` calls `check_ollama()` and exits cleanly with instructions if the Ollama server is unreachable or `llama3.1` is missing. Once inside, type `/help` to browse all slash commands.

### Default Runtime Configuration (`CONFIG` in `jarvis_final.py`)

| Key | Default | Description |
| :--- | :---: | :--- |
| `chat_model` | `"llama3.1"` | Default model for general conversation & reasoning |
| `coder_model` | `"qwen2.5-coder:7b"` | Model automatically chosen for coding tasks |
| `voice_enabled` | `False` | TTS voice output toggle (`/voiceout`) |
| `voice_input` | `False` | Microphone STT input toggle (`/voicein`) |
| `mic_timeout` / `mic_phrase` | `8` / `15` | Speech listen timeout & phrase duration limit (seconds) |
| `max_history` | `40` | Rolling conversation messages retained in memory |
| `stream_output` | `True` | Stream Ollama responses token-by-token (`/stream`) |
| `web_results` / `web_timelimit` | `8` / `"m"` | DuckDuckGo search result count & recency window |
| `max_retries` | `2` | Run once + auto-fix retry once (max 2 total attempts) |
| `dangerous` | 8 regex patterns | Flags `rm -rf`, `dd`, `mkfs`, `sudo rm`, `shutdown`, `reboot`, `pkill`, `killall` |

---

## 🛠️ What `jarvis_kernel` Can Do

| Capability | Details |
| :--- | :--- |
| **Dual Local LLMs** | Routes between `llama3.1` (general reasoning) and `qwen2.5-coder:7b` (coding tasks) via Ollama — supports both old dict and new object `ollama-python` APIs. |
| **Voice In + Neural Voice Out** | Mic STT (`SpeechRecognition` + `pyaudio`), neural TTS (`edge-tts` + `mpg123`), separate `/voicein` & `/voiceout` toggles, and an optional **dark Tkinter Voice Waveform Window**. |
| **Brain-First Pipeline** | Routes messages across local knowledge/tools, live mode (RSS + `NEWSAPI_KEY` + `ddgs`/`duckduckgo_search`), or web search, then synthesizes via Ollama. |
| **Safe Terminal Agent** | Pre-execution `compile()` syntax check, **press `'e'` to edit any command before running**, 5-type error classifier (`cmd`/`dep`/`perm`/`runtime`/`unknown`), max 1 retry, and SHA-256 file change tracking. |
| **Persistent Memory** | Stores facts, sessions, command history, error fixes, file hashes & system info across **7 `.jarvis_*.json` files** in your home directory. |
| **Media & Diagrams** | Plays songs (Spotify URI → YouTube fallback via `yt-dlp`), opens URLs via `xdg-open`/Firefox, and renders structured ASCII flowcharts & diagrams. |

---

## ⌨️ All 27 Slash Commands

| Group | Commands |
| :--- | :--- |
| **Modes & Models** | `/mode` (`normal` / `agent`) • `/creator` • `/model` • `/stream` |
| **Voice Controls** | `/voice` • `/voicein` • `/voiceout` • `/voiceenable` (`/voice_enable`) |
| **Memory & Context** | `/memory` • `/forget` • `/history` • `/actions` • `/errors` • `/sysinfo` • `/reprobe` |
| **Files & Commands** | `/ls` • `/read` • `/run` • `/save` |
| **Live & Web** | `/live` (RSS + NewsAPI + DDGS) • `/web` |
| **Session** | `/help` • `/clear` • `/exit` • `/quit` • `/bye` |

---

## 💾 7 Persistent JSON Memory Files (Saved in Home Folder `~/`)

<img src="../assets/jarvis_memory_safety.svg" alt="JARVIS Safe Execution and Memory Files" width="100%" />

| File | What It Remembers |
| :--- | :--- |
| `~/.jarvis_memory.json` | User facts & long-term preferences |
| `~/.jarvis_session.json` | Rolling conversation/session context |
| `~/.jarvis_exec.json` | Recent command execution history |
| `~/.jarvis_cmds.json` | Learned command patterns |
| `~/.jarvis_errors.json` | Past errors & reusable fixes |
| `~/.jarvis_hashes.json` | SHA-256 file change-detection hashes |
| `~/.jarvis_sysinfo.json` | Cached hardware/OS probe snapshot |

---

## 📈 Evolution (`ver_1` → `v12.0`)

<img src="../assets/jarvis_evolution.svg" alt="JARVIS Version Evolution Timeline" width="100%" />

See [`archive/README.md`](./archive/README.md) for a side-by-side comparison of all archived versions.

---

## 🔧 Notes for Extending & Improving
- **Modest hardware:** Switch to smaller Ollama tags (e.g., `llama3.2:3b` or `qwen2.5-coder:3b`) using `/model <name>` inside JARVIS.
- **Offline STT:** Replace `SpeechRecognition`'s online Google recognizer with `faster-whisper` or `vosk` for fully offline voice input.
- **Modularization:** Splitting `jarvis_final.py` (5,060 lines) into focused modules (`voice.py`, `memory.py`, `web.py`, `executor.py`, `ui_wave.py`) makes testing and extension easier.

---

Released under the [MIT License](../LICENSE).
