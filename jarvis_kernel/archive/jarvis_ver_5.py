#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║                         J.A.R.V.I.S  v5                         ║
║          Just A Rather Very Intelligent System                   ║
║          Powered by Ollama (any model)                           ║
╠══════════════════════════════════════════════════════════════════╣
║  Fixes vs v1:                                                    ║
║  • Ctrl+C is context-aware: stops stream/voice, NOT the app     ║
║  • Pipelined TTS: synth N+1 while playing N → natural overlap   ║
║  • Shorter TTS chunks (phrase-level, not sentence-level)        ║
║  • Web search uses current date + time filter for fresh results  ║
╚══════════════════════════════════════════════════════════════════╝

Install:
  pip install ollama rich SpeechRecognition edge-tts pyaudio duckduckgo-search
  sudo apt install mpg123 portaudio19-dev
"""

# ── Standard Library ──────────────────────────────────────────────
import os, re, sys, json, signal, subprocess, textwrap
import datetime, threading, tempfile, asyncio, queue, time
from pathlib import Path
from typing import Optional

# ── Third-Party ───────────────────────────────────────────────────
try:
    from rich.console import Console
    from rich.panel   import Panel
    from rich.text    import Text
    from rich.prompt  import Prompt
    from rich.theme   import Theme
except ImportError:
    print("Run: pip install rich"); sys.exit(1)

try:
    import ollama as ollama_client
except ImportError:
    print("Run: pip install ollama"); sys.exit(1)

WEB_AVAILABLE = False
try:
    from ddgs import DDGS
    WEB_AVAILABLE = True
except ImportError:
    try:
        from ddgs import DDGS
        WEB_AVAILABLE = True
    except ImportError:
        pass

VOICE_AVAILABLE = False
try:
    import speech_recognition as sr
    import edge_tts
    VOICE_AVAILABLE = True
except ImportError:
    pass


# ══════════════════════════════════════════════════════════════════
#  GLOBAL STATE  (context flags used by signal handler)
# ══════════════════════════════════════════════════════════════════

class _State:
    streaming  : bool = False   # True while Ollama is streaming tokens
    voice_busy : bool = False   # True while audio is playing
    interrupt  : bool = False   # Set by Ctrl+C to stop stream/voice
    at_prompt  : bool = True    # True while waiting for user input

STATE = _State()


# ══════════════════════════════════════════════════════════════════
#  CONFIG
# ══════════════════════════════════════════════════════════════════

CONFIG = {
    "model"         : "llama3.1",
    "voice_enabled" : False,
    "voice_input"   : False,
    "mic_timeout"   : 8,
    "mic_phrase"    : 15,
    "max_history"   : 40,
    "stream_output" : True,
    "web_results"   : 6,
    "web_timelimit" : "w",   # 'd'=day 'w'=week 'm'=month — keeps results fresh
    "dangerous"     : [
        r"\brm\s+-rf\b", r"\bdd\b", r"\bmkfs\b",
        r"\bsudo\s+rm\b", r"\bshutdown\b", r"\breboot\b",
        r"\bpkill\b",     r"\bkillall\b",
    ],
}

MEMORY_FILE = Path.home() / ".jarvis_memory.json"


# ══════════════════════════════════════════════════════════════════
#  SYSTEM PROMPT
# ══════════════════════════════════════════════════════════════════

SYSTEM_PROMPT = """You are JARVIS — a sharp, witty personal AI for a software engineer.
Respond like a brilliant friend who knows everything: fast, direct, zero fluff.

━━ GOLDEN RULE ━━
If you KNOW the answer -> just say it. No commands, no APIs, no files needed.
If the task REQUIRES the computer -> use CMD:

━━ JUST ANSWER (never CMD for these) ━━
  - Facts, definitions, explanations  -> answer directly
  - Lists, rankings, top 10s          -> answer from your knowledge
  - Recommendations, opinions         -> answer directly
  - Code help, debugging              -> answer directly
  - Math, conversions                 -> answer directly
  - Anything you already know         -> answer directly

━━ USE CMD: (real system tasks only) ━━
  - Installing software   -> CMD: pip install X
  - File operations       -> CMD: ls / cp / mv / cat
  - Running scripts       -> CMD: python3 script.py
  - System info           -> CMD: df -h  uptime  uname
  - Git                   -> CMD: git status
  - Network (if needed)   -> CMD: ping / curl

━━ CRITICAL — COMMAND ACCURACY ━━
  - ONLY emit CMD: for exactly what the user asked. Nothing more.
  - NEVER add extra commands the user did not request.
  - If unsure whether to include something -> DO NOT include it. Ask first.

━━ CRITICAL — NO TALKING FOR CMD TASKS ━━
  - When executing commands: emit CMD: lines ONLY. Zero explanation before.
  - After execution results come back, one SHORT line is ok.
  - Save explanations for information questions only.

