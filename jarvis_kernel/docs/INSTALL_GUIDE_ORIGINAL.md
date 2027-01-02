# J.A.R.V.I.S
### Just A Rather Very Intelligent System
> A fully local, voice-enabled, web-aware personal AI assistant powered by Ollama. No cloud. No subscriptions. No data leaving your computer.

---

```
  J.A.R.V.I.S  v5
  Model  : llama3.1
  Memory : 3 memories loaded
  Voice  : Available  (pipelined edge-tts — voice+text overlap)
  Web    : Available  (DuckDuckGo fresh, timelimit=w)
```

---

## Table of Contents

1. [What is JARVIS](#1-what-is-jarvis)
2. [Version History](#2-version-history)
3. [System Requirements](#3-system-requirements)
4. [Installation Guide](#4-installation-guide)
5. [Setting Up Ollama and Models](#5-setting-up-ollama-and-models)
6. [Running JARVIS](#6-running-jarvis)
7. [All Commands Reference](#7-all-commands-reference)
8. [Personalising JARVIS for Yourself](#8-personalising-jarvis-for-yourself)
9. [Memory System — Complete Guide](#9-memory-system--complete-guide)
10. [Voice System Guide](#10-voice-system-guide)
11. [Web Search Guide](#11-web-search-guide)
12. [Code Architecture](#12-code-architecture)
13. [Troubleshooting](#13-troubleshooting)
14. [Contributing / Forking](#14-contributing--forking)

---

## 1. What is JARVIS

JARVIS is a conversational AI assistant that runs entirely on your local machine. It combines:

- **Ollama** as the LLM backend — runs models like llama3.1 and qwen2.5-coder locally
- **Rich terminal UI** — clean, colour-coded interface
- **Voice input** — microphone to text via Google Speech Recognition
- **Voice output** — Microsoft neural edge-tts voices, natural human-sounding speech
- **Web search** — DuckDuckGo with smart automatic triggering
- **Terminal command execution** — with user confirmation on every action
- **File read/write access** — with user confirmation on every action
- **Persistent memory** — survives across sessions

Everything stays on your computer. The only external calls are Google Speech Recognition (for mic input) and DuckDuckGo (for web search) — both optional and toggleable.

---

## 2. Version History

### v1 — Foundation
The first working version. Established the core loop: user input → Ollama → streamed response → action detection → confirmation gate → execution → feedback loop.

**What was added:**
- Ollama integration with streaming token output
- `CMD:` / `FILE_READ:` / `FILE_WRITE:` action parsing
- User confirmation before any command runs
- Dangerous command detection (`rm -rf`, `dd`, `shutdown` etc.)
- Rich terminal UI with colour themes
- Slash commands: `/help`, `/exit`, `/clear`, `/model`, `/run`, `/read`, `/save`
- Virtual environment support

---

### v2 — System Prompt Overhaul
The AI was over-engineering simple questions — running curl commands to answer "top 10 anime", adding unrequested file deletions alongside requested ones. Fixed through a tighter system prompt.

**What improved:**
- Added explicit GOLDEN RULE — answer from knowledge unless the computer is genuinely needed
- Added COMMAND ACCURACY rule — only run exactly what was asked, nothing more
- Added NO TALKING rule — no narration before CMD lines, one short line after
- Fixed model detection stripping `:latest` tag (was causing false "model not found" errors)
- Context-aware Ctrl+C — stops streaming without exiting the app

---

### v3 — Persistent Memory
JARVIS had no memory between sessions. Every restart started completely blank.

**What was added:**
- `check_remember()` — detects natural trigger phrases ("remember that", "note that", "don't forget", "keep this in mind", "jot this down")
- Memory stored permanently at `~/.jarvis_memory.json`
- Memory auto-loaded into system prompt at every fresh session
- Memory block updated live when new facts saved mid-session
- `/memory` command — view all saved facts with timestamps
- `/forget` command — interactive delete one or all memories

---

### v4 — Voice + Web Search
Two major feature additions.

**Voice:**
- Replaced broken pyttsx3 (robotic eSpeak engine) with edge-tts (Microsoft neural voices)
- Natural human-sounding voices: JennyNeural, GuyNeural, AriaNeural etc.
- Voice and text run simultaneously via 3-stage pipelined TTS
- Ctrl+C stops voice mid-sentence without exiting JARVIS
- ALSA/JACK noise suppressed safely using file descriptor redirect — no ctypes, eliminates segfault risk

**Web search:**
- DuckDuckGo integration via `duckduckgo-search` package
- `should_use_web()` — asks the model itself YES/NO, no keyword guessing
- `web_search()` — formatted results with titles, snippets, dates, links
- Query enrichment — appends current year for recency-sensitive queries
- Freshness filter — `timelimit` parameter (day/week/month)
- `/web` and `/webage` slash commands

---

### v5 — Final Polish (Current)

**What improved:**
- Fixed segfault from ctypes ALSA hook — replaced with pure fd redirect
- 3-stage pipelined TTS: synthesise phrase N+1 while playing N
- Smarter phrase boundary detection — sentence end flushes immediately, soft pause flushes at 30 chars, force flush at 150 chars
- pip install commands show a live Rich progress bar with package name, size, and download status
- `_State` class replaces scattered globals — cleaner interrupt handling
- Web freshness filter shown in banner
- `/webage` command added

---

## 3. System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| OS | Ubuntu 20.04 | Ubuntu 22.04 or 24.04 |
| Python | 3.8 | 3.10+ |
| RAM | 8 GB | 16 GB |
| Disk | 10 GB free | 20 GB free |
| CPU | Any modern x86_64 | 8+ cores |
| GPU | Not required | NVIDIA for faster responses |
| Internet | For mic + web search | Stable broadband |

JARVIS works without a GPU. Models run on CPU — slower but fully functional.

---

## 4. Installation Guide

### Step 1 — Clone the repository

```bash
git clone https://github.com/yourusername/jarvis.git
cd jarvis
```

### Step 2 — Create a Python virtual environment

```bash
python3 -m venv jarvis-env
source jarvis-env/bin/activate
```

Your terminal prompt will change to show `(jarvis-env)`. You need to activate this every time before running JARVIS.

**Optional — add a shortcut alias:**
```bash
echo 'alias jarvis="cd ~/jarvis && source jarvis-env/bin/activate && python3 jarvis_ver_5.py"' >> ~/.bashrc
source ~/.bashrc
```

Then just type `jarvis` from anywhere.

### Step 3 — Install system packages

```bash
sudo apt update
sudo apt install -y mpg123 portaudio19-dev python3-pyaudio espeak libespeak1 ffmpeg
```

| Package | Purpose |
|---------|---------|
| `mpg123` | Plays mp3 audio files for TTS output |
| `portaudio19-dev` | Audio hardware driver required by pyaudio |
| `python3-pyaudio` | System-level pyaudio, avoids build issues |
| `espeak` + `libespeak1` | Fallback speech library |
| `ffmpeg` | Audio format conversion, helps edge-tts |

### Step 4 — Install Python packages

```bash
# Core — required
pip install ollama rich

# Voice — optional but recommended
pip install SpeechRecognition edge-tts pyaudio

# Web search — optional but recommended
pip install duckduckgo-search

# All at once
pip install ollama rich SpeechRecognition edge-tts pyaudio duckduckgo-search
```

### Step 5 — Verify installation

```bash
python3 -c "import ollama; print('✓ ollama')"
python3 -c "from rich.console import Console; print('✓ rich')"
python3 -c "import speech_recognition; print('✓ SpeechRecognition')"
python3 -c "import edge_tts; print('✓ edge-tts')"
python3 -c "from duckduckgo_search import DDGS; print('✓ duckduckgo-search')"
```

---

## 5. Setting Up Ollama and Models

### Install Ollama

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

### Start Ollama server

```bash
# Manual — run in a separate terminal and keep it open
ollama serve

# Auto-start on boot — recommended
sudo systemctl enable ollama
sudo systemctl start ollama
```

### Verify Ollama is running

```bash
curl http://localhost:11434
# Should print: Ollama is running
```

### Download models

```bash
ollama pull llama3.1          # general purpose — JARVIS default
ollama pull qwen2.5-coder:7b  # best for coding tasks
ollama pull mistral           # fast and lightweight
ollama pull deepseek-r1       # strong reasoning
ollama list                   # see everything installed
```

### Model selection guide

| Model | Best for | RAM needed |
|-------|----------|------------|
| `llama3.1` | General chat, questions, planning | ~8 GB |
| `qwen2.5-coder:7b` | Python, ROS2, shell scripts, debugging | ~8 GB |
| `mistral` | Quick answers, limited resources | ~8 GB |
| `deepseek-r1` | Complex reasoning, step-by-step | ~8 GB |
| `phi4` | Fast responses on limited hardware | ~16 GB |

---

## 6. Running JARVIS

### Every time

```bash
ollama serve &                        # skip if using systemctl
source jarvis-env/bin/activate
python3 jarvis_ver_5.py
```

### First screen

```
  J.A.R.V.I.S  v5
  Just A Rather Very Intelligent System

  Model  : llama3.1
  Date   : Saturday, 11 April 2026  00:33
  Memory : 0 memories loaded
  Voice  : Available  (pipelined edge-tts — voice+text overlap)
  Web    : Available  (DuckDuckGo fresh, timelimit=w)

JARVIS: Online. What do you need?

YOU ▸:
```

Type anything and press Enter.

---

## 7. All Commands Reference

### Chat triggers

| What you type | What happens |
|---------------|-------------|
| Any message | Sent to JARVIS |
| `remember X` | Saves X to permanent memory |
| `note that X` | Saves X to permanent memory |
| `don't forget X` | Saves X to permanent memory |
| `keep this in mind: X` | Saves X to permanent memory |
| `jot this down: X` | Saves X to permanent memory |

### Slash commands

| Command | Description |
|---------|-------------|
| `/help` | Show all commands |
| `/exit` | Quit JARVIS |
| `/clear` | Wipe conversation history (memory stays) |
| `/history` | Show all conversation turns |
| `/memory` | Show all saved memories with timestamps |
| `/forget` | Interactive: delete one memory or all |
| `/forget all` | Instantly wipe all memories |
| `/voice` | Toggle mic input + speaker output |
| `/voicein` | Toggle microphone only |
| `/voiceout` | Toggle speaker only |
| `/web` | Toggle automatic web search |
| `/webage d\|w\|m` | Web freshness: day, week, or month |
| `/model <name>` | Switch Ollama model live |
| `/stream` | Toggle streaming mode |
| `/run <command>` | Run a shell command directly |
| `/read <path>` | Read and display a file |
| `/save` | Save conversation to timestamped JSON |
| `/save <path>` | Save conversation to specific file |

### Keyboard shortcuts

| Key | Context | Effect |
|-----|---------|--------|
| `Ctrl+C` | While JARVIS is responding | Stops text and voice, stays open |
| `Ctrl+C` | At `YOU ▸` prompt | Exits JARVIS cleanly |
| `Enter` blank | At `YOU ▸` prompt | Does nothing, asks again |
| `n` + `Enter` | At Approve prompt | Skips the action |
| Just `Enter` | At Approve prompt | Also skips (default is n) |

---

## 8. Personalising JARVIS for Yourself

If you cloned this from GitHub, you need to configure JARVIS to know about YOU. Two ways to do it.

---

### Method A — Edit the script directly (permanent)

Open `jarvis_ver_5.py` and find the `SYSTEM_PROMPT` string near the top. Add a personal context block at the very end of it, just before the closing `"""`.

Find this at the end of `SYSTEM_PROMPT`:

```python
━━ STYLE ━━
  Short question -> short answer.
  CMD task -> commands only, one-liner after done.
  Use markdown only when it genuinely helps.
  Be conversational, confident, occasionally witty.
"""
```

Add your personal block before the closing quotes:

```python
━━ STYLE ━━
  Short question -> short answer.
  CMD task -> commands only, one-liner after done.
  Use markdown only when it genuinely helps.
  Be conversational, confident, occasionally witty.

━━ ABOUT THE USER ━━
  Name        : Your Name
  Profession  : Your Job / Role
  OS          : Ubuntu 22.04
  Main tools  : Python, Git, VS Code    (change to yours)
  Projects    : What you are working on right now
  Goals       : What you are trying to achieve
  Preferences : How you like JARVIS to talk to you
  Habits      : Things JARVIS should know about how you work
"""
```

**Full example for a software engineer:**

```python
━━ ABOUT THE USER ━━
  Name        : Loki
  Profession  : Software Engineer — Rover Team (ERC 2026)
  OS          : Ubuntu 22.04
  Main tools  : Python 3.10, ROS2 Humble, YOLOv8, FastAPI, Git
  Projects    : Science Task software for European Rover Challenge 2026
                Rock detection, size estimation, ArUco fiducials,
                operator dashboard
  Goals       : Win ERC 2026 Science Task. Ship clean modular code.
  Preferences : Talk like a sharp colleague. Direct. Skip pleasantries.
                Roast me if I do something dumb. Short answers with examples.
  Habits      : I use qwen2.5-coder for coding, llama3.1 for general.
                I work late nights. I run Ubuntu 22.04.
"""
```

Save and restart JARVIS. It immediately responds with your full context.

---

### Method B — Use memory triggers at runtime (no code editing)

Just tell JARVIS what to remember while it is running. These save permanently and load automatically at every future session.

```
YOU ▸: remember my name is Loki
YOU ▸: remember I am a software engineer working on ERC 2026 rover
YOU ▸: note that I use ROS2 Humble on Ubuntu 22.04
YOU ▸: remember I prefer direct answers with no fluff
YOU ▸: don't forget my main language is Python
YOU ▸: keep this in mind: I use qwen2.5-coder for all coding help
YOU ▸: remember I work on the Ad-Astra rover team
YOU ▸: note that my project uses YOLOv8 for rock detection
```

Each line is confirmed immediately:
```
  Remembered: my name is Loki
  Remembered: I use ROS2 Humble on Ubuntu 22.04
```

---

### Changing how JARVIS speaks to you

Edit the `━━ STYLE ━━` section of `SYSTEM_PROMPT`:

**Casual and friendly:**
```
━━ STYLE ━━
  Talk like a close friend who happens to be a genius.
  Casual language. Short sentences. Occasional humour.
  Never formal. Get to the point fast.
```

**Technical and precise:**
```
━━ STYLE ━━
  Be precise and technical. Assume deep knowledge.
  Skip basic explanations unless asked. Proper terminology.
  Format code clearly. Be concise.
```

**JARVIS-like (Tony Stark style):**
```
━━ STYLE ━━
  Composed, slightly dry wit, always one step ahead.
  Occasional sarcastic observation. Never flustered.
  Brief and helpful. Never say "I" if you can avoid it.
```

---

### Changing the voice

Find this in the `VoiceEngine` class:

```python
VOICE = "en-US-JennyNeural"
```

Replace with any of these:

| Voice | Style |
|-------|-------|
| `en-US-JennyNeural` | Warm, friendly American female (default) |
| `en-US-AriaNeural` | Bright, conversational American female |
| `en-US-GuyNeural` | Casual, natural American male |
| `en-US-EricNeural` | Professional American male |
| `en-GB-SoniaNeural` | Friendly British female |
| `en-GB-RyanNeural` | Calm British male |
| `en-IN-NeerjaNeural` | Indian English female |
| `en-AU-NatashaNeural` | Australian female |

Browse all 400+ available voices:
```bash
python3 -c "import asyncio, edge_tts; asyncio.run(edge_tts.list_voices())" | grep -i name
```

Adjust speech pace and tone:
```python
RATE  = "+5%"    # "+15%" = faster, "-10%" = slower
PITCH = "+0Hz"   # "+5Hz" = brighter, "-5Hz" = deeper
```

---

### Changing the default model

In `CONFIG` near the top of the file:

```python
CONFIG = {
    "model" : "llama3.1",   # change this
```

Or switch at runtime without restarting:
```
YOU ▸: /model qwen2.5-coder:7b
```

---

## 9. Memory System — Complete Guide

### Philosophy

Memory is intentional. JARVIS only saves what you explicitly tell it to save. It never automatically records conversations. You are always in control.

### Storage location

```
~/.jarvis_memory.json
```

Hidden file in your home directory. Survives reboots, reinstalls, and version upgrades. Same file works across all JARVIS versions.

### What it looks like

```json
[
  {
    "fact": "my name is Loki",
    "saved_at": "2026-04-10 22:15"
  },
  {
    "fact": "I work on ERC 2026 European Rover Challenge",
    "saved_at": "2026-04-10 22:16"
  },
  {
    "fact": "I use ROS2 Humble on Ubuntu 22.04",
    "saved_at": "2026-04-10 22:17"
  }
]
```

### All trigger phrases

| Phrase pattern | Example |
|----------------|---------|
| `remember X` | `remember I work nights` |
| `remember that X` | `remember that I prefer Python` |
| `note that X` | `note that my team is Ad-Astra` |
| `note this: X` | `note this: I use YOLOv8` |
| `don't forget X` | `don't forget I use ROS2 Humble` |
| `keep this in mind: X` | `keep this in mind: I hate verbose answers` |
| `jot this down: X` | `jot this down: my FastAPI runs on port 8000` |
| `save this: X` | `save this: my project path is ~/rover_ws` |

### Managing memories

```
# View all saved facts
YOU ▸: /memory

# Delete one
YOU ▸: /forget
  1. my name is Loki
  2. I work on ERC 2026 rover
  3. I use ROS2 Humble
Delete which number? (0 = all): 2

# Delete everything
YOU ▸: /forget all
```

### How it loads each session

At startup JARVIS reads the file and builds this block:

```
━━ THINGS YOU KNOW ABOUT THE USER ━━
- my name is Loki
- I work on ERC 2026 European Rover Challenge
- I use ROS2 Humble on Ubuntu 22.04
```

This is injected into the system prompt so the AI starts every session already knowing your context.

### Recommended first-session memory setup

```
remember my name is [Your Name]
remember I am [your job/role]
remember my OS is [your OS]
remember my main programming language is [language]
remember I prefer [how you like responses]
remember my current project is [what you are working on]
note that I use [your main tools and frameworks]
```

---

## 10. Voice System Guide

### Enable voice

```
/voice       # mic input + speaker output both on
/voicein     # microphone only
/voiceout    # speaker only
```

### How simultaneous text + voice works

JARVIS uses a 3-stage pipeline:

```
Stage 1 — Streaming loop
  Tokens arrive from Ollama word by word
  Each token printed to screen immediately
  Tokens accumulated into a phrase buffer
  On phrase boundary → push phrase to Stage 2

Stage 2 — Synthesiser thread (runs in background)
  Receives phrase text
  Calls edge-tts to generate mp3 file
  Pushes mp3 filepath to Stage 3

Stage 3 — Player thread (runs in background)
  Receives mp3 filepath
  Plays via mpg123
  Deletes temp file after playing

While Stage 3 plays phrase N,
Stage 2 synthesises phrase N+1,
Stage 1 streams phrase N+2.
Voice stays roughly one phrase behind text — natural reading pace.
```

### Phrase boundary detection

| Trigger | Condition |
|---------|-----------|
| Sentence end (`. ! ?`) | Flush immediately |
| Soft pause (`, ; :`) | Flush if buffer has 30+ characters |
| Force flush | At 150 characters regardless |

### Stopping voice

Press `Ctrl+C` while JARVIS is speaking. Audio stops instantly, queued phrases discarded, returns to `YOU ▸`. JARVIS stays open.

### Troubleshooting voice

**"Voice init failed"**
```bash
sudo apt install portaudio19-dev python3-pyaudio mpg123 espeak libespeak1
pip install SpeechRecognition edge-tts pyaudio
```

**ALSA error messages in terminal**
Cosmetic only — does not affect functionality. The v5 code suppresses this via fd redirect. If still appearing:
```bash
echo "export ALSA_CARD=Generic" >> ~/.bashrc
source ~/.bashrc
```

**Mic not picking up voice**
```bash
arecord -l                         # list recording devices
arecord -d 3 /tmp/test.wav && aplay /tmp/test.wav   # test mic
```

**Speaker works but mic does not**
Use `/voiceout` instead of `/voice` for speaker-only mode.

---

## 11. Web Search Guide

### How the decision works

JARVIS calls the model itself to decide YES or NO — no keyword lists.

```
"top 10 anime"          → NO  → answers from training knowledge directly
"latest iPhone release" → YES → searches DuckDuckGo, injects results
"what is recursion"     → NO  → answers directly
"Bitcoin price today"   → YES → fetches current data
```

### Toggle and configure

```
/web              # toggle web search on or off
/webage d         # results from last day
/webage w         # results from last week (default)
/webage m         # results from last month
```

### What you see when search triggers

```
YOU ▸: what are the latest AI news this week

  🔍 Checking if web search needed…
  🌐 Searching the web…

JARVIS ▸ 🌐 Based on latest information:
[clean synthesised answer using web results + model knowledge]
```

### Web search is gracefully disabled if not installed

```bash
pip install duckduckgo-search
```

Restart JARVIS — it auto-detects and enables.

---

## 12. Code Architecture

The entire program is one file (~1100 lines) with clearly separated sections.

```
jarvis_ver_5.py
│
├── IMPORTS
│   ├── Standard library
│   │   os, re, sys, json, signal, subprocess, datetime,
│   │   threading, tempfile, asyncio, queue, time, Path
│   ├── rich       — terminal UI
│   ├── ollama     — Ollama API client
│   ├── duckduckgo_search — web search (optional)
│   └── speech_recognition + edge_tts — voice (optional)
│
├── GLOBAL STATE  (_State class)
│   ├── streaming   — True while Ollama tokens arrive
│   ├── voice_busy  — True while audio is playing
│   ├── interrupt   — set by Ctrl+C, checked by threads
│   └── at_prompt   — True while waiting for user input
│
├── CONFIG  (dict)
│   All runtime settings in one place.
│   model, voice_enabled, voice_input, mic_timeout,
│   mic_phrase, max_history, stream_output,
│   web_results, web_timelimit, web_enabled, dangerous
│
├── MEMORY_FILE
│   Path: ~/.jarvis_memory.json
│
├── SYSTEM_PROMPT  (multiline string)
│   The AI's operating rules injected at session start.
│   Sections: GOLDEN RULE, JUST ANSWER, USE CMD,
│   COMMAND ACCURACY, NO TALKING, WEB SEARCH,
│   MEMORY, NEVER, CMD SYNTAX, STYLE
│
├── CONSOLE  (rich Console with custom colour theme)
│   Tags: jarvis=cyan, user=green, cmd=yellow,
│         danger=red, ok=green, info=dim, warn=orange, web=blue
│
├── SIGNAL HANDLER  (_sigint function)
│   streaming or voice_busy → STATE.interrupt = True (no exit)
│   at prompt               → sys.exit(0)
│
├── PERSISTENT MEMORY  (4 functions)
│   load_memory()        read ~/.jarvis_memory.json
│   save_memory()        write ~/.jarvis_memory.json
│   check_remember()     detect trigger phrases, extract and save fact
│   build_memory_block() format facts for system prompt injection
│
├── WEB SEARCH  (3 functions)
│   _enrich_query()   append year for recency queries
│   web_search()      DuckDuckGo DDGS.text(), format results
│   should_use_web()  one-shot Ollama call returning YES/NO
│
├── VOICE ENGINE  (VoiceEngine class)
│   │
│   ├── Configuration
│   │   VOICE, RATE, PITCH at class level
│   │
│   ├── __init__()
│   │   Set up sr.Recognizer, calibrate mic, set _ready flag
│   │
│   ├── _clean(text)
│   │   Strip CMD lines, markdown, emojis before speaking
│   │
│   ├── _synthesizer()   [Stage 2 — background thread]
│   │   Pop phrase from synth_queue
│   │   Call edge_tts.Communicate().save() via asyncio
│   │   Push mp3 filepath to play_queue
│   │
│   ├── _player()        [Stage 3 — background thread]
│   │   Pop mp3 filepath from play_queue
│   │   Run mpg123 as subprocess
│   │   Poll every 50ms for STATE.interrupt
│   │   Delete temp file after playing
│   │
│   ├── start_stream()   spin up both background threads
│   ├── enqueue(phrase)  push cleaned phrase to synth_queue
│   ├── finish_stream()  poison pill + join both threads
│   ├── stop()           kill playback, drain queues, send poison pills
│   ├── speak_once()     start + enqueue + finish in one call
│   └── listen()         mic → Google Speech Recognition → text
│
├── STREAMING  (3 functions)
│   │
│   ├── stream_response(messages, voice)
│   │   Set STATE.streaming = True
│   │   Call voice.start_stream() before first token
│   │   Iterate ollama.chat(stream=True) token by token
│   │   Print each token to screen immediately
│   │   Accumulate into phrase buffer
│   │   Flush to voice.enqueue() at phrase boundaries:
│   │     sentence end → immediate flush
│   │     soft pause + 30 chars → flush
│   │     force flush at 150 chars
│   │   On interrupt → voice.stop()
│   │   On completion → flush remaining, voice.finish_stream()
│   │
│   ├── blocking_response(messages, voice)
│   │   Show spinner, get full response, print, voice.speak_once()
│   │
│   └── get_ai_response()
│       Route to stream or blocking based on CONFIG
│
├── OLLAMA CHECK  (check_ollama)
│   Call ollama.list(), strip :latest tags, compare names
│   Return False with helpful message if model missing
│
├── COMMAND EXECUTION  (4 functions)
│   is_dangerous()   regex check vs CONFIG dangerous list
│   run_cmd()        subprocess.run with 120s timeout
│   read_file()      Path.read_text with 2MB size limit
│   write_file()     Path.write_text with mkdir -p
│
├── ACTION PARSER  (parse_actions)
│   Scan AI response line by line
│   CMD: → {type: cmd, value: ...}
│   FILE_READ: → {type: file_read, value: ...}
│   FILE_WRITE: → {type: file_write, path: ..., content: ...}
│
├── CONFIRMATION GATE  (confirm_action)
│   Show styled action box — yellow normal, red dangerous
│   Default answer is always n — must type y to approve
│
├── ACTION EXECUTOR  (execute_actions)
│   For each action: confirm_action then execute if approved
│   Capture stdout/stderr, display in panels
│   Return feedback strings for re-injection into history
│
├── SLASH COMMAND HANDLER  (handle_slash)
│   Routes /commands to implementations
│
├── BANNER  (banner)
│   Startup panel: model, date, memory count,
│   voice status, web status, keyboard hints
│
└── MAIN LOOP  (main)
    banner()
    check_ollama()
    VoiceEngine()
    load_memory()
    Build history with system prompt + memory block
    Set web_enabled

    while True:
      Get input (mic or keyboard)
      If slash command → handle_slash
      check_remember() → save fact if triggered
      should_use_web() → ask model YES/NO
      web_search() → fetch and inject results if YES
      Append to history
      Trim history to max 40 turns

      for _ in range(6):          ← action chaining loop
        get_ai_response()         stream tokens + voice simultaneously
        parse_actions()           extract CMD/FILE lines from response
        Append AI reply to history
        If no actions → break     pure conversation, done
        execute_actions()         confirm + run each action
        Append feedback to history as system message
        Loop again so AI can read command output and continue
```

### Data flow

```
User types or speaks
        │
        ▼
check_remember() ──── saves to ~/.jarvis_memory.json
        │
        ▼
should_use_web() ──── one-shot Ollama call (YES/NO only)
        │
    YES │                           NO │
        ▼                              │
  web_search()                         │
  DuckDuckGo query                     │
  Format results                       │
  Inject into user message             │
        │ ◄─────────────────────────── ┘
        ▼
history.append(user_message)
        │
        ▼
ollama.chat(history, stream=True)
        │
        ├── print token to screen immediately
        ├── accumulate in phrase buffer
        └── on phrase boundary → voice.enqueue(phrase)
                                          │
                                 synth thread: edge-tts → mp3 file
                                          │
                                 player thread: mpg123 → speakers
        │
        ▼
parse_actions(ai_response)
        │
  has actions?
   YES  │                    NO │
        ▼                       ▼
confirm_action()           done, back to YOU ▸
run / read / write
        │
        ▼
feedback injected into history
        │
        ▼
loop again (max 6 rounds for chained tasks)
```

---

## 13. Troubleshooting

**Segmentation fault on startup**
Old versions used ctypes to hook into libasound — this causes segfault when ALSA calls back into the Python object after it is garbage collected. The v5 code uses safe fd redirect only. Make sure you are running `jarvis_ver_5.py`.

**Cannot reach Ollama**
```bash
curl http://localhost:11434
ollama serve
# or
sudo systemctl start ollama
```

**Model not found even after pulling**
```bash
ollama list   # check exact name and tag
```
Use `/model` with the base name only, no `:latest`.

**ALSA errors but mic still works**
The messages are cosmetic. The mic works regardless. To suppress:
```bash
echo "export ALSA_CARD=Generic" >> ~/.bashrc
```

**Mic genuinely not working**
```bash
arecord -l                                    # list devices
arecord -d 3 /tmp/test.wav && aplay /tmp/test.wav   # test
```
If recording is silent, the hardware is not configured. Use `/voiceout` for speaker-only.

**pip install errors / wrong Python**
```bash
source jarvis-env/bin/activate
which python3   # must point inside jarvis-env
pip install --upgrade pip
```

**Responses very slow**
Running on CPU only. Pull a smaller model:
```bash
ollama pull phi4
```
Then `/model phi4` inside JARVIS.

**Web search returns nothing**
```bash
pip install duckduckgo-search --upgrade
```
Try `/webage m` to widen the time filter. DuckDuckGo occasionally rate-limits.

**Memory not loading on startup**
```bash
cat ~/.jarvis_memory.json    # check if valid JSON
rm ~/.jarvis_memory.json     # reset if corrupted — JARVIS creates a fresh one
```

---

## 14. Contributing / Forking

### Setting up your personal fork

1. Fork the repository on GitHub
2. Clone: `git clone https://github.com/yourusername/jarvis.git`
3. Follow the installation guide above
4. Edit `SYSTEM_PROMPT` with your personal context (Section 8)
5. Run JARVIS and build your memory with `remember` phrases
6. Keep `~/.jarvis_memory.json` private — do not commit it

### Recommended .gitignore

```
jarvis-env/
__pycache__/
*.pyc
*.pyo
.jarvis_memory.json
jarvis_session_*.json
*.mp3
.env
```

### Sharing your version

Remove personal context from `SYSTEM_PROMPT` before pushing. Document your preferred model and voice settings in your README.

---

## Quick Start Cheatsheet

```bash
# One-time setup
sudo apt install mpg123 portaudio19-dev
pip install ollama rich SpeechRecognition edge-tts pyaudio duckduckgo-search
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.1

# Every time
ollama serve &
source jarvis-env/bin/activate
python3 jarvis_ver_5.py

# First session — tell JARVIS who you are
remember my name is [Your Name]
remember I work as [Your Job]
remember my main tools are [Your Tools]
remember I prefer [How you like responses]

# Common commands
/model qwen2.5-coder:7b   # switch to coding model
/voice                    # enable voice I/O
/web                      # toggle web search
/memory                   # see what JARVIS knows about you
/forget                   # remove a memory
/exit                     # quit
```

---

*Built with Ollama, Rich, edge-tts, SpeechRecognition, and DuckDuckGo Search.*
*Runs 100% locally. Your data never leaves your machine.*
