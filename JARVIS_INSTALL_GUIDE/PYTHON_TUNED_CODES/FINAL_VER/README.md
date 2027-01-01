<div align="center">

<img src="../../../assets/jarvis_pipeline.svg" alt="JARVIS v12.0 Brain-First Pipeline" width="100%" />

</div>

# 🚀 `FINAL_VER/` — J.A.R.V.I.S. v12.0 (`jarvis_final.py`)

> **Navigation:** [← Repository Root](../../../README.md) • [← Install Guide](../../README.md) • [← Versions](../README.md)

The flagship **5,060-line** Linux release of **J.A.R.V.I.S.** (tested on Ubuntu; requires `readline`).

> **Privacy:** The AI models run locally with Ollama. Voice input (`recognize_google`), voice output (`edge-tts`), and web search use online services.

> **Safety:** Read every command before pressing `y`, especially with `sudo`.

---

## 🧠 Core Classes & Subsystems (`jarvis_final.py`)

| Class / Subsystem | Role |
| :--- | :--- |
| `_State` | Shared runtime state (streaming, voice, mode, last command/file/error context) |
| `SmartProgress` & `ProgressBar` | Delayed (`0.35s`) flicker-free progress animations with a single global lock |
| `StageTracker` | `[1/3]` multi-step progress indicators during agent plans |
| `VoiceEngine` | Syncs mic STT (`SpeechRecognition`) + neural TTS (`edge-tts`) with the **Tkinter dark Waveform Window** |
| **Task Detector & Typo Normalizer** | NLP-style multi-signal intent detection (`detect_task_type()`) & typo cleanup before routing |
| **Media & Browser Helpers** | Song playback (Spotify first, YouTube fallback), YouTube video launcher, Firefox URL opener |
| **Safe Execution Engine** | `compile()` syntax validation, `'e'` edit-before-run, 5-type error classifier (`cmd`/`dep`/`perm`/`runtime`/`unknown`), **1-retry cap**, SHA-256 hashes |

---

## ⌨ All 27 Slash Commands

| Group | Commands |
| :--- | :--- |
| **Modes & Models** | `/mode` (`normal` / `agent`) • `/creator` • `/model` • `/stream` |
| **Voice Controls** | `/voice` • `/voicein` • `/voiceout` • `/voiceenable` (`/voice_enable`) |
| **Memory & Context** | `/memory` • `/forget` • `/history` • `/actions` • `/errors` • `/sysinfo` • `/reprobe` |
| **Files & Commands** | `/ls` • `/read` • `/run` • `/save` |
| **Live & Web** | `/live` (RSS + DDGS + optional `NEWSAPI_KEY`) • `/web` |
| **Session** | `/help` • `/clear` • `/exit` • `/quit` • `/bye` |

---

## 💾 7 Persistent JSON Memory Files (Saved in Home Folder)

<img src="../../../assets/jarvis_memory_safety.svg" alt="JARVIS Safe Execution and Memory Files" width="100%" />

| File | What It Remembers |
| :--- | :--- |
| `.jarvis_memory.json` | User facts & long-term preferences |
| `.jarvis_session.json` | Rolling conversation/session context |
| `.jarvis_exec.json` | Recent execution history |
| `.jarvis_cmds.json` | Learned command patterns |
| `.jarvis_errors.json` | Past errors & reusable fixes |
| `.jarvis_hashes.json` | SHA-256 file change-detection hashes |
| `.jarvis_sysinfo.json` | Cached hardware/OS probe snapshot |

---

## ▶ Launch Command

```bash
python3 jarvis_final.py
```

*(Optionally set `export NEWSAPI_KEY=your_key` before launching to enrich `/live` news results — no API key is required for core chat, tools, RSS, or DuckDuckGo search!)*