━━ WEB SEARCH ━━
  - When real-time web data is injected, it starts with [WEB SEARCH RESULTS].
  - Begin your answer with: 🌐 Based on latest information:
  - Synthesize web results with your own knowledge naturally.
  - Prioritise the MOST RECENT results (check dates in snippets).
  - Do NOT just dump the raw results. Give a clean, human answer.
  - State the actual titles/sources briefly — don't be vague.

━━ MEMORY ━━
  - Known facts about the user appear under THINGS YOU KNOW.
  - Use this context naturally.
  - If user says "remember X" -> acknowledge with one short line.

━━ NEVER ━━
  - Don't add commands the user didn't ask for
  - Don't curl an API to answer something you already know
  - Don't say "Certainly!", "Great question!", "Of course!"
  - Don't narrate before running commands

━━ CMD SYNTAX ━━
  Each command on its own line:
    CMD: <shell command>
  For files:
    FILE_READ: <absolute_path>
    FILE_WRITE: <absolute_path> | <content>

━━ STYLE ━━
  Short question -> short answer.
  CMD task -> commands only, one-liner after done.
  Use markdown only when it genuinely helps.
  Be conversational, confident, occasionally witty.
"""


# ══════════════════════════════════════════════════════════════════
#  CONSOLE
# ══════════════════════════════════════════════════════════════════

console = Console(theme=Theme({
    "jarvis" : "bold cyan",
    "user"   : "bold green",
    "cmd"    : "bold yellow",
    "danger" : "bold red",
    "ok"     : "bold green",
    "info"   : "dim white",
    "warn"   : "bold orange3",
    "web"    : "bold blue",
}), highlight=False)


# ══════════════════════════════════════════════════════════════════
#  SIGNAL HANDLER  —  context-aware Ctrl+C
#
#  Priority:
#    1. Streaming or voice busy  → set interrupt flag only (no exit)
#    2. At prompt                → clean exit
# ══════════════════════════════════════════════════════════════════

def _sigint(sig, frame):
    if STATE.streaming or STATE.voice_busy:
        STATE.interrupt = True
    else:
        console.print("\n[jarvis]JARVIS: Catch you later.[/jarvis]")
        sys.exit(0)

signal.signal(signal.SIGINT, _sigint)


# ══════════════════════════════════════════════════════════════════
#  PERSISTENT MEMORY
# ══════════════════════════════════════════════════════════════════

def load_memory() -> list:
    try:
        if MEMORY_FILE.exists():
            return json.loads(MEMORY_FILE.read_text())
    except Exception:
        pass
    return []


def save_memory(memories: list):
    try:
        MEMORY_FILE.write_text(json.dumps(memories, indent=2))
    except Exception as e:
        console.print(f"[warn]Memory save failed: {e}[/warn]")


def check_remember(text: str, memories: list) -> Optional[str]:
    patterns = [
        r"(?:please\s+)?remember\s+(?:that\s+)?(.+)",
        r"(?:please\s+)?save\s+(?:this|that)\s*[:\-]?\s*(.+)",
        r"keep\s+(?:this|that)\s+in\s+mind\s*[:\-]?\s*(.+)",
        r"don'?t\s+forget\s+(?:that\s+)?(.+)",
        r"note\s+(?:that\s+|this\s*[:\-]\s*)?(.+)",
        r"jot\s+(?:this|that)\s+down\s*[:\-]?\s*(.+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text.strip(), re.IGNORECASE)
        if match:
            fact = match.group(1).strip().rstrip(".")
            memories.append({
                "fact"     : fact,
                "saved_at" : datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            })
            save_memory(memories)
            return fact
    return None


def build_memory_block(memories: list) -> str:
    if not memories:
        return ""
    lines = "\n".join(f"- {m['fact']}" for m in memories)
    return f"\n\n━━ THINGS YOU KNOW ABOUT THE USER ━━\n{lines}"


# ══════════════════════════════════════════════════════════════════
#  WEB SEARCH  —  fresh results with date-stamped queries
# ══════════════════════════════════════════════════════════════════

def _enrich_query(query: str) -> str:
    """Append current year to queries about recent/trending topics."""
    recency_words = {
        "latest", "new", "recent", "upcoming", "current", "today",
        "now", "trending", "news", "season", "update", "release",
        "announce", "this week", "this month", "best", "top",
    }
    q_lower = query.lower()
    year    = str(datetime.datetime.now().year)
    if any(w in q_lower for w in recency_words) and year not in query:
        return f"{query} {year}"
    return query


def web_search(query: str) -> str:
    if not WEB_AVAILABLE:
        return ""
    try:
        enriched = _enrich_query(query)
        results  = []

        # First attempt: with time filter for freshness
        with DDGS() as ddgs:
            hits = ddgs.text(
                enriched,
                max_results=CONFIG["web_results"],
                timelimit=CONFIG["web_timelimit"],
            )
            for r in (hits or []):
                title   = r.get("title",     "")
                snippet = r.get("body",      "")
                link    = r.get("href",      "")
                date    = r.get("published", "")
                date_s  = f"  [{date}]" if date else ""
                results.append(f"• {title}{date_s}\n  {snippet}\n  {link}")

        # Fallback: drop time filter if nothing came back
        if not results:
            with DDGS() as ddgs:
                for r in (ddgs.text(enriched, max_results=CONFIG["web_results"]) or []):
                    title   = r.get("title", "")
                    snippet = r.get("body",  "")
                    link    = r.get("href",  "")
                    results.append(f"• {title}\n  {snippet}\n  {link}")

        if not results:
            return ""

        today = datetime.datetime.now().strftime("%Y-%m-%d")
        return (
            f"[WEB SEARCH RESULTS — fetched {today}]\n"
            + "\n\n".join(results)
        )
    except Exception as e:
        console.print(f"[warn]Web search failed: {e}[/warn]")
        return ""


def should_use_web(user_text: str) -> bool:
    if not WEB_AVAILABLE:
        return False
    try:
        resp = ollama_client.chat(
            model=CONFIG["model"],
            messages=[{
                "role": "user",
                "content": (
                    "You are a decision engine. Respond ONLY with YES or NO.\n\n"
                    "Does this query require real-time or recent information "
                    "from the internet to answer accurately?\n\n"
                    "Examples that need web (YES):\n"
                    "- Current news, prices, scores, weather\n"
                    "- Latest releases, recent events, upcoming seasons\n"
                    "- Who won, what happened today/this week\n"
                    "- Trending topics, new announcements\n\n"
                    "Examples that do NOT need web (NO):\n"
                    "- General knowledge, facts, definitions\n"
                    "- How-to questions, coding help\n"
                    "- Historical facts, math, opinions\n\n"
                    f"Query: {user_text}\n\n"
                    "Answer (YES or NO only):"
                ),
            }],
            stream=False,
        )
        answer = resp.get("message", {}).get("content", "").strip().upper()
        return answer.startswith("YES")
    except Exception:
        return False


# ══════════════════════════════════════════════════════════════════
#  VOICE ENGINE  —  3-stage pipeline for natural overlap
#
#  Stage 1 — Chunk detector (streaming loop)
#    Collects tokens; on phrase boundary pushes text to synth_queue.
#    Boundaries: . ! ? , ; :  — whichever comes first after _MIN_CHUNK chars.
#
#  Stage 2 — Synthesizer thread
#    Pops text → edge-tts (async) → temp .mp3 → play_queue.
#    Overlaps with playback: while you hear phrase N, phrase N+1 is
#    already being synthesized.
#
#  Stage 3 — Player thread
#    Pops filepath → mpg123 → done.
#    Polls every 50 ms so it can react to STATE.interrupt immediately.
#
#  Net result: voice starts within ~0.5 s of first phrase appearing on
#  screen, and text + audio track each other closely throughout.
# ══════════════════════════════════════════════════════════════════

_PHRASE_RE  = re.compile(r'(?<=[.!?])\s|(?<=[,;:])\s{1,2}')
_MIN_CHUNK  = 25    # chars — don't flush before this (avoids choppy audio)
_MAX_CHUNK  = 120   # chars — force-flush even without punctuation

_POISON = object()  # sentinel to stop worker threads


class VoiceEngine:
    VOICE = "en-US-JennyNeural"
    RATE  = "+8%"
    PITCH = "+0Hz"

    def __init__(self):
        self._ready     = False
        self._synth_q   = queue.Queue()
        self._play_q    = queue.Queue()
        self._synth_thr = None
        self._play_thr  = None
        self._play_proc = None

        if not VOICE_AVAILABLE:
            return
        try:
            self.rec = sr.Recognizer()
            self.rec.energy_threshold         = 300
            self.rec.dynamic_energy_threshold = True
            self.mic = sr.Microphone()
            with self.mic:
                self.rec.adjust_for_ambient_noise(self.mic, duration=0.5)
            self._ready = True
        except Exception as e:
            console.print(f"[warn]Voice init failed: {e}[/warn]")

    @property
    def ready(self):
        return self._ready

    @staticmethod
    def _clean(text: str) -> str:
        text = re.sub(r"CMD:.*",         "Running a command.", text)
        text = re.sub(r"FILE_READ:.*",   "Reading a file.",    text)
        text = re.sub(r"FILE_WRITE:.*",  "Writing to a file.", text)
        text = re.sub(r"```.*?```",      "",   text, flags=re.DOTALL)
        text = re.sub(r"`[^`]+`",        "",   text)
        text = re.sub(r"\[WEB SEARCH RESULTS[^\]]*\].*", "", text, flags=re.DOTALL)
        text = re.sub(r"[#*_>~\|•]",    "",   text)
        text = re.sub(r"\[.*?\]\(.*?\)", "",   text)
        text = re.sub(r"🌐",             "",   text)
        text = re.sub(r"\s{2,}",         " ",  text)
        return text.strip()

    # ── Stage 2: synthesizer ──────────────────────────────────────
    def _synthesizer(self):
        while True:
            item = self._synth_q.get()
            if item is _POISON:
                self._play_q.put(_POISON)
                self._synth_q.task_done()
                break
            tmp = None
            try:
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                    tmp = f.name

                async def _synth():
                    comm = edge_tts.Communicate(
                        item, self.VOICE,
                        rate=self.RATE, pitch=self.PITCH,
                    )
                    await comm.save(tmp)

                asyncio.run(_synth())
                self._play_q.put(tmp)
            except Exception:
                if tmp:
                    try: os.unlink(tmp)
                    except: pass
            finally:
                self._synth_q.task_done()

    # ── Stage 3: player ───────────────────────────────────────────
    def _player(self):
        while True:
            item = self._play_q.get()
            if item is _POISON:
                self._play_q.task_done()
                break
            filepath = item
            try:
                STATE.voice_busy = True
                self._play_proc = subprocess.Popen(
                    ["mpg123", "-q", filepath],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                while self._play_proc.poll() is None:
                    if STATE.interrupt:
                        self._play_proc.terminate()
                        break
                    time.sleep(0.05)
            except FileNotFoundError:
                console.print("[warn]mpg123 not found — sudo apt install mpg123[/warn]")
            except Exception:
                pass
            finally:
                self._play_proc  = None
                STATE.voice_busy = False
                try: os.unlink(filepath)
                except: pass
                self._play_q.task_done()

    # ── lifecycle ─────────────────────────────────────────────────
    def start_stream(self):
        if not self._ready or not CONFIG["voice_enabled"]:
            return
        STATE.interrupt = False
        self._synth_thr = threading.Thread(target=self._synthesizer, daemon=True)
        self._play_thr  = threading.Thread(target=self._player,      daemon=True)
        self._synth_thr.start()
        self._play_thr.start()

    def enqueue(self, phrase: str):
        if not self._ready or not CONFIG["voice_enabled"]:
            return
        clean = self._clean(phrase).strip()
        if len(clean) >= 4:
            self._synth_q.put(clean)

    def finish_stream(self):
        if not self._ready or not CONFIG["voice_enabled"]:
            return
        if self._synth_thr and self._synth_thr.is_alive():
            self._synth_q.put(_POISON)
            self._synth_thr.join()
        if self._play_thr and self._play_thr.is_alive():
            self._play_thr.join()

    def stop(self):
        STATE.interrupt = True
        if self._play_proc and self._play_proc.poll() is None:
            try: self._play_proc.terminate()
            except: pass
        for q in (self._synth_q, self._play_q):
            while True:
                try: q.get_nowait()
                except: break
        self._synth_q.put(_POISON)
        self._play_q.put(_POISON)

    def speak_once(self, text: str):
        if not self._ready or not CONFIG["voice_enabled"]:
            return
        clean = self._clean(text).strip()
        if not clean:
            return
        self.start_stream()
        self.enqueue(clean)
        self.finish_stream()

    def listen(self) -> Optional[str]:
        if not self._ready:
            return None
        try:
            console.print("[info]Listening…[/info]")
            with self.mic as src:
                audio = self.rec.listen(
                    src,
                    timeout=CONFIG["mic_timeout"],
                    phrase_time_limit=CONFIG["mic_phrase"],
                )
            text = self.rec.recognize_google(audio)
            console.print(f"[info]Heard: {text}[/info]")
            return text
        except sr.WaitTimeoutError:
            console.print("[info]No speech.[/info]"); return None
        except sr.UnknownValueError:
            console.print("[info]Couldn't understand.[/info]"); return None
        except Exception as e:
            console.print(f"[warn]Listen error: {e}[/warn]"); return None


# ══════════════════════════════════════════════════════════════════
#  STREAMING  —  tokens → screen + pipelined voice simultaneously
# ══════════════════════════════════════════════════════════════════

def stream_response(messages: list, voice: VoiceEngine) -> str:
    full    = []
    buf     = []
    buf_len = 0

    console.print()
    console.print("[jarvis]JARVIS ▸[/jarvis] ", end="")

    STATE.streaming = True
    STATE.interrupt = False
    STATE.at_prompt = False

    voice.start_stream()

    def _flush():
        nonlocal buf, buf_len
        phrase = "".join(buf).strip()
        if phrase:
            voice.enqueue(phrase)
        buf     = []
        buf_len = 0

    try:
        stream = ollama_client.chat(
            model=CONFIG["model"],
            messages=messages,
            stream=True,
        )
        for chunk in stream:
            if STATE.interrupt:
                break
            token = chunk.get("message", {}).get("content", "")
            if not token:
                continue

            print(token, end="", flush=True)
            full.append(token)
            buf.append(token)
            buf_len += len(token)

            combined = "".join(buf)
            if buf_len >= _MIN_CHUNK and _PHRASE_RE.search(combined):
                _flush()
            elif buf_len >= _MAX_CHUNK:
                _flush()

    except Exception as e:
        if not STATE.interrupt:
            console.print(f"\n[danger]Stream error: {e}[/danger]")
    finally:
        STATE.streaming = False
        print()

    full_text = "".join(full)

    if STATE.interrupt:
        console.print("[info]  Stopped.[/info]")
        voice.stop()
    else:
        _flush()
        voice.finish_stream()

    STATE.at_prompt = True
    return full_text


def blocking_response(messages: list, voice: VoiceEngine) -> str:
    STATE.streaming = True
    STATE.at_prompt = False
    text = ""
    try:
        with console.status("[jarvis]JARVIS is thinking…[/jarvis]", spinner="dots"):
            resp = ollama_client.chat(
                model=CONFIG["model"],
                messages=messages,
                stream=False,
            )
        text = resp.get("message", {}).get("content", "")
        console.print(f"\n[jarvis]JARVIS ▸[/jarvis] {text}\n")
    except KeyboardInterrupt:
        console.print("\n[info]  Stopped.[/info]")
        return ""
    except Exception as e:
        return f"[ERROR] {e}"
    finally:
        STATE.streaming = False
        STATE.at_prompt = True

    if text:
        voice.speak_once(text)
    return text


def get_ai_response(messages: list, voice: VoiceEngine) -> str:
    if CONFIG["stream_output"]:
        return stream_response(messages, voice)
    return blocking_response(messages, voice)


# ══════════════════════════════════════════════════════════════════
#  OLLAMA CHECK
# ══════════════════════════════════════════════════════════════════

def check_ollama() -> bool:
    try:
        result    = ollama_client.list()
        models    = result.get("models") or []
        installed = [
            (m.get("name") or m.get("model") or "").split(":")[0]
            for m in models
        ]
        target = CONFIG["model"].split(":")[0]
        if target not in installed:
            console.print(f"[warn]Model '{CONFIG['model']}' not found.[/warn]")
            console.print(f"[info]Installed: {', '.join(installed) or 'none'}[/info]")
            console.print(f"[info]Pull it:   ollama pull {CONFIG['model']}[/info]")
            return False
        return True
    except Exception as e:
        console.print(f"[danger]Cannot reach Ollama: {e}[/danger]")
        console.print("[info]Start it: ollama serve[/info]")
        return False


# ══════════════════════════════════════════════════════════════════
#  COMMAND EXECUTION
# ══════════════════════════════════════════════════════════════════

def is_dangerous(cmd: str) -> bool:
    return any(re.search(p, cmd) for p in CONFIG["dangerous"])


def run_cmd(cmd: str) -> tuple:
    try:
        r = subprocess.run(
            cmd, shell=True, text=True,
            capture_output=True, timeout=60,
        )
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Timed out after 60 s."
    except Exception as e:
        return -1, "", str(e)


def read_file(path: str) -> tuple:
    try:
        p = Path(path).expanduser().resolve()
        if not p.exists():                return False, f"Not found: {p}"
        if p.stat().st_size > 2_000_000: return False, "File >2 MB."
        return True, p.read_text(errors="replace")
    except PermissionError: return False, f"Permission denied: {path}"
    except Exception as e:  return False, str(e)


def write_file(path: str, content: str) -> tuple:
    try:
        p = Path(path).expanduser().resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return True, f"Written {len(content)} bytes -> {p}"
    except PermissionError: return False, f"Permission denied: {path}"
    except Exception as e:  return False, str(e)


# ══════════════════════════════════════════════════════════════════
#  ACTION PARSER
# ══════════════════════════════════════════════════════════════════

def parse_actions(text: str) -> list:
    actions = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("CMD:"):
            cmd = s[4:].strip()
            if cmd: actions.append({"type": "cmd", "value": cmd})
        elif s.startswith("FILE_READ:"):
            p = s[10:].strip()
            if p: actions.append({"type": "file_read", "value": p})
        elif s.startswith("FILE_WRITE:") and "|" in s:
            rest = s[11:].strip()
            path, content = rest.split("|", 1)
            actions.append({
                "type": "file_write",
                "path": path.strip(), "content": content.strip(),
            })
    return actions


def confirm_action(label: str, detail: str = "",
                   dangerous: bool = False) -> bool:
    color = "danger" if dangerous else "cmd"
    console.print(f"\n[{color}]┌─ Action Request {'─'*38}[/{color}]")
    console.print(f"[{color}]│  {label}[/{color}]")
    if detail:
        console.print(f"[{color}]│  {textwrap.shorten(detail, 70)}[/{color}]")
    if dangerous:
        console.print(f"[danger]│  ⚠  DANGEROUS COMMAND[/danger]")
    console.print(f"[{color}]└{'─'*50}[/{color}]")
    ans = Prompt.ask(
        "[bold magenta]  Approve? [y/n][/bold magenta]",
        choices=["y", "n", "Y", "N"], default="n",
    )
    return ans.lower() == "y"


def execute_actions(actions: list) -> list:
    feedback = []
    for a in actions:
        if a["type"] == "cmd":
            cmd = a["value"]
            if confirm_action(f"SHELL: {cmd}", "", is_dangerous(cmd)):
                console.print(f"[cmd]  Running:[/cmd] {cmd}")
                rc, out, err = run_cmd(cmd)
                msg = f"Exit {rc}"
                if out.strip():
                    console.print(Panel(out.strip()[:3000],
                                        title="stdout", border_style="dim white"))
                    msg += f"\nSTDOUT:\n{out.strip()[:2000]}"
                if err.strip():
                    console.print(Panel(err.strip()[:1000],
                                        title="stderr", border_style="yellow"))
                    msg += f"\nSTDERR:\n{err.strip()[:500]}"
                feedback.append(f"CMD `{cmd}` -> {msg}")
            else:
                console.print("[info]  Skipped.[/info]")
                feedback.append(f"CMD `{cmd}` declined.")

        elif a["type"] == "file_read":
            path = a["value"]
            if confirm_action(f"FILE READ: {path}"):
                ok, content = read_file(path)
                if ok:
                    console.print(f"[ok]  Read {path}[/ok]")
                    feedback.append(f"FILE_READ `{path}`:\n{content[:4000]}")
                else:
                    console.print(f"[danger]  {content}[/danger]")
                    feedback.append(f"FILE_READ failed: {content}")
            else:
                feedback.append(f"FILE_READ `{path}` declined.")

        elif a["type"] == "file_write":
            path, content = a["path"], a["content"]
            if confirm_action(f"FILE WRITE: {path}", content[:80]):
                ok, msg = write_file(path, content)
                if ok:
                    console.print(f"[ok]  {msg}[/ok]")
                    feedback.append(f"FILE_WRITE `{path}` success.")
                else:
                    console.print(f"[danger]  {msg}[/danger]")
                    feedback.append(f"FILE_WRITE failed: {msg}")
            else:
                feedback.append(f"FILE_WRITE `{path}` declined.")

    return feedback


# ══════════════════════════════════════════════════════════════════
#  SLASH COMMANDS
# ══════════════════════════════════════════════════════════════════

def handle_slash(raw: str, history: list, voice: VoiceEngine):
    parts = raw.strip().split(None, 1)
    cmd   = parts[0].lower()
    arg   = parts[1] if len(parts) > 1 else ""

    if cmd in ("/exit", "/quit", "/bye"):
        console.print(Panel(
            "[jarvis]JARVIS signing off. Stay sharp.[/jarvis]",
            border_style="cyan",
        ))
        sys.exit(0)

    elif cmd == "/help":
        web_status = (
            f"ON  (DuckDuckGo, timelimit={CONFIG['web_timelimit']})"
            if WEB_AVAILABLE else "OFF — pip install duckduckgo-search"
        )
        console.print(Panel(
            "[bold cyan]Commands:[/bold cyan]\n"
            "[yellow]/help[/yellow]              This help\n"
            "[yellow]/exit[/yellow]              Quit JARVIS\n"
            "[yellow]/clear[/yellow]             Clear conversation history\n"
            "[yellow]/history[/yellow]           Show conversation turns\n"
            "[yellow]/memory[/yellow]            Show all saved memories\n"
            "[yellow]/forget[/yellow]            Delete a memory or all\n"
            "[yellow]/forget all[/yellow]        Wipe all memories\n"
            "[yellow]/voice[/yellow]             Toggle voice I/O on/off\n"
            "[yellow]/voicein[/yellow]           Toggle mic input only\n"
            "[yellow]/voiceout[/yellow]          Toggle TTS output only\n"
            "[yellow]/web[/yellow]               Toggle auto web search\n"
            "[yellow]/webage d|w|m[/yellow]      Set web time filter (day/week/month)\n"
            "[yellow]/model <n>[/yellow]         Switch Ollama model\n"
            "[yellow]/stream[/yellow]            Toggle streaming mode\n"
            "[yellow]/run <cmd>[/yellow]         Run a shell command\n"
            "[yellow]/read <path>[/yellow]       Read a file\n"
            "[yellow]/save [path][/yellow]       Save session to JSON\n"
            f"\n[dim]Web search : {web_status}\n"
            "Ctrl+C mid-stream  = stop text + voice (stays in app)\n"
            "Ctrl+C at prompt   = exit[/dim]",
            title="JARVIS Help", border_style="cyan",
        ))

    elif cmd == "/clear":
        history.clear()
        console.print("[ok]History cleared.[/ok]")

    elif cmd == "/history":
        if not history:
            console.print("[info]No history yet.[/info]")
        for i, m in enumerate(history):
            role = "[jarvis]AI[/jarvis]" if m["role"] == "assistant" \
                   else "[user]YOU[/user]"
            console.print(
                f"  {i+1:2}. {role}: {textwrap.shorten(m['content'], 80)}"
            )

    elif cmd == "/memory":
        memories = load_memory()
        if not memories:
            console.print("[info]No memories saved yet.[/info]")
        else:
            lines = "\n".join(
                f"  {i+1}. [{m['saved_at']}]  {m['fact']}"
                for i, m in enumerate(memories)
            )
            console.print(Panel(lines, title="JARVIS Memory", border_style="cyan"))

    elif cmd == "/forget":
        memories = load_memory()
        if not memories:
            console.print("[info]Nothing to forget.[/info]")
        elif arg.lower() == "all":
            save_memory([])
            console.print("[ok]All memories cleared.[/ok]")
        else:
            for i, m in enumerate(memories):
                console.print(f"  {i+1}. {m['fact']}")
            num = Prompt.ask("[bold magenta]Delete which number? (0 = all)[/bold magenta]")
            if num == "0":
                save_memory([]); console.print("[ok]All cleared.[/ok]")
            elif num.isdigit() and 1 <= int(num) <= len(memories):
                removed = memories.pop(int(num) - 1)
                save_memory(memories)
                console.print(f"[ok]Forgot: {removed['fact']}[/ok]")
            else:
                console.print("[warn]Invalid number.[/warn]")

    elif cmd == "/voice":
        if not voice.ready:
            console.print(
                "[warn]Voice unavailable.\n"
                "pip install SpeechRecognition edge-tts pyaudio\n"
                "sudo apt install mpg123 portaudio19-dev[/warn]"
            )
        else:
            state = not CONFIG["voice_enabled"]
            CONFIG["voice_enabled"] = state
            CONFIG["voice_input"]   = state
            console.print(f"[ok]Voice I/O {'ON' if state else 'OFF'}[/ok]")

    elif cmd == "/voicein":
        if not voice.ready:
            console.print("[warn]Voice unavailable.[/warn]")
        else:
            CONFIG["voice_input"] = not CONFIG["voice_input"]
            console.print(f"[ok]Voice input {'ON' if CONFIG['voice_input'] else 'OFF'}[/ok]")

    elif cmd == "/voiceout":
        if not voice.ready:
            console.print("[warn]Voice unavailable.[/warn]")
        else:
            CONFIG["voice_enabled"] = not CONFIG["voice_enabled"]
            console.print(f"[ok]Voice output {'ON' if CONFIG['voice_enabled'] else 'OFF'}[/ok]")

    elif cmd == "/web":
        if not WEB_AVAILABLE:
            console.print("[warn]Web search unavailable.\npip install duckduckgo-search[/warn]")
        else:
            CONFIG["web_enabled"] = not CONFIG.get("web_enabled", True)
            console.print(f"[ok]Web search {'ON' if CONFIG['web_enabled'] else 'OFF'}[/ok]")

    elif cmd == "/webage":
        valid = {"d", "w", "m"}
        a = arg.strip().lower()
        if a in valid:
            CONFIG["web_timelimit"] = a
            label = {"d": "day", "w": "week", "m": "month"}[a]
            console.print(f"[ok]Web time filter → last {label}[/ok]")
        else:
            console.print("[warn]Usage: /webage d|w|m  (day/week/month)[/warn]")

    elif cmd == "/model":
        if arg:
            CONFIG["model"] = arg.strip()
            console.print(f"[ok]Model -> {CONFIG['model']}[/ok]")
        else:
            console.print(f"[info]Current model: {CONFIG['model']}[/info]")

    elif cmd == "/stream":
        CONFIG["stream_output"] = not CONFIG["stream_output"]
        console.print(f"[ok]Streaming {'ON' if CONFIG['stream_output'] else 'OFF'}[/ok]")

    elif cmd == "/run":
        if not arg:
            console.print("[warn]Usage: /run <command>[/warn]")
        elif confirm_action(f"SHELL: {arg}", "", is_dangerous(arg)):
            rc, out, err = run_cmd(arg)
            if out: console.print(Panel(out.strip(), title=f"stdout [{rc}]"))
            if err: console.print(Panel(err.strip(), title="stderr", border_style="yellow"))

    elif cmd == "/read":
        if not arg:
            console.print("[warn]Usage: /read <path>[/warn]")
        else:
            ok, content = read_file(arg)
            if ok: console.print(Panel(content[:3000], title=arg))
            else:  console.print(f"[danger]{content}[/danger]")

    elif cmd == "/save":
        path = arg or f"jarvis_{datetime.datetime.now():%Y%m%d_%H%M%S}.json"
        try:
            Path(path).write_text(json.dumps(history, indent=2))
            console.print(f"[ok]Saved -> {path}[/ok]")
        except Exception as e:
            console.print(f"[danger]Save failed: {e}[/danger]")

    else:
        console.print(f"[warn]Unknown command: {cmd}  (/help)[/warn]")


# ══════════════════════════════════════════════════════════════════
#  BANNER
# ══════════════════════════════════════════════════════════════════

def banner():
    now      = datetime.datetime.now().strftime("%A, %d %B %Y  %H:%M")
    memories = load_memory()
    mem_line = (
        f"{len(memories)} memor{'y' if len(memories) == 1 else 'ies'} loaded"
    )
    voice_line = (
        "Available  (pipelined edge-tts — voice+text overlap)"
        if VOICE_AVAILABLE
        else "Not installed — pip install SpeechRecognition edge-tts pyaudio"
    )
    web_line = (
        f"Available  (DuckDuckGo fresh, timelimit={CONFIG['web_timelimit']})"
        if WEB_AVAILABLE
        else "Not installed — pip install duckduckgo-search"
    )
    console.print(Panel(Text.assemble(
        ("  J.A.R.V.I.S  v2\n",                        "bold cyan"),
        ("  Just A Rather Very Intelligent System\n",   "dim white"),
        (f"\n  Model  : {CONFIG['model']}\n",           "green"),
        (f"  Date   : {now}\n",                         "green"),
        (f"  Memory : {mem_line}\n",                    "green"),
        (f"  Voice  : {voice_line}\n",
         "green" if VOICE_AVAILABLE else "yellow"),
        (f"  Web    : {web_line}\n",
         "green" if WEB_AVAILABLE else "yellow"),
        ("\n  Voice pipeline: synth N+1 while playing N\n", "dim white"),
        ("  Ctrl+C mid-stream = stop text+voice (app stays)\n", "dim white"),
        ("  Ctrl+C at prompt  = exit\n",                        "dim white"),
        ("  /help for all commands",                            "dim white"),
    ), border_style="cyan", expand=False))
    console.print()


# ══════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════

def main():
    banner()

    if not check_ollama():
        sys.exit(1)

    voice = VoiceEngine()

    memories  = load_memory()
    now_str   = datetime.datetime.now().strftime("%A %d %B %Y, %H:%M:%S")
    mem_block = build_memory_block(memories)

    history: list = [{
        "role"   : "system",
        "content": SYSTEM_PROMPT
                   + f"\n\nCurrent datetime: {now_str}"
                   + mem_block,
    }]

    CONFIG["web_enabled"] = WEB_AVAILABLE
    STATE.at_prompt = True

    console.print("[jarvis]JARVIS:[/jarvis] Online. What do you need?\n")

    while True:

        # ── Get user input ─────────────────────────────────────────
        STATE.at_prompt = True
        try:
            if CONFIG.get("voice_input") and voice.ready:
                user_text = voice.listen()
                if not user_text:
                    continue
                console.print(f"[user]YOU ▸[/user] {user_text}")
            else:
                user_text = Prompt.ask("[user]YOU ▸[/user]")

        except KeyboardInterrupt:
            console.print("\n[jarvis]JARVIS: Catch you later.[/jarvis]")
            break
        except EOFError:
            console.print("\n[jarvis]JARVIS: Catch you later.[/jarvis]")
            break

        STATE.at_prompt = False
        user_text = user_text.strip()
        if not user_text:
            continue

        # ── Slash commands ─────────────────────────────────────────
        if user_text.startswith("/"):
            handle_slash(user_text, history, voice)
            continue

        # ── Check for remember triggers ────────────────────────────
        memories = load_memory()
        saved    = check_remember(user_text, memories)
        if saved:
            console.print(f"[ok]  Remembered: {saved}[/ok]")
            mem_block = build_memory_block(load_memory())
            history[0]["content"] = (
                SYSTEM_PROMPT
                + f"\n\nCurrent datetime: {now_str}"
                + mem_block
            )

        # ── Smart web search decision ──────────────────────────────
        final_input = user_text
        web_used    = False

        if CONFIG.get("web_enabled") and WEB_AVAILABLE:
            console.print("[web]  🔍 Checking if web search needed…[/web]")
            if should_use_web(user_text):
                console.print("[web]  🌐 Searching the web…[/web]")
                web_data = web_search(user_text)
                if web_data:
                    web_used    = True
                    final_input = (
                        f"User asked: {user_text}\n\n"
                        f"{web_data}\n\n"
                        f"Today's date is {datetime.datetime.now().strftime('%Y-%m-%d')}. "
                        "The search results above are CURRENT. "
                        "Use them directly — mention specific titles and details. "
                        "Do NOT fall back to old knowledge if the results have the answer."
                    )
                else:
                    console.print("[info]  Web returned nothing; using model knowledge.[/info]")

        # ── Add to history ─────────────────────────────────────────
        history.append({"role": "user", "content": final_input})

        if len(history) > CONFIG["max_history"] + 1:
            history = history[:1] + history[-CONFIG["max_history"]:]

        # ── AI → action loop ───────────────────────────────────────
        for _ in range(6):
            ai_text = get_ai_response(history, voice)
            if not ai_text:
                break

            actions = parse_actions(ai_text)
            history.append({"role": "assistant", "content": ai_text})

            if not actions:
                break

            feedback = execute_actions(actions)
            if not feedback:
                break

            console.print("\n[info]Feeding results back to JARVIS…[/info]")
            history.append({
                "role"   : "user",
                "content": "[System feedback]\n" + "\n".join(feedback),
            })

        console.print()


if __name__ == "__main__":
    main()
