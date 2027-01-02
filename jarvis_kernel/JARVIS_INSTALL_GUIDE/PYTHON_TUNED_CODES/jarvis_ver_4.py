#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║                         J.A.R.V.I.S                             ║
║          Just A Rather Very Intelligent System                   ║
║          Powered by Ollama (any model)                           ║
╚══════════════════════════════════════════════════════════════════╝

Install dependencies:
  pip install ollama rich SpeechRecognition edge-tts pyaudio duckduckgo-search
  sudo apt install mpg123 portaudio19-dev
"""
_streaming = False
_current_voice = None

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

# Web search — optional, graceful fallback
WEB_AVAILABLE = False
try:
    from ddgs import DDGS
    WEB_AVAILABLE = True
except ImportError:
    pass

# Voice — optional
VOICE_AVAILABLE = False
try:
    import speech_recognition as sr
    import edge_tts
    VOICE_AVAILABLE = True
except ImportError:
    pass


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
    "web_results"   : 4,       # max DuckDuckGo results to fetch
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
  - If user says delete file A and B -> delete ONLY A and B. Not C.
  - If unsure whether to include something -> DO NOT include it. Ask first.

━━ CRITICAL — NO TALKING FOR CMD TASKS ━━
  - When executing commands: emit CMD: lines ONLY. Zero explanation before.
  - After execution results come back, one SHORT line is ok.
  - Save explanations for information questions only.

━━ WEB SEARCH ━━
  - When real-time web data is injected, it starts with [WEB SEARCH RESULTS].
  - Begin your answer with: 🌐 Based on latest information:
  - Synthesize web results with your own knowledge naturally.
  - Do NOT just dump the raw results. Give a clean, human answer.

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
#  WEB SEARCH
# ══════════════════════════════════════════════════════════════════

def web_search(query: str) -> str:
    """
    Search DuckDuckGo and return formatted results.
    Returns empty string on failure.
    """
    if not WEB_AVAILABLE:
        return ""
    try:
        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=CONFIG["web_results"]):
                title   = r.get("title",   "")
                snippet = r.get("body",    "")
                link    = r.get("href",    "")
                results.append(f"• {title}\n  {snippet}\n  {link}")
        if not results:
            return ""
        return "[WEB SEARCH RESULTS]\n" + "\n\n".join(results)
    except Exception as e:
        console.print(f"[warn]Web search failed: {e}[/warn]")
        return ""


def should_use_web(user_text: str) -> bool:
    """
    Ask the model itself whether this query needs real-time web data.
    Model must respond only YES or NO — no keyword guessing.
    """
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
                    "- Latest releases, recent events\n"
                    "- Who won, what happened today/this week\n\n"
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
#  VOICE ENGINE  —  edge-tts neural  +  sentence-pipeline TTS
#
#  SIMULTANEOUS mode:
#    Tokens stream to the screen word by word.
#    At the same time, completed sentences are queued and spoken
#    by a dedicated TTS worker thread — text and voice overlap
#    naturally, just like a human speaking while you read.
# ══════════════════════════════════════════════════════════════════

class VoiceEngine:
    # Neural voice options:
    # Female: en-US-JennyNeural, en-US-AriaNeural, en-GB-SoniaNeural
    # Male  : en-US-GuyNeural,   en-US-EricNeural, en-GB-RyanNeural
    VOICE = "en-US-JennyNeural"
    RATE  = "+8%"
    PITCH = "+0Hz"

    # Sentence boundary characters — when we see these we flush the TTS queue
    _SENT_END = re.compile(r'(?<=[.!?])\s+')

    def __init__(self):
        self._ready      = False
        self._play_proc  = None
        self._tts_queue  = queue.Queue()   # sentences waiting to be spoken
        self._tts_worker = None            # background thread
        self._speaking   = False
        if not VOICE_AVAILABLE:
            return
        try:
            self.rec = sr.Recognizer()
            self.rec.energy_threshold        = 300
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

    # ── strip markdown before speaking ───────────────────────────
    def _clean(self, text: str) -> str:
        text = re.sub(r"CMD:.*",         "Running a command.", text)
        text = re.sub(r"FILE_READ:.*",   "Reading a file.",    text)
        text = re.sub(r"FILE_WRITE:.*",  "Writing to a file.", text)
        text = re.sub(r"```.*?```",      "",   text, flags=re.DOTALL)
        text = re.sub(r"`[^`]+`",        "",   text)
        text = re.sub(r"\[WEB SEARCH RESULTS\].*", "", text, flags=re.DOTALL)
        text = re.sub(r"[#*_>~\|]",      "",   text)
        text = re.sub(r"\[.*?\]\(.*?\)", "",   text)
        text = re.sub(r"🌐",             "",   text)
        text = re.sub(r"\s{2,}",         " ",  text)
        return text.strip()

    # ── synthesize one sentence to mp3 and play it ───────────────
    def _play_sentence(self, sentence: str):
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                tmp = f.name

            async def _synth():
                communicate = edge_tts.Communicate(
                    sentence, self.VOICE,
                    rate=self.RATE, pitch=self.PITCH,
                )
                await communicate.save(tmp)

            asyncio.run(_synth())

            self._play_proc = subprocess.Popen(
                ["mpg123", "-q", tmp],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._play_proc.wait()
        except FileNotFoundError:
            console.print(
                "[warn]mpg123 not found: sudo apt install mpg123[/warn]"
            )
        except Exception:
            pass
        finally:
            self._play_proc = None
            if tmp:
                try: os.unlink(tmp)
                except: pass

    # ── TTS worker — consumes sentence queue continuously ────────
    def _tts_worker_fn(self):
        while True:
            sentence = self._tts_queue.get()
            if sentence is None:          # poison pill — stop worker
                self._tts_queue.task_done()
                break
            self._speaking = True
            try:
                self._play_sentence(sentence)
            finally:
                self._speaking = False
                self._tts_queue.task_done()

    # ── start the background TTS worker ──────────────────────────
    def start_stream(self):
        """Call before streaming begins to warm up TTS pipeline."""
        if not self._ready or not CONFIG["voice_enabled"]:
            return
        self._tts_worker = threading.Thread(
            target=self._tts_worker_fn, daemon=True
        )
        self._tts_worker.start()

    # ── feed a completed sentence into the TTS queue ─────────────
    def enqueue(self, sentence: str):
        """Called with each completed sentence during streaming."""
        if not self._ready or not CONFIG["voice_enabled"]:
            return
        clean = self._clean(sentence).strip()
        if len(clean) > 3:               # skip trivially short fragments
            self._tts_queue.put(clean)

    # ── signal end of stream, wait for all audio to finish ───────
    def finish_stream(self):
        """Call after streaming ends — waits for all queued sentences."""
        if not self._ready or not CONFIG["voice_enabled"]:
            return
        if self._tts_worker and self._tts_worker.is_alive():
            self._tts_queue.put(None)    # poison pill
            try:
                self._tts_worker.join()
            except KeyboardInterrupt:
                self.stop()

    # ── kill any in-progress audio + drain queue ─────────────────
    def stop(self):
        # kill current playback
        if self._play_proc and self._play_proc.poll() is None:
            self._play_proc.terminate()
            self._play_proc = None
        # drain the sentence queue
        while not self._tts_queue.empty():
            try: self._tts_queue.get_nowait()
            except: break
        # send poison pill so worker exits cleanly
        self._tts_queue.put(None)

    # ── simple one-shot speak (for non-streaming calls) ──────────
    def speak_once(self, text: str):
        """Speak a single block of text — used for non-streamed replies."""
        if not self._ready or not CONFIG["voice_enabled"]:
            return
        clean = self._clean(text).strip()
        if not clean:
            return
        t = threading.Thread(
            target=self._play_sentence, args=(clean,), daemon=True
        )
        t.start()
        try:
            t.join()
        except KeyboardInterrupt:
            self.stop()
            console.print("\n[info]  Voice stopped.[/info]")

    # ── microphone → text ─────────────────────────────────────────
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
#  STREAMING  —  text + voice simultaneously
#
#  How it works:
#    1. Tokens arrive from Ollama one by one
#    2. Each token is printed to screen immediately
#    3. Tokens are also accumulated into a sentence buffer
#    4. When a sentence boundary (. ! ?) is detected, the sentence
#       is enqueued for TTS
#    5. TTS worker synthesizes and plays each sentence in the
#       background — so voice starts ~1 sentence behind the text
#    6. After all tokens arrive, remaining buffer is flushed
#    7. We wait for all audio to finish before returning
#
#  Result: text streams on screen AND voice speaks at the same time.
# ══════════════════════════════════════════════════════════════════

_streaming = False

def stream_response(messages: list, voice: VoiceEngine) -> str:
    global _streaming
    full        = []
    buf         = []    # accumulates tokens for current sentence
    interrupted = False

    console.print()
    console.print("[jarvis]JARVIS ▸[/jarvis] ", end="")
    _streaming = True

    # Start TTS pipeline BEFORE streaming so worker is ready
    voice.start_stream()

    def _flush_buf():
        """Send buffered sentence to TTS queue."""
        sentence = "".join(buf).strip()
        if sentence:
            voice.enqueue(sentence)
        buf.clear()

    try:
        stream = ollama_client.chat(
            model=CONFIG["model"],
            messages=messages,
            stream=True,
        )
        for chunk in stream:
            token = chunk.get("message", {}).get("content", "")
            if not token:
                continue

            # Print to screen immediately
            print(token, end="", flush=True)
            full.append(token)
            buf.append(token)

            # Check if we crossed a sentence boundary in this token
            # Flush on . ! ? followed by space or newline
            combined = "".join(buf)
            if re.search(r'[.!?][\s\n]', combined) or \
               combined.endswith('\n'):
                _flush_buf()

    except KeyboardInterrupt:
        interrupted = True
        voice.stop()
        print()
        console.print("\n[info]  Stopped.[/info]")
    except Exception as e:
        voice.stop()
        console.print(f"\n[danger]Stream error: {e}[/danger]")
    finally:
        _streaming = False
        print()

    full_text = "".join(full)

    if not interrupted:
        # Flush any remaining sentence fragment
        _flush_buf()
        # Wait for all queued TTS sentences to finish playing
        voice.finish_stream()
    else:
        voice.stop()

    return full_text


def blocking_response(messages: list, voice: VoiceEngine) -> str:
    global _streaming
    _streaming = True
    text = ""
    try:
        with console.status(
            "[jarvis]JARVIS is thinking…[/jarvis]", spinner="dots"
        ):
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
        _streaming = False

    if text:
        voice.speak_once(text)

    return text


def get_ai_response(messages: list, voice: VoiceEngine) -> str:
    if CONFIG["stream_output"]:
        return stream_response(messages, voice)
    return blocking_response(messages, voice)


# ══════════════════════════════════════════════════════════════════
#  SIGNAL HANDLER
# ══════════════════════════════════════════════════════════════════

def _sigint(sig, frame):
    if _streaming:
        raise KeyboardInterrupt
    else:
        console.print("\n[jarvis]JARVIS: Catch you later.[/jarvis]")
        sys.exit(0)

signal.signal(signal.SIGINT, _sigint)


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
        if not p.exists():      return False, f"Not found: {p}"
        if p.stat().st_size > 2_000_000: return False, "File >2 MB."
        return True, p.read_text(errors="replace")
    except PermissionError:     return False, f"Permission denied: {path}"
    except Exception as e:      return False, str(e)


def write_file(path: str, content: str) -> tuple:
    try:
        p = Path(path).expanduser().resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return True, f"Written {len(content)} bytes -> {p}"
    except PermissionError:     return False, f"Permission denied: {path}"
    except Exception as e:      return False, str(e)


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
                                        title="stdout",
                                        border_style="dim white"))
                    msg += f"\nSTDOUT:\n{out.strip()[:2000]}"
                if err.strip():
                    console.print(Panel(err.strip()[:1000],
                                        title="stderr",
                                        border_style="yellow"))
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
        web_status = "ON  (duckduckgo-search)" if WEB_AVAILABLE \
                     else "OFF (pip install duckduckgo-search)"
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
            "[yellow]/model <n>[/yellow]      Switch Ollama model\n"
            "[yellow]/stream[/yellow]            Toggle streaming mode\n"
            "[yellow]/run <cmd>[/yellow]         Run a shell command\n"
            "[yellow]/read <path>[/yellow]       Read a file\n"
            "[yellow]/save [path][/yellow]       Save session to JSON\n"
            f"\n[dim]Web search : {web_status}\n"
            "Ctrl+C mid-stream  = stop text + voice\n"
            "Ctrl+C mid-voice   = stop audio\n"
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
            console.print(Panel(lines, title="JARVIS Memory",
                                border_style="cyan"))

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
            num = Prompt.ask(
                "[bold magenta]Delete which number? (0 = all)[/bold magenta]"
            )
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
            console.print(
                f"[ok]Voice input "
                f"{'ON' if CONFIG['voice_input'] else 'OFF'}[/ok]"
            )

    elif cmd == "/voiceout":
        if not voice.ready:
            console.print("[warn]Voice unavailable.[/warn]")
        else:
            CONFIG["voice_enabled"] = not CONFIG["voice_enabled"]
            console.print(
                f"[ok]Voice output "
                f"{'ON' if CONFIG['voice_enabled'] else 'OFF'}[/ok]"
            )

    elif cmd == "/web":
        if not WEB_AVAILABLE:
            console.print(
                "[warn]Web search unavailable.\n"
                "pip install duckduckgo-search[/warn]"
            )
        else:
            CONFIG["web_enabled"] = not CONFIG.get("web_enabled", True)
            console.print(
                f"[ok]Web search "
                f"{'ON' if CONFIG['web_enabled'] else 'OFF'}[/ok]"
            )

    elif cmd == "/model":
        if arg:
            CONFIG["model"] = arg.strip()
            console.print(f"[ok]Model -> {CONFIG['model']}[/ok]")
        else:
            console.print(f"[info]Current model: {CONFIG['model']}[/info]")

    elif cmd == "/stream":
        CONFIG["stream_output"] = not CONFIG["stream_output"]
        console.print(
            f"[ok]Streaming "
            f"{'ON' if CONFIG['stream_output'] else 'OFF'}[/ok]"
        )

    elif cmd == "/run":
        if not arg:
            console.print("[warn]Usage: /run <command>[/warn]")
        elif confirm_action(f"SHELL: {arg}", "", is_dangerous(arg)):
            rc, out, err = run_cmd(arg)
            if out: console.print(Panel(out.strip(), title=f"stdout [{rc}]"))
            if err: console.print(Panel(err.strip(), title="stderr",
                                        border_style="yellow"))

    elif cmd == "/read":
        if not arg:
            console.print("[warn]Usage: /read <path>[/warn]")
        else:
            ok, content = read_file(arg)
            if ok: console.print(Panel(content[:3000], title=arg))
            else:  console.print(f"[danger]{content}[/danger]")

    elif cmd == "/save":
        path = arg or \
               f"jarvis_{datetime.datetime.now():%Y%m%d_%H%M%S}.json"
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
        f"{len(memories)} memor"
        f"{'y' if len(memories) == 1 else 'ies'} loaded"
    )
    voice_line = (
        "Available  (edge-tts neural + simultaneous)" if VOICE_AVAILABLE
        else "Not installed  —  pip install SpeechRecognition edge-tts pyaudio"
    )
    web_line = (
        "Available  (DuckDuckGo auto-search)" if WEB_AVAILABLE
        else "Not installed  —  pip install duckduckgo-search"
    )
    console.print(Panel(Text.assemble(
        ("  J.A.R.V.I.S\n",                           "bold cyan"),
        ("  Just A Rather Very Intelligent System\n", "dim white"),
        (f"\n  Model  : {CONFIG['model']}\n",         "green"),
        (f"  Date   : {now}\n",                       "green"),
        (f"  Memory : {mem_line}\n",                  "green"),
        (f"  Voice  : {voice_line}\n",
         "green" if VOICE_AVAILABLE else "yellow"),
        (f"  Web    : {web_line}\n",
         "green" if WEB_AVAILABLE else "yellow"),
        ("\n  Text streams + voice speaks simultaneously\n", "dim white"),
        ("  Ctrl+C mid-stream = stop text + voice\n",        "dim white"),
        ("  Ctrl+C mid-voice  = stop audio only\n",          "dim white"),
        ("  Ctrl+C at prompt  = exit\n",                     "dim white"),
        ("  /help for all commands",                         "dim white"),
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

    # Load memory
    memories  = load_memory()
    now_str   = datetime.datetime.now().strftime("%A %d %B %Y, %H:%M:%S")
    mem_block = build_memory_block(memories)

    history: list = [{
        "role"   : "system",
        "content": SYSTEM_PROMPT
                   + f"\n\nCurrent datetime: {now_str}"
                   + mem_block,
    }]

    # Web search enabled by default if package is available
    CONFIG["web_enabled"] = WEB_AVAILABLE

    console.print("[jarvis]JARVIS:[/jarvis] Online. What do you need?\n")

    while True:

        # ── Get user input ─────────────────────────────────────────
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
                        "Use both your knowledge and this real-time data "
                        "to give the best, most accurate answer."
                    )
                else:
                    console.print("[info]  Web search returned nothing, "
                                  "using model knowledge.[/info]")

        # ── Add to history ─────────────────────────────────────────
        history.append({"role": "user", "content": final_input})

        # Trim to keep context lean
        if len(history) > CONFIG["max_history"] + 1:
            history = history[:1] + history[-CONFIG["max_history"]:]

        # ── AI -> action loop ──────────────────────────────────────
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