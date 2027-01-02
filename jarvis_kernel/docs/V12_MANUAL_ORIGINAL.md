# J.A.R.V.I.S v12.0
### Just A Rather Very Intelligent System
> Powered by Ollama — Brain-First Intelligence Edition

A local AI assistant for Ubuntu Linux that combines natural language conversation, shell command execution, file operations, voice I/O, live web search, YouTube media playback, ROS2 support, and much more — all running entirely on your machine via Ollama.

---

## Table of Contents

1. [Requirements](#requirements)
2. [Installation](#installation)
3. [Starting JARVIS](#starting-jarvis)
4. [Startup Banner Explained](#startup-banner-explained)
5. [Feature Overview](#feature-overview)
6. [All Commands Reference](#all-commands-reference)
7. [How to Talk to JARVIS](#how-to-talk-to-jarvis)
8. [Brain-First Intent Pipeline](#brain-first-intent-pipeline)
9. [Voice System](#voice-system)
10. [Media Playback](#media-playback)
11. [File Operations](#file-operations)
12. [Shell Command Execution](#shell-command-execution)
13. [Memory System](#memory-system)
14. [Live Search & Web Search](#live-search--web-search)
15. [Diagram & Flowchart Mode](#diagram--flowchart-mode)
16. [Creator Mode](#creator-mode)
17. [Known Bugs & How to Work Around Them](#known-bugs--how-to-work-around-them)
18. [Data Files Created by JARVIS](#data-files-created-by-jarvis)
19. [Version History Summary](#version-history-summary)

---

## Requirements

| Requirement | Details |
|---|---|
| OS | Ubuntu 24.04 LTS (Noble) — tested and confirmed |
| Python | 3.10+ (3.12 recommended) |
| Ollama | Must be running locally (`ollama serve`) |
| Chat Model | `llama3.1` (pulled via Ollama) |
| Code Model | `qwen2.5-coder:7b` (pulled via Ollama) |
| Firefox | Required for media playback and URL opening |
| yt-dlp | Required for YouTube direct video matching |
| mpg123 | Required for TTS audio playback |
| portaudio | Required for microphone input |

---

## Installation

### Step 1 — System packages

```bash
sudo apt install mpg123 portaudio19-dev python3-tk firefox
```

### Step 2 — Install yt-dlp

```bash
sudo apt install yt-dlp
# OR
pip install yt-dlp
```

### Step 3 — Create and activate virtual environment

```bash
python3 -m venv jarvis-env
source jarvis-env/bin/activate
```

### Step 4 — Install Python dependencies

```bash
pip install ollama rich SpeechRecognition edge-tts pyaudio ddgs feedparser requests
```

### Step 5 — Pull Ollama models

```bash
ollama pull llama3.1
ollama pull qwen2.5-coder:7b
```

### Step 6 — Optional: NewsAPI key (for enhanced live search)

```bash
export NEWSAPI_KEY=your_api_key_here
```
Add to `~/.bashrc` or `~/.profile` to make it permanent.

---

## Starting JARVIS

```bash
source ~/jarvis-env/bin/activate
cd ~/Downloads/jarvis
python3 jarvis_final.py
```

---

## Startup Banner Explained

```
Chat model : llama3.1          ← Model used for conversation
Code model : qwen2.5-coder:7b  ← Model used for coding tasks
Date       : ...               ← Current date and time
Mode       : NORMAL            ← NORMAL or AGENT (planner)
Memories   : 34                ← Facts saved across sessions
CMD fixes  : 0                 ← Auto-fixed shell errors this session
Error db   : 3 types tracked   ← Persistent error/fix memory
OS         : Ubuntu 24.04.3    ← Detected from system probe
ROS2       : jazzy             ← Detected ROS2 distro (if installed)
Voice      : Available         ← speech_recognition + edge_tts found
Window     : tkinter OK        ← Voice window can open
Web search : Available         ← DDGS library found
Live mode  : DDGS              ← Live search source (DDGS fallback)
```

---

## Feature Overview

### Core Intelligence
- **Brain-First Routing** — Classifies your query (knowledge, local/shell, live news, general search) before deciding how to answer. Only searches the web when actually needed.
- **Dual Model System** — Uses `llama3.1` for conversation and `qwen2.5-coder:7b` for all coding/shell tasks automatically.
- **Persistent Memory** — Remembers facts across sessions. Say *"remember that my workspace is ros2_ws"* and it stays saved.
- **Rolling Action History** — Tracks the last 10 actions per session for context continuity.
- **Error Learning Database** — Stores past command failures and their fixes; auto-suggests reuse.

### Shell & System Control
- Executes shell commands with an approval prompt before running.
- Detects dangerous commands (`rm -rf`, `shutdown`, `reboot`, `dd`, etc.) and flags them with extra warnings.
- Auto-retry with fix: if a command fails, JARVIS attempts one automatic fix before asking you.
- Edit-before-run: press `e` at any approval prompt to modify the command first.
- Multi-step tasks show `[1/3]`, `[2/3]` stage indicators.

### File Operations
- Read, explain, summarize any file by name.
- Write code/programs to files with your approval.
- Searches `~/Downloads/` and subdirectories automatically when you mention a filename.
- SHA-256 hash tracking to detect file changes.
- Safety block: JARVIS will not overwrite a file you just asked it to read.

### Media Playback
- Say *"play Shape of You"*, *"watch Interstellar trailer"*, or *"listen to lo-fi"*.
- Uses `yt-dlp` to find the best YouTube URL, then opens it in Firefox.
- Falls back to a YouTube search results page if no direct match is found.

### Voice System
- **Voice Input** (`/voicein`) — Speak your query instead of typing.
- **Voice Output** (`/voiceout`) — JARVIS speaks its responses via edge-tts.
- **Both** (`/voice`) — Full voice I/O mode.
- Dark Tkinter floating window shows waveform and speaking status.
- ALSA/JACK error noise is suppressed at the C library level.

### Live News & Search
- **Live Mode** — Auto-activates for news, sports scores, current events. Uses: Google News RSS → NewsAPI → DDGS, in that priority order.
- **General Web Search** — DDGS-based search for any "look up / search / google" type request.
- Result deduplication, age filtering, and freshness ranking built in.
- LLM synthesizes and summarizes multi-source results before presenting them.

### Diagram & Flowchart Rendering
- Say *"explain X with a flowchart"* or *"architecture diagram of Y"* to get a visual ASCII diagram rendered in the terminal.

### Conversation
- Full multi-turn conversation with rolling history (up to 40 messages).
- Multi-line input: type `"""` and press Enter to enter block mode, finish with `END`.
- Paste detection: paste multi-line text and JARVIS captures all of it.
- Readline support: cursor keys, Home/End, backspace, and input history all work at the prompt.

---

## All Commands Reference

| Command | Description |
|---|---|
| `/help` | Show the full help menu |
| `/exit` | Quit JARVIS |
| `/clear` | Clear conversation history for this session |
| `/history` | Show conversation turns so far |
| `/actions` | Show the last 10 actions taken |
| `/memory` | List all saved memories |
| `/forget <text>` | Delete a specific memory entry |
| `/sysinfo` | Display detected system profile |
| `/reprobe` | Re-scan system hardware/software |
| `/mode <mode>` | Switch between `normal` and `agent` modes |
| `/creator` | Toggle Creator Mode (batch execution with single approval) |
| `/voice` | Toggle both voice input and output |
| `/voicein` | Toggle microphone input only |
| `/voiceout` | Toggle TTS output only (also opens voice window) |
| `/voiceenable` | Enable voice output and open voice window |
| `/live <query>` | Show live search sources or run a live query |
| `/web` | Toggle web search on or off |
| `/model <n>` | Switch the Ollama model |
| `/stream` | Toggle streaming output on or off |
| `/run <cmd>` | Run a shell command directly without AI processing |
| `/read <path>` | Read a file directly |
| `/ls <path>` | List a directory |
| `/errors` | Show the error reuse database |
| `/save <n>` | Save the current session to a JSON file |

---

## How to Talk to JARVIS

JARVIS understands natural, imperfect English. You do not need to use exact syntax.

### Shell Commands
```
cmd to list the Downloads folder
cmd to check if python3 is installed
cmd to open a new terminal
check if gazebo is installed
cmd to restart the pc        ← will warn you it's dangerous
```

### File Operations
```
explain the new_app.py
summarize script.js
read ~/Downloads/data.txt
write professional program "subway surf game" into subway.py
```

### Opening Websites
```
cmd to firefox "https://instagram.com"
/run firefox https://chatgpt.com
```
> ⚠️ Saying just *"open instagram.com"* or *"open the link X"* may trigger the YouTube media player instead. Always say **"cmd to firefox"** or use `/run firefox <url>` to open websites reliably.

### Playing Media
```
play Shape of You
watch Interstellar trailer
play an edit of toji by fictic
listen to lo-fi music
```

### Web & Live Search
```
latest news of IPL match result search in web
search online for ROS2 Jazzy install guide
what is the current bitcoin price
```

### Asking Questions
```
what is quantum computing
explain blockchain with a flowchart
rate the quote "dreams without discipline are just wishes"
```

### Memory
```
remember that my ROS2 workspace is ros2_ws
remember my name is Loki
/memory          ← to see all saved facts
/forget Loki     ← to delete a memory
```

### Multi-line Input
```
"""
[Enter]
first line of your message
second line here
END
```

---

## Brain-First Intent Pipeline

When you submit a message, JARVIS follows this decision pipeline in order:

```
Your Input
    │
    ├── /command?          → Execute command handler directly
    │
    ├── Media play intent? → YouTube search via yt-dlp → Open Firefox
    │
    ├── Terminal/shell?    → Generate shell command → Approval → Execute
    │
    ├── File read intent?  → Find file → Ask approval → Read → Explain
    │
    ├── File write intent? → Generate code → Ask approval → Write file
    │
    ├── Diagram intent?    → Inject flowchart hint → LLM renders ASCII diagram
    │
    ├── Live news/score?   → RSS → NewsAPI → DDGS → LLM synthesizes answer
    │
    ├── General search?    → DDGS web search → LLM answers with results
    │
    └── Knowledge query?   → LLM answers directly (no web call made)
```

---

## Voice System

### Enabling Voice
```
/voice          ← enables both mic and TTS
/voicein        ← mic input only
/voiceout       ← TTS output only + opens floating window
```

### Voice Window
A dark Tkinter floating window opens showing current status (Listening / Speaking / Idle) and a live audio waveform while recording.

### TTS Engine
Uses Microsoft Edge TTS (`edge-tts`) which requires an internet connection. Audio is played via `mpg123`.

### Microphone
Uses Google Speech Recognition via the `speech_recognition` library. Mic timeout is 8 seconds; phrase timeout is 15 seconds.

---

## Media Playback

JARVIS detects media play intent from keywords: `play`, `watch`, `listen to`.

**Flow:**
1. Extracts the search term from your message.
2. Searches YouTube using `yt-dlp` for a direct URL match.
3. If no direct match found, falls back to a YouTube search results URL.
4. Shows you the URL and asks for approval before opening Firefox.

**Requires:** `yt-dlp` and `firefox` both installed and accessible in PATH.

---

## File Operations

### Reading a File
```
explain new_app.py
summarize ~/Downloads/script.js
what does data.txt contain
```
JARVIS searches `~/Downloads/` and its subdirectories automatically if no full path is given.

### Writing a File
```
write a professional program "X" into new_file.py
create a snake game in snake.py
```
JARVIS shows you the code and asks for approval before writing. If no filename is specified, it saves to `~/Downloads/` with an inferred name.

### Safety Rules
- JARVIS will never overwrite a file you just asked it to read.
- Write path defaults to `~/Downloads/` if no directory is specified.
- Python files are validated with `compile()` before writing.

---

## Shell Command Execution

### Approval Prompt
Every shell command shows an approval box before running:

```
┌─ Action Request ─────────────────────────
│  SHELL: <command>
└──────────────────────────────────────────
  Approve? [y/n/e=edit] (n):
```

- `y` — run the command
- `n` — skip it (you can optionally type a reason)
- `e` — edit the command before running

### Dangerous Commands
These get an extra red warning and require explicit `y`:
`rm -rf`, `dd`, `mkfs`, `sudo rm`, `shutdown`, `reboot`, `pkill`, `killall`

### Auto-Fix on Failure
If a command fails, JARVIS automatically classifies the error (command not found / dependency missing / permission denied / runtime error / unknown), generates a fix command, asks you to approve it, and runs it once. If the fix also fails, it asks you what to do.

---

## Memory System

JARVIS maintains several persistent JSON files in your home directory:

| File | Purpose |
|---|---|
| `~/.jarvis_memory.json` | Long-term facts you told JARVIS to remember |
| `~/.jarvis_session.json` | Session history summaries |
| `~/.jarvis_exec.json` | Successful and failed command history |
| `~/.jarvis_hashes.json` | SHA-256 hashes for file change detection |
| `~/.jarvis_errors.json` | Error patterns and their auto-fixes |
| `~/.jarvis_cmds.json` | Command reuse database |
| `~/.jarvis_sysinfo.json` | Cached system profile (refreshed on `/reprobe`) |

---

## Live Search & Web Search

### Live Mode (auto-triggered)
Activates automatically for queries about: `latest`, `news`, `score`, `today`, `current`, `live`, `price`, `result`.

Sources in priority order:
1. **Google News RSS** (via `feedparser`) — fastest, no API key needed
2. **NewsAPI** (via `requests`) — requires `NEWSAPI_KEY` environment variable
3. **DDGS** — always available fallback

### General Web Search
Triggered by phrases like: `search web`, `look up`, `google it`, `find online`, `search for`.

To disable web search entirely: `/web`

---

## Diagram & Flowchart Mode

Triggered by keywords: `flowchart`, `flow chart`, `architecture diagram`, `sequence diagram`, `visualize`, `explain with diagram`, `draw a diagram`.

Examples:
```
explain quantum computing with a flowchart
architecture diagram of a ROS2 system
```

JARVIS injects a diagram rendering hint into the system prompt and the LLM renders an ASCII art flowchart in the terminal.

---

## Creator Mode

Toggle with `/creator`.

In Creator Mode, JARVIS executes multi-step tasks with a **single approval gate** at the start instead of asking at every step. Useful for longer automated tasks where you trust the plan.

---

## Known Bugs & How to Work Around Them

---

### Bug 1 — Voice Input: `TypeError: cannot build parameter` spam

**What happens:** When `/voice` or `/voicein` is enabled, the terminal floods with `TypeError: cannot build parameter` and JACK server errors repeatedly, and no speech is ever captured.

**Root cause:** PyAudio fails to build audio stream parameters on some Ubuntu 24.04 setups due to ALSA/JACK driver conflicts. The code suppresses C-level ALSA errors but not Python-level TypeErrors from PyAudio's stream builder itself.

**Workarounds:**
```bash
# Option 1 — Use text input + voice output only (recommended)
/voiceout

# Option 2 — Force reinstall PyAudio
pip install --force-reinstall pyaudio

# Option 3 — Install missing ALSA dev headers then reinstall
sudo apt install libasound2-dev
pip install --force-reinstall pyaudio

# Option 4 — Diagnose your audio device
python3 -c "import pyaudio; p=pyaudio.PyAudio(); print(p.get_default_input_device_info())"
```

---

### Bug 2 — "open [website]" triggers YouTube instead of Firefox

**What happens:** Saying `open instagram.com` or `open the link chatgpt.com` causes JARVIS to search YouTube for that phrase and try to open a video.

**Root cause:** The media play intent detector matches broadly on "open X" style phrases before the URL/browser detector has a chance to run.

**Workaround — always use one of these phrasings:**
```
cmd to firefox "https://instagram.com"
/run firefox https://instagram.com
cmd to open firefox "https://chatgpt.com"
```
Never say "open the link X" or "open X.com" — those will route to YouTube.

---

### Bug 3 — "play another edit" repeats the same video

**What happens:** After playing a video, saying `play another edit of fictic` returns the exact same YouTube URL as before.

**Root cause:** `yt-dlp` returns the top result regardless of the word "another". JARVIS does not yet track previously played URLs to exclude them from future searches.

**Workaround — be specific about what you want:**
```
play the toji edit by fictic
play fictic gojo edit
play fictic edit with phonk music
```

---

### Bug 4 — `sudo apt-get update` mirror sync error

**What happens:** During an update command, you see:
```
E: Failed to fetch ... File has unexpected size ... Mirror sync in progress?
```

**Root cause:** This is a transient Ubuntu mirror issue unrelated to JARVIS. The Indian Ubuntu mirror (`in.archive.ubuntu.com`) was mid-sync at the time of the fetch.

**Workaround:**
```bash
# Option 1 — Wait a few minutes and retry

# Option 2 — Switch to the main mirror permanently
sudo sed -i 's|in.archive.ubuntu.com|archive.ubuntu.com|g' /etc/apt/sources.list
sudo apt-get update
```

---

### Bug 5 — `ros-jazzy-gazebo-ros-pkgs` not found

**What happens:** Trying to install Gazebo packages via `ros-jazzy-gazebo-ros-pkgs` fails with "Package has no installation candidate".

**Root cause:** In ROS2 Jazzy, classic Gazebo 11 has been replaced by **Gazebo Harmonic (gz-harmonic)**. The old package name no longer exists in the Jazzy repos.

**Correct install commands:**
```bash
sudo apt install ros-jazzy-ros-gz
# or for the full simulation bridge:
sudo apt install ros-jazzy-ros-gz-sim
# verify it works:
gz sim --version
```

---

### Bug 6 — Approval prompt requires pressing `y` twice

**What happens:** After an interrupted action, the approval prompt accepts your first `y` but immediately shows another prompt, requiring a second confirmation.

**Root cause:** Leftover characters in the stdin buffer from a prior interrupted command or paste operation.

**Workaround:** Press Enter once to flush the buffer, then type `y` and Enter normally.

---

### Bug 7 — Voice Output (TTS) fails when offline

**What happens:** `/voiceout` is enabled but JARVIS produces no audio and shows no error.

**Root cause:** `edge-tts` uses Microsoft's Azure TTS service which requires an active internet connection. There is no offline fallback built in.

**Workaround — install an offline TTS engine:**
```bash
pip install pyttsx3
```
Note: this requires modifying the `speak()` function in the source code to use `pyttsx3` instead of `edge-tts`.

---

### Bug 8 — File write goes to `~/Downloads/` without asking where

**What happens:** When you say *"write a program"* without specifying a filename or path, JARVIS saves the file to `~/Downloads/` with an auto-inferred name and only sometimes warns you.

**Root cause:** By design the default path is `~/Downloads/`, but the warning message is only shown in certain code paths.

**Best practice — always specify the filename explicitly:**
```
write a subway surf game into subway_game.py
create a todo app in todo_app.py
write the calculator program into ~/Desktop/calc.py
```

---

## Data Files Created by JARVIS

All files are in your home directory (`~/`). To fully reset JARVIS state:

```bash
rm ~/.jarvis_memory.json \
   ~/.jarvis_session.json \
   ~/.jarvis_exec.json \
   ~/.jarvis_hashes.json \
   ~/.jarvis_errors.json \
   ~/.jarvis_cmds.json \
   ~/.jarvis_sysinfo.json
```

---

## Version History Summary

| Version | Key Additions |
|---|---|
| v9.1 | Mode system, error memory, SHA-256 hashes, voice I/O toggles, 1-retry rule |
| v10.0 | SmartProgress animations, thinking gap, stage tracker, diagram renderer, streaming |
| v10.2 | 5-type error classifier, state machine display, edit-before-run, web search v2 |
| v11.0 | Voice window (Tkinter), Creator Mode, Brain-First pipeline, Live Mode (RSS+NewsAPI+DDGS) |
| v12.0 | MediaPlay (YouTube→Firefox), VoiceSync fix, Instant Ctrl+C, SmartInstall, CMDValidator, NoVoiceDelay |

---

## Quick Reference Card

```
Start JARVIS       : python3 jarvis_final.py
Voice TTS output   : /voiceout
Full voice mode    : /voice  (mic buggy — see Bug 1)
Open a website     : cmd to firefox "https://site.com"
Play YouTube       : play <song or video name>
Run shell command  : cmd to <what you want>
Read/explain file  : explain <filename>
Write code to file : write <program> into <file.py>
Live news search   : latest news about <topic>
Save a memory      : remember that <fact>
View memories      : /memory
System info        : /sysinfo
Full help          : /help
Exit               : /exit  or  Ctrl+C at prompt
```

---

*JARVIS v12.0 — Built by Loki | Runs 100% locally on Ollama | Ubuntu 24.04 LTS*
