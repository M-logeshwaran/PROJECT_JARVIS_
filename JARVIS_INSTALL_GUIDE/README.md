# 📦 `JARVIS_INSTALL_GUIDE/` — Setup & Source Hub

> **Navigation:** [← Repository Root](../README.md) • [Tuned Scripts (`PYTHON_TUNED_CODES/`)](./PYTHON_TUNED_CODES/README.md) • [Final v12.0 (`FINAL_VER/`)](./PYTHON_TUNED_CODES/FINAL_VER/README.md)

Step-by-step setup guide for getting **J.A.R.V.I.S.** running locally with **Ollama**, **Python 3**, **voice input/output**, and **live web search**.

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

## 2. Install Python Dependencies

```bash
pip install ollama rich SpeechRecognition edge-tts pyaudio ddgs feedparser requests
```

*(Earlier `jarvis_ver_1.py` and `jarvis_ver_2.py` also use `pyttsx3` instead of `edge-tts`.)*

## 3. Install Audio & Optional Live News Support

```bash
# Ubuntu / Debian system packages for mic input & edge-tts MP3 playback
sudo apt install mpg123 portaudio19-dev

# Optional: enable NewsAPI inside /live mode (never hardcode keys in source!)
export NEWSAPI_KEY=your_key_here
```

## 4. Launch JARVIS

```bash
python3 PYTHON_TUNED_CODES/FINAL_VER/jarvis_final.py
```

*(For older lightweight iterations, see [`PYTHON_TUNED_CODES/`](./PYTHON_TUNED_CODES/README.md).)*
