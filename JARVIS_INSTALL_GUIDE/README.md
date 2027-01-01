# 📦 `JARVIS_INSTALL_GUIDE/` — Setup & Source Hub

> **Navigation:** [← Repository Root](../README.md) • [Tuned Scripts (`PYTHON_TUNED_CODES/`)](./PYTHON_TUNED_CODES/README.md) • [Final v12.0 (`FINAL_VER/`)](./PYTHON_TUNED_CODES/FINAL_VER/README.md)

Step-by-step **Linux / Ubuntu** setup guide for **J.A.R.V.I.S.** (uses `apt` and `readline`, which standard Python on Windows doesn't include).

> **Privacy:** The AI models run locally with Ollama. Voice input, voice output and web search use online services.

---

## 1. Install Ollama & Pull Models

Download Ollama from https://ollama.com (Linux, Windows, or macOS), then pull the two models referenced in the codebase:

```bash
ollama pull llama3.1
ollama pull qwen2.5-coder:7b
```

Verify Ollama is running:
```bash
ollama list
```

## 2. Create a Virtual Environment & Install Packages (Ubuntu / Debian)

```bash
sudo apt install python3-venv python3-dev mpg123 portaudio19-dev
python3 -m venv .venv
source .venv/bin/activate
pip install -r ../requirements.txt
```

*(Earlier `jarvis_ver_1.py` and `jarvis_ver_2.py` also use `pyttsx3` instead of `edge-tts`.)*

## 3. Optional Live News Support

```bash
# Optional: enable NewsAPI inside /live mode (never hardcode keys in source!)
export NEWSAPI_KEY=your_key_here
```

## 4. Launch JARVIS

```bash
python3 PYTHON_TUNED_CODES/FINAL_VER/jarvis_final.py
```

*(For older lightweight iterations, see [`PYTHON_TUNED_CODES/`](./PYTHON_TUNED_CODES/README.md).)*

> **Safety:** Read every command before pressing `y`, especially with `sudo`.
