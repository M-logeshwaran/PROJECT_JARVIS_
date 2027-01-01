#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════╗
║                        J.A.R.V.I.S  v12.0                             ║
║         Just A Rather Very Intelligent System                         ║
║         Powered by Ollama — Brain-First Intelligence Edition          ║
╠══════════════════════════════════════════════════════════════════════╣
║  v9.1 Base (all features preserved):                                  ║
║  • MODE SYSTEM       — normal (fast) | agent (planner enabled)        ║
║  • compile() VALIDATE— instant syntax check, no subprocess            ║
║  • ERROR MEMORY      — search past fixes on-demand                    ║
║  • SHA-256 HASHES    — stronger file change detection                 ║
║  • PURE RULE CONF.   — rule-based confidence                          ║
║  • 1-RETRY ONLY      — fix once then ask user, no recursive loops     ║
║  • /voicein /voiceout— separate voice input/output toggles            ║
║  • LAST CONTEXT      — remembers last cmd/file/error                  ║
╠══════════════════════════════════════════════════════════════════════╣
║  v10 Upgrades (UX Intelligence):                                      ║
║  • SMART PROGRESS    — delayed animation (0.35s), no flicker          ║
║  • CONTEXT MESSAGES  — Thinking/Executing/Reading/Writing/etc.        ║
║  • THINKING GAP      — immediate "Thinking…" before AI responds       ║
║  • STAGE TRACKER     — [1/3] step indicators for multi-action tasks   ║
║  • SINGLE ANIM RULE  — global lock, no overlapping spinners           ║
║  • LIVE STREAMING    — real-time output, no silent freeze             ║
║  • INTERRUPT AWARE   — clean Ctrl+C feedback at every stage           ║
║  • ERROR TRANSITION  — "Something went wrong… fixing…" flow           ║
║  • VOICE SYNC        — Listening… / Speaking… visual states           ║
║  • RETRY FEEDBACK    — "Attempt 1 failed… retrying…" messages         ║
║  • FILE OP FEEDBACK  — Opening/Writing/Saving messages                ║
║  • CMD PRE-ANNOUNCE  — "About to run: X" before execution             ║
║  • ADVANCED DETECTOR — deep task-type NLP for status messages         ║
║  • CONTEXT MEMORY    — rolling action history, task-type tracking     ║
║  • ERROR REUSE       — auto-suggestion from past fix database         ║
║  • STEP PLANNER FIX  — planner injects steps into AI system hint      ║
║  • DIAGRAM RENDERER  — rich visual flowcharts & architecture diagrams ║
║  • FLOWCHART MODE    — auto-detects diagram intent, injects hint      ║
║  • STRUCTURED RESP.  — every response organised with clear sections   ║
║  • OLLAMA COMPAT FIX — handles both old+new ollama-python API         ║
╠══════════════════════════════════════════════════════════════════════╣
║  v10.2 Upgrades:                                                      ║
║  • SMART CMD FAILURE — 5-type error classifier (cmd/dep/perm/         ║
║                        runtime/unknown) with targeted auto-fix        ║
║  • STATE MACHINE     — RUNNING→FAILED→FIXING→RETRYING→DONE display   ║
║  • EDIT BEFORE RUN   — press 'e' at any approval prompt to edit cmd   ║
║  • WEB SEARCH v2     — triggers on "search web/online", "look up",    ║
║                        "google it", "find online" and more phrases    ║
╠══════════════════════════════════════════════════════════════════════╣
║  v11.0 Upgrades:                                                      ║
║  • VOICE WINDOW      — Tkinter dark UI with live waveform sync        ║
║  • CREATOR MODE      — /creator: execute freely with approval gate    ║
║  • INPUT ANIMATION   — dramatic flash animation after user input      ║
║  • BRAIN-FIRST FLOW  — Intent→Knowledge/Local/Live/Search pipeline    ║
║  • LIVE MODE         — Multi-source: RSS+NewsAPI+DDGS, normalized     ║
║  • SMART DEDUP       — Age filter, source dedup, freshness ranking    ║
║  • MEMORY-FIRST      — Reuses cached live data from recent turns      ║
║  • LLM SYNTHESIS     — AI summarises merged multi-source results      ║
╚══════════════════════════════════════════════════════════════════════╝

Install:
  pip install ollama rich SpeechRecognition edge-tts pyaudio ddgs feedparser requests
  sudo apt install mpg123 portaudio19-dev
  # Optional for NewsAPI live mode: set env NEWSAPI_KEY=your_key
"""

# ── Standard Library ──────────────────────────────────────────────────
import os, re, sys, json, signal, subprocess, textwrap, hashlib
import datetime, threading, tempfile, asyncio, queue, time, select, readline
from pathlib import Path
from typing  import Optional

# ── Third-Party ───────────────────────────────────────────────────────
try:
    from rich.console import Console
    from rich.panel   import Panel
    from rich.text    import Text
    from rich.prompt  import Prompt
    from rich.theme   import Theme
    from rich.live    import Live
except ImportError:
    print("Run: pip install rich"); sys.exit(1)

try:
    import ollama as ollama_client
except ImportError:
    print("Run: pip install ollama"); sys.exit(1)

WEB_AVAILABLE = False
try:
    from ddgs import DDGS; WEB_AVAILABLE = True
except ImportError:
    try: from duckduckgo_search import DDGS; WEB_AVAILABLE = True
    except ImportError: pass

VOICE_AVAILABLE = False
try:
    import os as _os, ctypes as _ctypes
    # Suppress ALSA/JACK error messages at the C library level
    try:
        _asound = _ctypes.cdll.LoadLibrary("libasound.so.2")
        _asound.snd_lib_error_set_handler(
            _ctypes.CFUNCTYPE(_ctypes.c_void_p, _ctypes.c_char_p, _ctypes.c_int,
                              _ctypes.c_char_p, _ctypes.c_int, _ctypes.c_char_p)(
                lambda *_: None)
        )
    except Exception:
        pass
    # Also redirect stderr during import to swallow any remaining init noise
    _devnull = _os.open(_os.devnull, _os.O_WRONLY)
    _old_stderr = _os.dup(2)
    _os.dup2(_devnull, 2)
    try:
        import speech_recognition as sr, edge_tts; VOICE_AVAILABLE = True
    finally:
        _os.dup2(_old_stderr, 2)
        _os.close(_devnull)
        _os.close(_old_stderr)
except ImportError: pass

import itertools

# ── Optional: Tkinter for voice window ───────────────────────────────
TKINTER_AVAILABLE = False
try:
    import tkinter as _tk_test; TKINTER_AVAILABLE = True
    del _tk_test
except ImportError: pass

# ── Optional: feedparser for Google News RSS ─────────────────────────
RSS_AVAILABLE = False
try:
    import feedparser; RSS_AVAILABLE = True
except ImportError: pass

# ── Optional: requests for NewsAPI ───────────────────────────────────
REQUESTS_AVAILABLE = False
try:
    import requests as _req; REQUESTS_AVAILABLE = True
except ImportError: pass


# ══════════════════════════════════════════════════════════════════════
#  CONFIG & STATE
# ══════════════════════════════════════════════════════════════════════

CONFIG = {
    "chat_model"   : "llama3.1",
    "coder_model"  : "qwen2.5-coder:7b",
    "voice_enabled": False,
    "voice_input"  : False,
    "mic_timeout"  : 8,
    "mic_phrase"   : 15,
    "max_history"  : 40,
    "stream_output": True,
    "web_results"  : 8,
    "web_timelimit": "m",
    "max_retries"  : 2,       # run once + fix once = max 2 total attempts
    "dangerous"    : [r"\brm\s+-rf\b", r"\bdd\b", r"\bmkfs\b",
                      r"\bsudo\s+rm\b", r"\bshutdown\b", r"\breboot\b",
                      r"\bpkill\b", r"\bkillall\b"],
}

class _State:
    streaming  : bool = False
    voice_busy : bool = False
    interrupt  : bool = False
    at_prompt  : bool = True
    cmd_running: bool = False   # True while any shell subprocess is running

STATE = _State()

# ── Global mode: "normal" = fast & safe | "agent" = planner enabled ──
MODE = "normal"   # switched by /mode command

# ── Creator mode: Jarvis executes freely with a single approval gate ─
CREATOR_MODE = False   # toggled by /creator command

# ── Live search flags ─────────────────────────────────────────────────
LIVE_MODE      = False            # set True when query needs fresh data
SOURCE_USED: list = []            # tracks which sources were used
_LIVE_CACHE: dict = {}            # cache: query → (results, timestamp)

# ── Enhanced context memory — rolling action history ─────────────────
LAST: dict = {
    "cmd"        : "",   # last shell command executed
    "file"       : "",   # last file written or read
    "error"      : "",   # last error message seen
    "task_type"  : "",   # detected task type for this turn
    "action"     : "",   # human-readable last action summary
    "history"    : [],   # rolling list of last 10 action summaries
}

def _record_action(summary: str, task_type: str = ""):
    """Record an action to rolling history."""
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    LAST["history"].append({"ts": ts, "summary": summary, "type": task_type})
    LAST["history"] = LAST["history"][-10:]   # keep last 10
    LAST["action"]  = summary

HOME      = Path.home()
DL_DIR    = HOME / "Downloads"
MEM_FILE  = HOME / ".jarvis_memory.json"
SESS_FILE = HOME / ".jarvis_session.json"
EXEC_FILE = HOME / ".jarvis_exec.json"
HASH_FILE = HOME / ".jarvis_hashes.json"
ERR_FILE  = HOME / ".jarvis_errors.json"
CMD_FILE  = HOME / ".jarvis_cmds.json"


# ══════════════════════════════════════════════════════════════════════
#  CONSOLE
# ══════════════════════════════════════════════════════════════════════

console = Console(theme=Theme({
    "jarvis" : "bold cyan",   "user"    : "bold green",
    "cmd"    : "bold yellow", "danger"  : "bold red",
    "ok"     : "bold green",  "info"    : "dim white",
    "warn"   : "bold orange3","intent"  : "bold magenta",
    "retry"  : "bold yellow", "learn"   : "bold magenta",
    "file_op": "bold cyan",   "live_out": "bright_white",
    "stage"  : "bold bright_cyan",
    "status" : "bold white",
}), highlight=False)


# ══════════════════════════════════════════════════════════════════════
#  SIGNAL HANDLER
# ══════════════════════════════════════════════════════════════════════

def _sigint(sig, frame):
    if STATE.streaming or STATE.voice_busy or STATE.cmd_running:
        STATE.interrupt = True
        # Clear any running animation cleanly
        sys.stdout.write("\r" + " " * 72 + "\r")
        sys.stdout.flush()
        console.print("\n[warn]  ⚡ Interrupted.[/warn]")
    else:
        console.print("\n[jarvis]JARVIS: Catch you later.[/jarvis]"); sys.exit(0)

signal.signal(signal.SIGINT, _sigint)


# ══════════════════════════════════════════════════════════════════════
#  SMART PROGRESS  (v10 — replaces ProgressBar)
# ══════════════════════════════════════════════════════════════════════

# Global animation lock — enforces single-animation-at-a-time rule
_ANIM_LOCK    = threading.Lock()
_ANIM_RUNNING = threading.Event()

# Context-aware status messages mapped to task types
STATUS_MSGS: dict = {
    "ai"         : "Thinking",
    "thinking"   : "Thinking",
    "cmd"        : "Executing command",
    "executing"  : "Executing command",
    "file_read"  : "Reading file",
    "file_write" : "Writing file",
    "file_save"  : "Saving changes",
    "file_open"  : "Opening file",
    "planning"   : "Planning steps",
    "search"     : "Searching the web",
    "fixing"     : "Fixing error",
    "retrying"   : "Retrying",
    "installing" : "Installing",
    "patching"   : "Applying patch",
    "rewriting"  : "Rewriting code",
    "validating" : "Validating",
    "listening"  : "Listening",
    "speaking"   : "Speaking",
    "analyzing"  : "Analyzing",
    "processing" : "Processing",
    "almost"     : "Almost done",
    "building"   : "Building",
    "compiling"  : "Compiling",
    "downloading": "Downloading",
    "probing"    : "Scanning system",
    "diagram"    : "Drawing diagram",
    "explaining" : "Explaining topic",
    "default"    : "Working",
}

# Smooth braille spinner frames
_SPIN_FRAMES = [
    "⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏",
]

# Bouncing bar for longer tasks (>~2s)
_BAR_FRAMES = [
    " [●·········] "," [·●········] "," [··●·······] "," [···●······] ",
    " [····●·····] "," [·····●····] "," [······●···] "," [·······●··] ",
    " [········●·] "," [·········●] "," [········●·] "," [·······●··] ",
    " [······●···] "," [·····●····] "," [····●·····] "," [···●······] ",
    " [··●·······] "," [·●········] ",
]

# Pulse frames for "almost done"
_PULSE_FRAMES = [
    "▰▱▱▱▱▱▱▱","▰▰▱▱▱▱▱▱","▰▰▰▱▱▱▱▱","▰▰▰▰▱▱▱▱",
    "▰▰▰▰▰▱▱▱","▰▰▰▰▰▰▱▱","▰▰▰▰▰▰▰▱","▰▰▰▰▰▰▰▰",
    "▱▰▰▰▰▰▰▰","▱▱▰▰▰▰▰▰","▱▱▱▰▰▰▰▰","▱▱▱▱▰▰▰▰",
    "▱▱▱▱▱▰▰▰","▱▱▱▱▱▱▰▰","▱▱▱▱▱▱▱▰","▱▱▱▱▱▱▱▱",
]


class SmartProgress:
    """
    Smart, context-aware progress indicator for JARVIS v10.

    Design rules implemented:
    ✅  Delayed start — default 0.35s. Fast tasks show nothing (no flicker).
    ✅  Context-aware messages — Thinking / Executing / Reading / Writing etc.
    ✅  Single-animation lock — only ONE spinner on screen at a time.
    ✅  Phase progression — braille spinner → bouncing bar for long tasks.
    ✅  Interrupt-aware — stops instantly on Ctrl+C, cleans line.
    ✅  Updatable message — call .update("new msg") mid-task.
    ✅  Never abrupt stop — always clears the line on exit.
    """

    def __init__(self, task_type: str = "default", msg: str = "",
                 delay: float = 0.35):
        base        = STATUS_MSGS.get(task_type, STATUS_MSGS["default"])
        self.msg    = msg or base
        self.delay  = delay
        self._stop  = threading.Event()
        self._t     = None
        self._shown = False
        self._lock_held = False

    def __enter__(self):
        self._stop.clear()
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()
        return self

    def __exit__(self, *_):
        self._stop.set()
        if self._t:
            self._t.join(timeout=1.5)
        if self._shown:
            sys.stdout.write("\r" + " " * 72 + "\r")
            sys.stdout.flush()
        if self._lock_held:
            try:
                _ANIM_LOCK.release()
                _ANIM_RUNNING.clear()
            except RuntimeError:
                pass
            self._lock_held = False

    def update(self, msg: str):
        """Update the displayed message mid-task (thread-safe)."""
        self.msg = msg

    def _run(self):
        # ── Delay phase — show nothing for fast tasks ──────────────────
        start = time.time()
        while time.time() - start < self.delay:
            if self._stop.is_set():
                return   # task finished before delay → show nothing ✅
            time.sleep(0.02)

        # ── Acquire global animation lock ──────────────────────────────
        # Try up to ~200ms; if still blocked, give up gracefully
        for _ in range(10):
            if _ANIM_LOCK.acquire(blocking=False):
                self._lock_held = True
                break
            time.sleep(0.02)
        else:
            return   # another animation holds the lock → stay quiet ✅

        self._shown = True
        _ANIM_RUNNING.set()

        tick        = 0
        phase_ticks = 25   # switch to bouncing bar after ~2s

        try:
            for spin_f in itertools.cycle(_SPIN_FRAMES):
                if self._stop.is_set(): break
                if STATE.interrupt:    break

                if tick < phase_ticks:
                    # Phase 1: braille spinner
                    line = f"\r  {spin_f}  {self.msg}…"
                elif self.msg.lower().startswith("almost"):
                    # Pulse bar for "almost done"
                    pulse = _PULSE_FRAMES[tick % len(_PULSE_FRAMES)]
                    line  = f"\r  {pulse}  {self.msg}…"
                else:
                    # Phase 2: bouncing bar
                    bar  = _BAR_FRAMES[tick % len(_BAR_FRAMES)]
                    line = f"\r{bar}  {self.msg}…"

                sys.stdout.write(line)
                sys.stdout.flush()
                tick += 1
                time.sleep(0.08)
        finally:
            pass   # cleanup handled in __exit__


# ── Backwards-compatible alias (used throughout codebase) ─────────────
class ProgressBar(SmartProgress):
    """Legacy alias → SmartProgress with task_type='default'."""
    def __init__(self, msg: str = "Working"):
        task_map = {
            "Planning"       : "planning",
            "Searching"      : "search",
            "Surgical patch" : "patching",
            "Rewriting code" : "rewriting",
            "Finding fix"    : "fixing",
        }
        detected = "default"
        for key, ttype in task_map.items():
            if key.lower() in msg.lower():
                detected = ttype; break
        super().__init__(task_type=detected, msg=msg)


# ══════════════════════════════════════════════════════════════════════
#  THINKING GAP  —  immediate "Thinking…" before AI response
# ══════════════════════════════════════════════════════════════════════

_THINKING_ACTIVE = threading.Event()
_THINKING_LOCK   = threading.Lock()


def show_thinking_gap(task_type: str = "thinking"):
    """
    Show a thinking indicator IMMEDIATELY (no delay) after the user submits.
    Prevents dead silence when the model is slow to start.
    Rule: only shown once; cleared when streaming starts.
    Always fires — no suppression.
    """
    msg = STATUS_MSGS.get(task_type, "Thinking")
    _THINKING_ACTIVE.set()
    sys.stdout.write(f"\r  ⠋  {msg}…  ")
    sys.stdout.flush()


def clear_thinking_gap():
    """Clear the thinking indicator (called when tokens start flowing)."""
    with _THINKING_LOCK:
        if _THINKING_ACTIVE.is_set():
            sys.stdout.write("\r" + " " * 60 + "\r")
            sys.stdout.flush()
            _THINKING_ACTIVE.clear()


# ══════════════════════════════════════════════════════════════════════
#  STAGE TRACKER  —  [N/M] step progress for multi-action tasks
# ══════════════════════════════════════════════════════════════════════

class StageTracker:
    """
    Displays [N/M] ▶ Stage: description for multi-step tasks.
    Used in execute_actions when there are 2+ actions.
    """
    def __init__(self, total: int):
        self.total   = total
        self.current = 0

    def step(self, label: str, icon: str = "▶"):
        """Advance to next step and display it."""
        self.current += 1
        if self.total > 1:
            console.print(
                f"[stage]  [{self.current}/{self.total}] {icon} {label}[/stage]"
            )

    def done(self):
        if self.total > 1:
            console.print(
                f"[ok]  [{self.total}/{self.total}] ✅ All steps complete.[/ok]"
            )


# ══════════════════════════════════════════════════════════════════════
#  ADVANCED TASK-TYPE DETECTOR  (v10 — NLP-style, multi-signal)
# ══════════════════════════════════════════════════════════════════════

# Ordered detection patterns — first match wins
_TASK_TYPE_RULES = [
    # Voice states (checked externally, not here — kept for completeness)
    ("listening",   re.compile(r'\b(listen|mic|voice\s+input|speak\s+to)\b', re.I)),
    # Diagram / flowchart
    ("diagram",     re.compile(
        r'\b(flowchart|flow\s+chart|flow\s+diagram|architecture\s+diagram|'
        r'arch\s+diagram|sequence\s+diagram|system\s+diagram|component\s+diagram|'
        r'explain\s+with\s+(?:a\s+)?diagram|draw\s+(?:a\s+)?diagram|'
        r'with\s+(?:a\s+)?(?:flowchart|diagram)|show\s+(?:a\s+)?diagram|'
        r'visuali[sz]e|diagram\s+(?:of|for))\b', re.I)),
    # Installation
    ("installing",  re.compile(r'\b(apt\s+install|pip\s+install|npm\s+install|yarn\s+add|brew\s+install|cargo\s+install)\b', re.I)),
    # Build/compile
    ("building",    re.compile(r'\b(colcon\s+build|cmake|make|gcc|g\+\+|cargo\s+build|npm\s+run\s+build)\b', re.I)),
    # Download
    ("downloading", re.compile(r'\b(wget|curl\s+-[oO]|git\s+clone)\b', re.I)),
    # Error fixing
    ("fixing",      re.compile(r'\b(fix|debug|error|bug|patch|repair|crash|traceback|exception)\b', re.I)),
    # Planning
    ("planning",    re.compile(r'\b(plan|step.by.step|deploy|scaffold|pipeline|workflow|setup\s+and|configure\s+and)\b', re.I)),
    # File reading
    ("file_read",   re.compile(r'\b(read|open|explain|summarize|summarise|analyse|analyze|what.{0,20}(in|inside|contain|about)|show\s+me\s+(the\s+)?content|cat\s+|view\s+(file|the))\b', re.I)),
    # File writing
    ("file_write",  re.compile(r'\b(write|save|create|generate|build).{0,30}\b(file|code|script|program|app|\.py|\.sh|\.js|\.html)\b', re.I)),
    # Web search
    ("search",      re.compile(r'\b(search|latest|current\s+version|news|price|weather|who\s+won|download\s+link|how\s+to\s+(install|use))\b', re.I)),
    # Shell/terminal commands
    ("cmd",         re.compile(r'\b(run|exec|execute|terminal|shell|bash|cmd|command|launch|start|stop|restart)\b', re.I)),
    # Analysis / explanation
    ("analyzing",   re.compile(r'\b(explain|describe|what\s+is|how\s+does|overview|why\s+does|tell\s+me\s+about|what\s+are)\b', re.I)),
    # Code upgrade
    ("rewriting",   re.compile(r'\b(upgrade|refactor|improve|rewrite|optimise|optimize|enhance|clean\s+up)\b', re.I)),
    # Validation
    ("validating",  re.compile(r'\b(validate|check|verify|test|lint|type.check)\b', re.I)),
]


def detect_task_type(text: str) -> str:
    """
    Advanced task-type detection using multi-signal NLP rules.
    Returns a key matching STATUS_MSGS.
    """
    for ttype, pattern in _TASK_TYPE_RULES:
        if pattern.search(text):
            return ttype
    return "ai"   # default: plain AI conversation / thinking


# ══════════════════════════════════════════════════════════════════════
#  SMART INPUT  —  readline-enabled, full cursor editing
# ══════════════════════════════════════════════════════════════════════

def smart_input() -> str:
    """
    Smart input with full readline editing (cursor keys, backspace, Home/End).
    Three modes:
      1. Normal typing   → single Enter submits
      2. Paste mode      → multi-line paste auto-detected via select()
      3. Manual ML mode  → type \"\"\" on first line, finish with END
    """
    readline.set_auto_history(True)

    sys.stdout.write("\033[1;32mYOU ▸\033[0m ")
    sys.stdout.flush()

    try:
        first = sys.stdin.readline()
    except EOFError:
        raise EOFError
    first = first.rstrip("\n")

    # ── Manual multi-line mode ─────────────────────────────────────────
    if first.strip() == '"""':
        console.print('[dim]  ↵ Multi-line mode — type END on its own line to submit.[/dim]')
        lines: list[str] = []
        while True:
            try:
                line = sys.stdin.readline().rstrip("\n")
            except EOFError:
                break
            if line.strip() == "END": break
            lines.append(line)
        return "\n".join(lines).strip()

    # ── Paste-detection mode ───────────────────────────────────────────
    collected = [first]
    while True:
        try:
            ready, _, _ = select.select([sys.stdin], [], [], 0.12)
        except (ValueError, OSError):
            break
        if not ready: break
        try:
            line = sys.stdin.readline()
        except EOFError:
            break
        if not line: break
        collected.append(line.rstrip("\n"))

    result = "\n".join(collected).strip()
    if len(collected) > 1:
        console.print(f"[dim]  ✔ Captured {len(collected)}-line input.[/dim]")
    if result:
        readline.add_history(result.replace("\n", " ")[:500])
    return result


# ══════════════════════════════════════════════════════════════════════
#  INTENT DETECTION
# ══════════════════════════════════════════════════════════════════════

_TERMINAL_RE = re.compile(
    r"\b(execute|exec|run|install|uninstall|remove|purge"
    r"|check|verify|list|show|display)\b.{0,40}\b(version|installed|running|status|"
    r"package|process|file|folder|dir|service|port)\b"
    r"|\b(update|upgrade)\b.{0,40}\b(ubuntu|system|package|apt|pip)\b"
    r"|\b(create|make|mkdir|touch)\b.{0,30}\b(file|folder|dir)\b"
    r"|\b(start|stop|restart|enable|disable)\b.{0,30}\b(service|daemon)\b"
    r"|\b(build|compile|colcon|git\s+(clone|pull|push|commit|status))\b"
    r"|\b(pip\s+(install|list|freeze)|apt\s+(install|remove|update|upgrade))\b"
    r"|\b(cmd|command)\s+(to|for)\b"
    r"|\bwrite\s+(code|script|program)\b",
    re.IGNORECASE,
)

_FILE_READ_RE = re.compile(
    r"\b(summ?ar[iy]z?e?s?|summarise|summarizing|summariz|sumar[iy]|sumaris|"
    r"explain|explane|explaine|expain|"
    r"describe|overview|analyse|analyze|"
    r"what.{0,30}(in|inside|contain|about|does|do)|"
    r"content\s+(?:in|of)|read\s+(?:the\s+)?(?:file|it|this|that)|"
    r"show\s+(?:me\s+)?content|tell\s+me\s+about|"
    r"packages?\s+(?:to\s+)?(?:run|install|need)|"
    r"dependencies|requirements|imports?\s+in|how\s+to\s+run|"
    r"explain\s+it|read\s+it|summarize\s+it|summarise\s+it|"
    r"what\s+does\s+it\s+do|what\s+is\s+it|what\s+is\s+this|"
    r"break\s+(?:it\s+)?down|walk\s+(?:me\s+)?through|"
    r"show\s+me\s+(?:what|how)|give\s+(?:me\s+)?(?:a\s+)?(?:summary|overview|breakdown))\b",
    re.IGNORECASE,
)

_FILE_EXT_RE = re.compile(
    r'\b([\w\-]+\.(?:py|sh|txt|json|yaml|yml|md|cpp|hpp|js|ts|launch|urdf|xacro))\b',
    re.IGNORECASE,
)

_FILE_PATH_RE = re.compile(
    r'(?:^|\s)((?:~[\w./\-]*|/[\w./\-]+|[\w.\-]+/[\w./\-]+|'
    r'[\w\-]+\.(?:py|sh|txt|json|yaml|yml|md|cpp|hpp|js|ts))(?:\s|$))',
    re.IGNORECASE,
)

_SILENT_WRITE_RE = re.compile(
    r"(?<!cmd\s)(?<!command\s)"
    r"\b(write|save|build|generate|output)\b"
    r"(?:.{0,40}\b(file|code|script|html|css|js|it|program|game|app|module|function|tool)\b"
    r"|.{0,80}[\w\-]+\.(?:py|sh|js|ts|html|css|txt|json|yaml|yml|cpp|md)\b)",
    re.IGNORECASE,
)

_DISPLAY_RE = re.compile(
    r"\b(display|show\s+me|show\s+the|print|preview|let\s+me\s+see)\b"
    r".{0,40}\b(code|file|script|html|css|js|content)\b",
    re.IGNORECASE,
)

_WRITE_CONTEXT_RE = re.compile(
    r'\b(write|save|put|insert)\b.{0,80}'
    r'\b(that|the\s+above|the\s+code|this\s+code|above\s+code|previous\s+code|it|given\s+code|above|last)\b'
    r'.{0,80}\b(into|to|in)\b',
    re.IGNORECASE | re.DOTALL,
)

_WRITE_INTO_RE = re.compile(
    r'\b(write|save|put)\b.{0,20}\b(into|to)\b.{0,30}'
    r'\b(?:the\s+)?(?:file\s+)?[\w\-]+\.(?:py|html|css|js|ts|txt|json|yaml|yml|sh|cpp|md)\b',
    re.IGNORECASE | re.DOTALL,
)

_UPGRADE_RE = re.compile(
    r'\b(upgrade|improve|update|enhance|refactor|fix|patch|edit|modify)\b'
    r'.{0,60}\b(?:the\s+)?(?:code|file|script|program)\b'
    r'|'
    r'\b(upgrade|improve|update|enhance|refactor|fix|patch|edit|modify)\b'
    r'.{0,30}[\w\-]+\.(?:py|sh|js|ts|html|css|cpp)\b',
    re.IGNORECASE,
)

_EXEC_LAST_RE = re.compile(
    r'^(run\s+it|execute\s+it|go\s+ahead|yes\s+run|do\s+it|run\s+that|'
    r'execute\s+that|run|ok\s+run|run\s+now)\.?$',
    re.IGNORECASE,
)

_NEW_CODE_RE = re.compile(
    r'\bwrite\s+(?:a|an|the|full|complete|new|detailed|working|entire)\s+'
    r'(?:program|code|script|game|app|application|function|module|class|solution)\b'
    r'|\bcreate\s+(?:a|an|the|full|complete|new)\s+(?:program|script|game|app|code)\b',
    re.IGNORECASE,
)

_WRITE_PROG_TO_FILE_RE = re.compile(
    r'\bwrite\b.{0,80}\b(?:a\s+)?(?:new\s+)?(?:full\s+)?'
    r'(?:program|game|app|application|script|code|function|module|class|tool|engine)\b'
    r'.{0,80}\b(?:into|in|to)\b.{0,40}'
    r'\b[\w\-]+\.(?:py|sh|js|ts|html|css|txt|json|yaml|yml|cpp|md)\b',
    re.IGNORECASE | re.DOTALL,
)

_BIG_PROMPT_RE = re.compile(
    r"\b(website|web\s*app|landing\s*page|project|full\s+code|"
    r"create\s+(?:a\s+)?(?:required\s+)?files?|multiple\s+files?|"
    r"html\s+and\s+css|html.*css.*js|build.*complete)\b",
    re.IGNORECASE,
)

_DIAGRAM_RE = re.compile(
    r'\b(flowchart|flow\s+chart|flow\s+diagram|architecture\s+diagram|'
    r'arch(?:itecture)?\s+diagram|sequence\s+diagram|system\s+diagram|'
    r'component\s+diagram|network\s+diagram|data\s+flow|'
    r'explain\s+with\s+(?:a\s+)?diagram|draw\s+(?:a\s+)?diagram|'
    r'with\s+(?:a\s+)?(?:flowchart|diagram)|show\s+(?:a\s+)?diagram|'
    r'visuali[sz]e\s+(?:the\s+)?(?:flow|process|system|architecture)|'
    r'diagram\s+(?:of|for)|give\s+(?:me\s+)?(?:a\s+)?(?:flowchart|diagram))\b',
    re.IGNORECASE,
)

_MD_CODE_FENCE_RE = re.compile(
    r'```(?:python|py|sh|bash|javascript|js|html|css|cpp|c\+\+|typescript|ts|json|yaml)?\n'
    r'(.*?)\n```',
    re.DOTALL | re.IGNORECASE,
)


def has_terminal_intent(text: str) -> bool:
    return bool(_TERMINAL_RE.search(text))

def is_dangerous(cmd: str) -> bool:
    return any(re.search(p, cmd) for p in CONFIG["dangerous"])

def pick_model(is_coding: bool = False) -> str:
    return CONFIG.get("coder_model","qwen2.5-coder") if is_coding \
           else CONFIG.get("chat_model","llama3.1")


# ══════════════════════════════════════════════════════════════════════
#  PATH HELPERS
# ══════════════════════════════════════════════════════════════════════

def extract_file_path(text: str, sysinfo: dict, history: list = None) -> Optional[str]:
    """Extract a concrete file path from user text, searching Downloads etc."""
    home = sysinfo.get("home", str(HOME))

    def _resolve(t: str) -> Optional[str]:
        m = _FILE_PATH_RE.search(t)
        if m:
            p = Path(m.group(1).strip()).expanduser()
            if p.exists() and p.is_file(): return str(p)
        m2 = _FILE_EXT_RE.search(t)
        if m2:
            fname = m2.group(1).strip()
            search_dirs = [f"{home}/Downloads/", f"{home}/", f"{home}/Documents/"]
            dl = Path(home) / "Downloads"
            if dl.exists():
                for sub in dl.iterdir():
                    if sub.is_dir(): search_dirs.append(str(sub) + "/")
            for d in search_dirs:
                c = Path(d + fname)
                if c.exists() and c.is_file(): return str(c)
        return None

    r = _resolve(text)
    if r: return r
    if history:
        for msg in reversed(history[-12:]):
            if msg.get("role") != "user": continue
            r = _resolve(msg.get("content",""))
            if r: return r
    return None


def resolve_write_path(raw: str, sysinfo: dict, user_text: str = "") -> tuple:
    """Returns (resolved_path, reason_or_None)."""
    home = Path(sysinfo.get("home", str(HOME)))
    dl   = home / "Downloads"

    if not raw or not raw.strip():
        m = re.search(r'\b([\w\-]+\.(?:py|sh|js|ts|html|css|txt|json|yaml|cpp|md))\b',
                      user_text, re.IGNORECASE)
        fname = m.group(1) if m else "jarvis_output.txt"
        path  = str(dl / fname)
        return path, f"No path specified — defaulting to ~/Downloads/{fname}"

    p = Path(raw).expanduser()
    if p.exists() and p.is_dir():
        safe = p / "output.txt"
        return str(safe), f"'{p}' is a directory — writing to output.txt inside it"
    if not p.is_absolute() and "/" not in raw:
        resolved = str(dl / p.name)
        return resolved, f"No folder given — placing '{raw}' in ~/Downloads/"
    return str(p), None


def _infer_filename_from_request(text: str) -> str:
    m = re.search(r'\b([\w\-]+\.(?:py|sh|js|ts|html|css|txt|json|yaml|cpp|md))\b',
                  text, re.IGNORECASE)
    if m: return m.group(1)
    words = re.findall(r'\b[a-zA-Z]{3,}\b', text)
    nouns = [w for w in words if w.lower() not in {
        'write','save','create','make','build','generate','the','and','into',
        'code','program','script','file','please','just','now','that','with'}]
    name  = "_".join(nouns[:2]).lower() if nouns else "output"
    ext   = "html" if re.search(r'\bhtml\b|\bweb\b|\bwebsite\b', text, re.I) else "py"
    return f"{name}.{ext}"


# ══════════════════════════════════════════════════════════════════════
#  SYSTEM PROBE
# ══════════════════════════════════════════════════════════════════════

SYS_FILE = HOME / ".jarvis_sysinfo.json"

def probe_system(force: bool = False) -> dict:
    if not force and SYS_FILE.exists():
        try:
            info = json.loads(SYS_FILE.read_text())
            if info.get("probed_at"): return info
        except Exception: pass

    def _run(cmd: str) -> str:
        try:
            return subprocess.check_output(cmd, shell=True, text=True,
                                           stderr=subprocess.DEVNULL, timeout=5).strip()
        except Exception: return ""

    with SmartProgress("probing", "Scanning system", delay=0.0):
        info: dict = {
            "os"            : _run("lsb_release -ds 2>/dev/null || uname -sr"),
            "user"          : os.environ.get("USER",""),
            "home"          : str(HOME),
            "cpu"           : _run("lscpu 2>/dev/null | grep 'Model name' | cut -d: -f2"),
            "cpu_cores"     : _run("nproc"),
            "ram_total"     : _run("free -h | awk '/^Mem/{print $2}'"),
            "disk_free"     : _run("df -h ~ | awk 'NR==2{print $4\" free of \"$2}'"),
            "gpu"           : _run("lspci 2>/dev/null | grep -i 'vga\\|3d\\|display'"),
            "shell"         : os.environ.get("SHELL",""),
            "python_version": _run("python3 --version"),
            "python_path"   : _run("which python3"),
        }
        ros = _run("ls /opt/ros/ 2>/dev/null")
        if ros: info["ros2_distros"] = ros.split()
        dl = HOME / "Downloads"
        if dl.exists():
            info["downloads"] = sorted(e.name for e in dl.iterdir())[:30]
        info["probed_at"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    try: SYS_FILE.write_text(json.dumps(info, indent=2))
    except Exception: pass
    return info


def build_sysinfo_block(info: dict) -> str:
    if not info: return ""
    lines = ["\n\n━━ SYSTEM PROFILE ━━"]
    for k,lbl in [("os","OS"),("user","User"),("cpu","CPU"),
                  ("ram_total","RAM"),("disk_free","Disk"),
                  ("python_version","Python"),("shell","Shell")]:
        if info.get(k): lines.append(f"{lbl:10}: {info[k]}")
    if info.get("ros2_distros"):
        lines.append(f"ROS2      : {', '.join(info['ros2_distros'])}")
    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════════
#  MEMORY / SESSION / EXEC TRACKING
# ══════════════════════════════════════════════════════════════════════

def _jload(f: Path, default):
    try: return json.loads(f.read_text()) if f.exists() else default
    except Exception: return default

def _jsave(f: Path, data):
    try: f.write_text(json.dumps(data, indent=2))
    except Exception: pass

def load_memory()        -> list: return _jload(MEM_FILE, [])
def save_memory(d: list):         _jsave(MEM_FILE, d)
def load_session()       -> list: return _jload(SESS_FILE, [])
def save_session(d: list):        _jsave(SESS_FILE, d)
def load_exec_mem()      -> dict: return _jload(EXEC_FILE, {"ok":{},"fail":{},"fixed":{},"pkgs":[]})
def save_exec_mem(d: dict):       _jsave(EXEC_FILE, d)
def load_cmd_db()        -> dict: return _jload(CMD_FILE, {})
def save_cmd_db(d: dict):         _jsave(CMD_FILE, d)
def load_err_mem()       -> dict: return _jload(ERR_FILE, {})
def save_err_mem(d: dict):        _jsave(ERR_FILE, d)

def check_remember(text: str, memories: list) -> Optional[str]:
    m = re.match(r'\b(?:remember|note|store|save)\s+(?:that\s+)?(.+)',
                 text, re.IGNORECASE)
    if not m: return None
    fact  = m.group(1).strip().rstrip('.')
    entry = {"fact": fact, "saved_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
    memories.append(entry); save_memory(memories)
    return fact

def build_memory_block(memories: list) -> str:
    if not memories: return ""
    lines = ["\n\n━━ MEMORIES ━━"]
    for m in memories[-20:]: lines.append(f"  • {m['fact']}")
    return "\n".join(lines)

def build_session_block(sessions: list, cur_files: list = None) -> str:
    if not sessions: return ""
    lines = ["\n\n━━ RECENT SESSIONS (historical — NOT the current task) ━━"]
    for s in sessions[-8:]:
        if cur_files and any(f in s.get("files",[]) for f in cur_files): continue
        lines.append(f"  [{s.get('ts','')}] {s.get('summary','')}")
    return "\n".join(lines) if len(lines) > 1 else ""

def save_session_entry(summary: str, files: list = None, task_type: str = "chat"):
    sessions = load_session()
    sessions.append({
        "summary": summary[:100],
        "files"  : files or [],
        "type"   : task_type,
        "ts"     : datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
    })
    save_session(sessions[-50:])

def record_success(cmd: str):
    em = load_exec_mem()
    e  = em["ok"].get(cmd, {"count":0,"last":""})
    e["count"] += 1; e["last"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    em["ok"][cmd] = e
    m = re.search(r'\bapt\s+install\s+(?:-y\s+)?(.+)', cmd)
    if m:
        for p in m.group(1).split():
            if p not in em["pkgs"]: em["pkgs"].append(p)
    save_exec_mem(em)

def record_failure(cmd: str, err: str):
    em = load_exec_mem()
    e  = em.get("fail", {}).get(cmd, {"count":0,"err":""})
    e["count"] += 1; e["err"] = err[:200]
    em.setdefault("fail",{})[cmd] = e
    save_exec_mem(em)

def record_fix(bad: str, good: str):
    em = load_exec_mem()
    em.setdefault("fixed",{})[bad] = good
    save_exec_mem(em)


def _pip_already_installed(package: str) -> bool:
    """
    Return True if a pip package is already importable / installed.
    Checks both pip show and a quick import attempt.
    Used to skip redundant installs.
    """
    # Strip version specifiers like >=, ==, !=, etc.
    pkg_name = re.split(r'[>=<!~\[]', package.strip())[0].strip()
    if not pkg_name:
        return False
    # Try pip show first (fastest)
    try:
        r = subprocess.run(
            ["pip3", "show", pkg_name],
            capture_output=True, timeout=6
        )
        if r.returncode == 0:
            return True
    except Exception:
        pass
    # Try import (catches packages installed but not via pip, e.g. system packages)
    import_name = pkg_name.replace("-", "_").lower()
    # Special alias map
    _IMPORT_ALIASES = {
        "opencv-python": "cv2", "opencv-python-headless": "cv2",
        "pillow": "PIL", "scikit-learn": "sklearn",
        "scikit-image": "skimage", "beautifulsoup4": "bs4",
        "pyyaml": "yaml", "python-dateutil": "dateutil",
    }
    import_name = _IMPORT_ALIASES.get(pkg_name.lower(), import_name)
    try:
        r = subprocess.run(
            ["python3", "-c", f"import {import_name}"],
            capture_output=True, timeout=6
        )
        return r.returncode == 0
    except Exception:
        return False


# ══════════════════════════════════════════════════════════════════════
#  FILE HASH TRACKER  (SHA-256)
# ══════════════════════════════════════════════════════════════════════

def _fhash(path: str) -> str:
    try:
        return hashlib.sha256(Path(path).expanduser().read_bytes()).hexdigest()
    except:
        return ""

def load_hashes() -> dict: return _jload(HASH_FILE, {})

def file_changed(path: str) -> bool:
    k = str(Path(path).expanduser().resolve())
    return _fhash(k) != load_hashes().get(k,{}).get("hash","")

def record_run(path: str, rc: int):
    k = str(Path(path).expanduser().resolve())
    d = load_hashes(); d[k] = {"hash":_fhash(k), "rc":rc,
                                "ts":datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
    _jsave(HASH_FILE, d)


# ══════════════════════════════════════════════════════════════════════
#  COMMAND EXECUTION  (live streaming panel)
# ══════════════════════════════════════════════════════════════════════

LONG_CMDS_RE = re.compile(
    r"\bapt\s+(upgrade|full-upgrade|install|autoremove)\b"
    r"|\bcolcon\s+build\b|\bpip\s+install\b|\bnpm\s+install\b"
    r"|\bwget\b|\bcurl\b|\bsudo\s+apt\b|\bdocker\s+build\b|\bmake\b",
    re.IGNORECASE,
)

# Natural-language-sentence detector for CMD sanity check
_NL_SENTENCE_RE = re.compile(
    r'\b(the|a|an|is|are|for|on|to|in|using|with|that|this|it|you|your|'
    r'can|will|would|should|could|may|might|we|our|their|which|when)\b',
    re.IGNORECASE,
)

def _is_valid_cmd(cmd: str) -> bool:
    """
    Return True if cmd looks like a real shell command.
    Rejects natural-language sentences that the AI accidentally put in a CMD: block.
    """
    if not cmd or len(cmd.strip()) < 2:
        return False
    stripped = cmd.strip()
    # Must start with a word that looks like a command (alnum, dash, dot, slash, tilde, $)
    first = stripped.split()[0]
    if not re.match(r'^[\w.\-/~$]+$', first):
        return False
    # Reject if too many English article/preposition words (natural language indicator)
    nl_hits = len(_NL_SENTENCE_RE.findall(stripped))
    word_count = len(stripped.split())
    if word_count >= 5 and nl_hits >= 3:
        return False
    # Reject sentences ending with a period but containing no shell operators
    if stripped.endswith('.') and not re.search(r'[|;&><$\'"`\\]', stripped):
        return False
    return True
APT_RE = re.compile(r"\bsudo\s+apt\s+(upgrade|full-upgrade|dist-upgrade|install|autoremove|remove)\b")
_STDERR_OK_RE = re.compile(
    r"WARNING: apt does not have a stable CLI|DEPRECATION:|WARNING:.*pip|debconf:|update-alternatives:",
    re.IGNORECASE,
)
_STDOUT_ERR_RE = re.compile(
    r"^\s*(Traceback \(most recent call last\)|"
    r"(?:Syntax|Indentation|Name|Type|Value|Import|ModuleNotFound|Attribute|Runtime|"
    r"ZeroDivision|Key|Index|File.+line \d+)Error\b)",
    re.MULTILINE,
)


def _cmd_timeout(cmd: str) -> int:
    return 600 if LONG_CMDS_RE.search(cmd) else 60

def _make_noninteractive(cmd: str) -> str:
    if APT_RE.search(cmd) and " -y" not in cmd and " --yes" not in cmd:
        cmd = APT_RE.sub(lambda m: m.group(0) + " -y", cmd)
    return cmd

def _is_real_failure(rc: int, stderr: str, stdout: str = "") -> bool:
    if _STDOUT_ERR_RE.search(stdout + "\n" + stderr): return True
    if rc == 0: return False
    if not stderr.strip(): return False
    real = [l for l in stderr.strip().splitlines()
            if l.strip() and not _STDERR_OK_RE.search(l)]
    return len(real) > 0


def run_cmd_live(cmd: str) -> tuple:
    """
    Run a shell command with live output. Returns (rc, stdout, stderr).
    ‣ LONG/DOWNLOAD commands (apt/pip/wget/colcon): raw terminal output — exactly
      like a real terminal, progress bars and all. No Rich panel wrapper.
    ‣ Short/passive commands: Rich panel with live scrolling output.
    v11: Pre-announces "About to run: X".
    v13: Sets STATE.cmd_running so Ctrl+C only cancels the command, not JARVIS.
    """
    timeout = _cmd_timeout(cmd)
    cmd     = _make_noninteractive(cmd)
    env     = {**os.environ, "DEBIAN_FRONTEND": "noninteractive", "TERM": "xterm-256color",
               "PYTHONUNBUFFERED": "1"}

    STATE.cmd_running = True
    try:
        return _run_cmd_live_inner(cmd, timeout, env)
    finally:
        STATE.cmd_running = False


def _run_cmd_live_inner(cmd: str, timeout: int, env: dict) -> tuple:
    """Inner implementation of run_cmd_live (factored for clean STATE management)."""

    # ── Raw-terminal mode for long/download/install commands ─────────
    if LONG_CMDS_RE.search(cmd):
        # Wrap with stdbuf to force line-buffered output (prevents apt/pip freeze)
        run_cmd = cmd
        if subprocess.run(["which", "stdbuf"], capture_output=True).returncode == 0:
            run_cmd = f"stdbuf -oL bash -c {__import__('shlex').quote(cmd)}"

        stdout_lines: list[str] = []
        cmd_short = cmd[:65] + ("…" if len(cmd) > 65 else "")
        sep = "─" * 72

        # ── Print a clean header panel ────────────────────────────────
        console.print()
        console.print(Panel(
            Text(f"  {cmd_short}", style="bold yellow"),
            title="[bold yellow]▶ RUNNING[/bold yellow]",
            border_style="yellow", padding=(0, 1),
        ))

        _spin_it = itertools.cycle(_SPIN_FRAMES)
        _last_progress_len = [0]

        def _clear_progress():
            if _last_progress_len[0] > 0:
                sys.stdout.write("\r" + " " * (_last_progress_len[0] + 4) + "\r")
                sys.stdout.flush()
                _last_progress_len[0] = 0

        try:
            proc = subprocess.Popen(
                run_cmd, shell=True, executable="/bin/bash",
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                stdin=None,
                text=True, bufsize=1, env=env,
            )
            assert proc.stdout is not None
            for raw_line in iter(proc.stdout.readline, ""):
                if STATE.interrupt:
                    proc.kill(); break
                stripped = raw_line.rstrip("\n")
                stdout_lines.append(stripped)
                # Honour \r for in-place progress lines (wget, apt, pip progress bars)
                if "\r" in stripped:
                    _clear_progress()
                    parts = stripped.split("\r")
                    for part in parts[:-1]:
                        sys.stdout.write("\r" + part + " " * max(0, 76 - len(part)) + "\r")
                        sys.stdout.flush()
                    last = parts[-1]
                    sys.stdout.write("\r" + last)
                    sys.stdout.flush()
                    _last_progress_len[0] = len(last)
                else:
                    # Show a spinner + truncated line so long paths don't wrap
                    _clear_progress()
                    display = stripped[:70] + ("…" if len(stripped) > 70 else "")
                    spin = next(_spin_it)
                    line = f"  {spin}  {display}"
                    sys.stdout.write("\r" + line + " " * max(0, 76 - len(line)) + "\r")
                    sys.stdout.flush()
                    # Also print full line below (so output is readable after finish)
                    sys.stdout.write(stripped + "\n")
                    sys.stdout.flush()
                    _last_progress_len[0] = 0

            proc.stdout.close()
            proc.wait(timeout=timeout)
            rc = proc.returncode if proc.returncode is not None else -1
        except subprocess.TimeoutExpired:
            proc.kill()
            return -1, "\n".join(stdout_lines), f"Timed out after {timeout}s"
        except Exception as e:
            return -1, "", str(e)

        _clear_progress()
        sys.stdout.write("\n")
        icon = "✅" if rc == 0 else "✗"
        col  = "bold green" if rc == 0 else "bold red"
        console.print(f"[{col}]{icon}  Exit: {rc}[/{col}]")
        console.print()
        return rc, "\n".join(stdout_lines), ""

    # ── Rich-panel mode for normal/short commands ─────────────────────
    stdout_lines: list[str] = []
    stderr_lines: list[str] = []
    has_out = False

    def _panel(status="") -> Panel:
        body = Text()
        for l in stdout_lines[-60:]: body.append(l + "\n", style="bright_white")
        for l in stderr_lines[-20:]: body.append(l + "\n", style="yellow")
        if status: body.append("\n" + status, style="bold")
        sc = cmd[:60] + ("…" if len(cmd) > 60 else "")
        return Panel(body or Text("(running…)", style="dim"),
                     title=f"[bold yellow]▶ TERMINAL[/bold yellow]  [dim]{sc}[/dim]",
                     border_style="yellow", padding=(0, 1))

    try:
        proc = subprocess.Popen(cmd, shell=True, executable="/bin/bash",
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, bufsize=1, env=env)

        def _reader(pipe, store):
            nonlocal has_out
            for line in iter(pipe.readline, ""):
                store.append(line.rstrip("\n")); has_out = True
            pipe.close()

        t_o = threading.Thread(target=_reader, args=(proc.stdout, stdout_lines), daemon=True)
        t_e = threading.Thread(target=_reader, args=(proc.stderr, stderr_lines), daemon=True)
        t_o.start(); t_e.start()

        with Live(_panel(), console=console, refresh_per_second=12, transient=False) as live:
            while proc.poll() is None:
                if STATE.interrupt: proc.kill(); break
                live.update(_panel()); time.sleep(0.08)
            t_o.join(timeout=5); t_e.join(timeout=5)
            rc = proc.returncode if proc.returncode is not None else -1
            if not has_out and not stderr_lines:
                stdout_lines.append("(no output)")
            icon = "✅" if rc == 0 else "✗"
            col  = "bold green" if rc == 0 else "bold red"
            live.update(Panel(
                _panel("").renderable,
                title=f"[bold yellow]▶ TERMINAL[/bold yellow]  [dim]{cmd[:60]}[/dim]",
                subtitle=f"[{col}]{icon}  Exit: {rc}[/{col}]",
                border_style="green" if rc == 0 else "red", padding=(0, 1)))
    except subprocess.TimeoutExpired:
        proc.kill(); t_o.join(timeout=2); t_e.join(timeout=2)
        return -1, "\n".join(stdout_lines), f"Timed out after {timeout}s"
    except Exception as e:
        return -1, "", str(e)

    return rc, "\n".join(stdout_lines), "\n".join(stderr_lines)


def _run_piped(cmd: str, stdin_data: str) -> tuple:
    try:
        r = subprocess.run(cmd, shell=True, executable="/bin/bash",
                           input=stdin_data, capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout, r.stderr
    except Exception as e:
        return -1, "", str(e)


# ══════════════════════════════════════════════════════════════════════
#  FILE OPERATIONS
# ══════════════════════════════════════════════════════════════════════

def read_file(path: str) -> tuple:
    try:
        p = Path(path).expanduser().resolve()
        if not p.exists(): return False, f"File not found: {p}"
        return True, p.read_text(errors="replace")
    except Exception as e: return False, str(e)

def write_file(path: str, content: str) -> tuple:
    try:
        p = Path(path).expanduser()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return True, f"Written → {p}  ({len(content):,} bytes)"
    except Exception as e: return False, str(e)


# ── Format-aware content validator ───────────────────────────────────

_EXT_FORMAT_HINTS = {
    ".py"  : ("python",     r"^\s*(import|from|def|class|#|\"|\'|if|for|while|with|try|@)"),
    ".html": ("html",       r"(?i)<!DOCTYPE\s+html>|<html"),
    ".sh"  : ("bash",       r"^#!"),
    ".json": ("json",       r"^\s*[\[{]"),
    ".md"  : ("markdown",   r"^#|\*\*|\["),
    ".css" : ("css",        r"[{};:]"),
    ".js"  : ("javascript", r"(function|const|let|var|=>|import|export)"),
    ".ts"  : ("typescript", r"(function|const|let|var|=>|import|export|interface|type)"),
    ".cpp" : ("c++",        None),
    ".hpp" : ("c++",        None),
}


def _check_format_mismatch(path: str, content: str) -> Optional[str]:
    """
    Lightweight sanity-check: warn if content looks wrong for the file extension.
    Returns a warning string, or None if OK.
    Does NOT block the write — just alerts JARVIS.
    """
    ext = Path(path).suffix.lower()
    info = _EXT_FORMAT_HINTS.get(ext)
    if not info:
        return None
    fmt_name, pattern = info
    if pattern and not re.search(pattern, content[:500], re.MULTILINE):
        return (f"Content may not match extension '{ext}' "
                f"(expected {fmt_name} format). Verify before running.")
    return None

def append_file(path: str, content: str) -> tuple:
    try:
        p = Path(path).expanduser()
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a") as f: f.write(content)
        return True, f"Appended → {p}"
    except Exception as e: return False, str(e)

def list_dir(path: str) -> tuple:
    try:
        p = Path(path).expanduser()
        if not p.exists(): return False, f"Not found: {p}"
        if p.is_file(): return True, str(p)
        lines = sorted(str(e.relative_to(p)) + ("/" if e.is_dir() else "")
                       for e in p.iterdir())
        return True, "\n".join(lines[:100])
    except Exception as e: return False, str(e)


def surgical_patch(path: str, error_msg: str, sysinfo: dict) -> Optional[str]:
    """
    Try to fix ONLY the broken lines in a file without rewriting the whole file.
    Returns the patched code string, or None if it couldn't patch.
    """
    ok, code = read_file(path)
    if not ok: return None

    lines = code.splitlines()
    line_m = re.search(r'line (\d+)', error_msg)
    err_lineno = int(line_m.group(1)) if line_m else None

    if err_lineno and 1 <= err_lineno <= len(lines):
        start = max(0, err_lineno - 11)
        end   = min(len(lines), err_lineno + 10)
        context_snippet = "\n".join(
            f"{i+1:4}: {l}" for i, l in enumerate(lines[start:end], start=start)
        )
    else:
        context_snippet = "\n".join(f"{i+1:4}: {l}" for i, l in enumerate(lines[:60]))

    prompt = (
        f"Fix ONLY the broken section of this Python file.\n"
        f"Error: {error_msg.strip()[:300]}\n\n"
        f"Relevant code:\n{context_snippet}\n\n"
        f"Rules:\n"
        f"- Return ONLY the corrected lines in this format:\n"
        f"  REPLACE_LINES: <start_line>-<end_line>\n"
        f"  <corrected code here>\n"
        f"  END_PATCH\n"
        f"- Only fix what's broken — don't rewrite unrelated code\n"
        f"- Preserve indentation and surrounding structure\n"
        f"- No explanation, no markdown fences"
    )
    try:
        with SmartProgress("patching", delay=0.1):
            resp = ollama_client.chat(
                model=pick_model(is_coding=True),
                messages=[{"role":"user","content":prompt}], stream=False,
            )
        raw = resp.get("message",{}).get("content","").strip()

        m = re.search(
            r'REPLACE_LINES:\s*(\d+)-(\d+)\s*\n(.*?)\nEND_PATCH',
            raw, re.DOTALL
        )
        if not m: return None

        s_line, e_line = int(m.group(1))-1, int(m.group(2))
        patch_code = m.group(3)

        if s_line < 0 or e_line > len(lines): return None
        new_lines = lines[:s_line] + patch_code.splitlines() + lines[e_line:]
        return "\n".join(new_lines)
    except Exception:
        return None


def _strip_fences(code: str) -> str:
    code = re.sub(r'^```[\w]*\n?', '', code.strip(), flags=re.MULTILINE)
    code = re.sub(r'\n?```$', '', code.strip(), flags=re.MULTILINE)
    return code.strip()

def _fix_indent(code: str) -> str:
    lines = code.splitlines()
    if not lines: return code
    leading = len(lines[0]) - len(lines[0].lstrip())
    if leading > 0 and lines[0].lstrip().startswith(('import','from','def ','class ','if ')):
        lines = [l[leading:] if l.startswith(' '*leading) else l for l in lines]
    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════════
#  CONFIRMATION UI
# ══════════════════════════════════════════════════════════════════════

def confirm_action(label: str, detail: str = "", dangerous: bool = False) -> tuple:
    """Show a styled action-request box and ALWAYS ask y/n."""
    color = "danger" if dangerous else "cmd"
    console.print(f"\n[{color}]┌─ Action Request {'─'*38}[/{color}]")
    console.print(f"[{color}]│  {label}[/{color}]")
    if detail:
        console.print(f"[{color}]│  {textwrap.shorten(detail, 72)}[/{color}]")
    if dangerous:
        console.print(f"[danger]│  ⚠  DANGEROUS — requires explicit approval[/danger]")
    if "sudo" in label.lower():
        console.print(f"[info]│  💡 If asked for password, type it below[/info]")
    console.print(f"[{color}]└{'─'*50}[/{color}]")

    while True:
        try:
            sys.stdout.write("  Approve?  [y/n] (n): ")
            sys.stdout.flush()
            raw = sys.stdin.readline().strip()
            if raw == "": raw = "n"
            if raw.lower() in ("y","n"): break
            sys.stdout.write("  Please enter y or n.\n"); sys.stdout.flush()
        except (KeyboardInterrupt, EOFError):
            return False, "Interrupted"

    if raw.lower() == "y":
        return True, ""

    try:
        sys.stdout.write("  Why? (press Enter to skip): ")
        sys.stdout.flush()
        reason = sys.stdin.readline().strip()
    except (KeyboardInterrupt, EOFError):
        reason = ""
    return False, reason.strip()


def confirm_cmd_action(cmd: str, dangerous: bool = False) -> tuple:
    """
    Confirmation for shell commands. Offers y / n / e (edit) options.
    Returns (approved: bool, final_cmd: str, reason: str).
    'e' lets the user rewrite the command inline before running.
    """
    color = "danger" if dangerous else "cmd"
    console.print(f"\n[{color}]┌─ Action Request {'─'*38}[/{color}]")
    console.print(f"[{color}]│  SHELL: {cmd}[/{color}]")
    if dangerous:
        console.print(f"[danger]│  ⚠  DANGEROUS — requires explicit approval[/danger]")
    if "sudo" in cmd.lower():
        console.print(f"[info]│  💡 If asked for password, type it below[/info]")
    console.print(f"[{color}]└{'─'*50}[/{color}]")

    while True:
        try:
            sys.stdout.write("  Approve? [y/n/e=edit] (n): ")
            sys.stdout.flush()
            raw = sys.stdin.readline().strip()
            if raw == "": raw = "n"
            if raw.lower() in ("y", "n", "e"): break
            sys.stdout.write("  Enter y, n, or e to edit.\n"); sys.stdout.flush()
        except (KeyboardInterrupt, EOFError):
            return False, cmd, "Interrupted"

    if raw.lower() == "e":
        console.print(f"[bold yellow]  ✏  Edit command below — Enter to confirm:[/bold yellow]")
        sys.stdout.write(f"  > ")
        sys.stdout.flush()
        try:
            readline.set_startup_hook(lambda: readline.insert_text(cmd))
            try:
                new_cmd = sys.stdin.readline().strip()
            finally:
                readline.set_startup_hook(None)
        except (KeyboardInterrupt, EOFError):
            return False, cmd, "Interrupted"
        if new_cmd and new_cmd != cmd:
            cmd = new_cmd
            console.print(f"[ok]  ✏ Using edited command: [bold]{cmd}[/bold][/ok]")
        return True, cmd, ""

    if raw.lower() == "y":
        return True, cmd, ""

    try:
        sys.stdout.write("  Why? (press Enter to skip): ")
        sys.stdout.flush()
        reason = sys.stdin.readline().strip()
    except (KeyboardInterrupt, EOFError):
        reason = ""
    return False, cmd, reason.strip()


# ══════════════════════════════════════════════════════════════════════
#  CMD RETRY
# ══════════════════════════════════════════════════════════════════════

_INTERACTIVE_SHELLS = {"bash","sh","zsh","fish","python","python3","node","ruby","irb","perl"}

def ask_ai_for_cmd_fix(failed: str, error: str, sysinfo: dict) -> Optional[str]:
    prompt = (
        f"Shell command failed:\n  CMD: {failed}\n  ERR: {error.strip()[:300]}\n\n"
        f"System: {sysinfo.get('os','Ubuntu')}\n\n"
        "Give ONE corrected shell command. Raw command only — no explanation, no markdown."
    )
    try:
        with SmartProgress("fixing", delay=0.1):
            resp = ollama_client.chat(
                model=pick_model(is_coding=True),
                messages=[{"role":"user","content":prompt}], stream=False,
            )
        raw = resp.get("message",{}).get("content","").strip()
        raw = re.sub(r"^CMD:\s*","", raw); raw = re.sub(r"^`+|`+$","", raw)
        raw = raw.split("\n")[0].strip()
        first = raw.split()[0].lower() if raw.split() else ""
        if first in _INTERACTIVE_SHELLS and len(raw.split()) == 1: return None
        return raw or None
    except Exception: return None


# ══════════════════════════════════════════════════════════════════════
#  SMART CMD ERROR CLASSIFIER  (v10.2)
# ══════════════════════════════════════════════════════════════════════

# Error type labels
_ETYPE_CMD_NOT_FOUND = "cmd_not_found"
_ETYPE_MISSING_DEP   = "missing_dep"
_ETYPE_PERMISSION    = "permission"
_ETYPE_RUNTIME       = "runtime"
_ETYPE_UNKNOWN       = "unknown"

_CMD_NOT_FOUND_RE = re.compile(
    r"command not found|is not a command|is not installed|not found\b|"
    r"No such file or directory.*bin|can't find|cannot find.*command",
    re.IGNORECASE,
)
_MISSING_PKG_RE = re.compile(
    r"No module named|Unable to locate package|E: Package.*not found|"
    r"package.*not found|dependency.*not found|lib.*not found|"
    r"cannot find.*library",
    re.IGNORECASE,
)
_PERMISSION_RE = re.compile(
    r"Permission denied|Operation not permitted|EACCES|must be run as root|"
    r"superuser|requires.*sudo|access denied|you need to be root",
    re.IGNORECASE,
)
_RUNTIME_ERR_RE = re.compile(
    r"Traceback|SyntaxError|TypeError|ValueError|NameError|RuntimeError|"
    r"AttributeError|IndentationError|KeyError|IndexError",
    re.IGNORECASE,
)

# Quick-install map for common missing tools
_TOOL_INSTALL_MAP = {
    "pip"    : "sudo apt install python3-pip",
    "pip3"   : "sudo apt install python3-pip",
    "git"    : "sudo apt install git",
    "curl"   : "sudo apt install curl",
    "wget"   : "sudo apt install wget",
    "tree"   : "sudo apt install tree",
    "node"   : "sudo apt install nodejs",
    "nodejs" : "sudo apt install nodejs",
    "npm"    : "sudo apt install npm",
    "ffmpeg" : "sudo apt install ffmpeg",
    "mpv"    : "sudo apt install mpv",
    "htop"   : "sudo apt install htop",
    "jq"     : "sudo apt install jq",
    "zip"    : "sudo apt install zip",
    "unzip"  : "sudo apt install unzip",
    "rsync"  : "sudo apt install rsync",
}

def _classify_cmd_error(err: str, cmd: str) -> tuple:
    """
    Classify a terminal error into one of 5 types.
    Returns (error_type, auto_fix_cmd_or_None, safe_to_auto_fix).
      safe_to_auto_fix=True  → can run fix without extra confirmation
      safe_to_auto_fix=False → must ask user before applying
    """
    combined = err.strip()
    tool = cmd.strip().split()[0] if cmd.strip() else ""

    # Type 1: command not found
    if _CMD_NOT_FOUND_RE.search(combined):
        fix = _TOOL_INSTALL_MAP.get(tool.lower())
        return _ETYPE_CMD_NOT_FOUND, fix, False   # always confirm before apt install

    # Type 2a: missing Python module (safe to pip install)
    mod_m = re.search(r"No module named ['\"]?([\w.\-]+)['\"]?", combined, re.I)
    if mod_m:
        return _ETYPE_MISSING_DEP, f"pip3 install {mod_m.group(1)}", True

    # Type 2b: missing apt package (risky, must confirm)
    pkg_m = re.search(r"Unable to locate package ([\w\-]+)", combined, re.I)
    if pkg_m:
        return _ETYPE_MISSING_DEP, f"sudo apt install {pkg_m.group(1)}", False

    if _MISSING_PKG_RE.search(combined):
        return _ETYPE_MISSING_DEP, None, False

    # Type 3: permission error → retry with sudo
    if _PERMISSION_RE.search(combined):
        if not cmd.strip().startswith("sudo"):
            return _ETYPE_PERMISSION, f"sudo {cmd.strip()}", False
        return _ETYPE_PERMISSION, None, False

    # Type 4: runtime / script error
    if _RUNTIME_ERR_RE.search(combined):
        return _ETYPE_RUNTIME, None, False

    # Type 5: unknown
    return _ETYPE_UNKNOWN, None, False


_ETYPE_LABELS = {
    _ETYPE_CMD_NOT_FOUND: "Command not found",
    _ETYPE_MISSING_DEP  : "Missing dependency",
    _ETYPE_PERMISSION   : "Permission denied",
    _ETYPE_RUNTIME      : "Runtime / script error",
    _ETYPE_UNKNOWN      : "Unknown error",
}


# ══════════════════════════════════════════════════════════════════════
#  SCRIPT AUTO-FIX  (1-retry, v10: better error transition messages)
# ══════════════════════════════════════════════════════════════════════

_ERR_TYPE_RE = re.compile(
    r"(?P<t>ZeroDivisionError|ModuleNotFoundError|NameError|TypeError|"
    r"ValueError|FileNotFoundError|PermissionError|SyntaxError|"
    r"IndentationError|IndexError|KeyError|AttributeError|ImportError|"
    r"RuntimeError|RecursionError|OSError|StopIteration|UnboundLocalError)"
)


def _classify_cause(err: str) -> str:
    msg = err.lower()
    if "zerodivision"   in msg: return "Division by zero"
    if "modulenotfound" in msg: return "Missing pip package"
    if "nameerror"      in msg: return "Variable used before definition"
    if "typeerror"      in msg: return "Wrong type passed"
    if "syntaxerror"    in msg: return "Python syntax error"
    if "indentationerr" in msg: return "Incorrect indentation"
    if "filenotfound"   in msg: return "File path doesn't exist"
    if "permissionerr"  in msg: return "Insufficient permissions"
    return "Unknown"

def record_error(etype: str, msg: str, fix: str = ""):
    data = load_err_mem()
    e    = data.get(etype, {"count":0,"instances":[]})
    e["count"] = e.get("count",0)+1
    e.setdefault("instances",[]).append({
        "snippet": msg[:200], "cause":_classify_cause(msg),
        "fix": fix[:200], "ts":datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
    })
    e["instances"] = e["instances"][-10:]
    data[etype] = e; save_err_mem(data)


def search_similar_error(etype: str) -> Optional[str]:
    """Look up a past fix for this error type — on-demand only."""
    data = load_err_mem()
    entry = data.get(etype, {})
    for inst in reversed(entry.get("instances", [])):
        if inst.get("fix"):
            return inst["fix"]
    return None


def suggest_error_fix(error_msg: str, etype: str) -> Optional[str]:
    """
    v10 error-reuse system: check error memory for a matching past fix
    AND return a concise user-facing suggestion.
    """
    past = search_similar_error(etype)
    if not past:
        return None
    # Format a clean suggestion from the stored fix
    cause = _classify_cause(error_msg)
    return f"{cause} — previously fixed by: {past}"


def _run_and_autofix(path: str, run_cmd: str, sysinfo: dict,
                     stdin_data: Optional[str] = None) -> str:
    """
    Run a Python script; on error fix ONCE then stop.
    v10: improved feedback at every stage — no silent gaps.
    """
    # ── Pre-announce execution ────────────────────────────────────────
    console.print(f"\n[cmd]  ▶ About to run:[/cmd] [bold]{run_cmd}[/bold]")
    if stdin_data is not None:
        rc, out, err = _run_piped(run_cmd, stdin_data)
    else:
        rc, out, err = run_cmd_live(run_cmd)

    if rc == 0 and not _is_real_failure(rc, err, out):
        out_snip = out.strip()[:2000]
        _record_action(f"Ran {Path(path).name} — OK", "cmd")
        return ("FILE_WRITE `" + path + "` success, ran OK." +
                (f"\nRAN_OK: {out_snip}" if out_snip else ""))

    error_msg = (err.strip() or out.strip())[:600]
    LAST["error"] = error_msg

    # ── ModuleNotFoundError → pip install, then ONE more run ──────────
    mod_m = re.search(r"ModuleNotFoundError: No module named ['\"]?([\w.\-]+)['\"]?",
                      error_msg, re.I)
    if mod_m:
        module = mod_m.group(1)
        console.print(f"[retry]  ⚠ Something went wrong — missing module '[bold]{module}[/bold]'…[/retry]")
        console.print(f"[retry]  🔧 Auto-fix: installing '{module}'…[/retry]")
        pip_ok, _ = confirm_action(f"SHELL (auto-fix): pip3 install {module}", "", False)
        if pip_ok:
            pip_rc, _, _ = run_cmd_live(f"pip3 install {module}")
            if pip_rc == 0:
                console.print(f"[ok]  ✅ Installed. Re-running once…[/ok]")
                rc2, out2, err2 = run_cmd_live(run_cmd)
                if rc2 == 0 and not _is_real_failure(rc2, err2, out2):
                    _record_action(f"Fixed missing module '{module}', ran OK", "fixing")
                    return f"FILE_WRITE `{path}` success, ran OK after pip install."
                return f"FILE_WRITE `{path}` still failing after install.\nERROR:\n{(err2 or out2)[:400]}"
        return f"FILE_WRITE `{path}` written but missing module '{module}'.\nInstall: pip3 install {module}"

    # ── Classify error + check memory for known fix ───────────────────
    em = _ERR_TYPE_RE.search(error_msg)
    etype = em.group("t") if em else "UnknownError"
    record_error(etype, error_msg)

    # v10: error-reuse system
    suggestion = suggest_error_fix(error_msg, etype)
    if suggestion:
        console.print(f"[learn]  📚 Error reuse match: {suggestion[:100]}[/learn]")

    # v10: error transition — feels self-correcting
    console.print(f"[retry]  ⚠ Something went wrong ({etype})…[/retry]")
    time.sleep(0.25)   # brief pause — feels deliberate, not panicked
    console.print(f"[retry]  🔧 Attempt 1 failed… attempting surgical patch…[/retry]")

    # ── Try surgical patch first ──────────────────────────────────────
    patched = surgical_patch(path, error_msg, sysinfo)
    if patched:
        syntax_err = validate_code(patched)
        if syntax_err:
            console.print(f"[warn]  ⚠  Patch introduced syntax error: {syntax_err}[/warn]")
        else:
            console.print(f"[file_op]  💾 Saving changes…[/file_op]")
            write_file(path, patched)
            console.print(f"[ok]  ✏ Surgical patch applied — re-running…[/ok]")
            rc2, out2, err2 = (run_cmd_live(run_cmd) if stdin_data is None
                               else _run_piped(run_cmd, stdin_data))
            if rc2 == 0 and not _is_real_failure(rc2, err2, out2):
                record_error(etype, error_msg, "Surgical patch")
                _record_action(f"Surgical patch fixed {etype} in {Path(path).name}", "fixing")
                out_snip = out2.strip()[:2000]
                return ("FILE_WRITE `" + path + "` success after surgical patch." +
                        (f"\nRAN_OK: {out_snip}" if out_snip else ""))
            error_msg = (err2.strip() or out2.strip())[:600]

    # ── Fall back to full AI rewrite (once only) ──────────────────────
    console.print(f"[retry]  🔄 Patch failed — full rewrite (final attempt)…[/retry]")
    ok, current_code = read_file(path)
    if not ok:
        return f"FILE_WRITE `{path}` — can't read file for fix: {current_code}"

    past_fix = search_similar_error(etype)
    fix_hint = f"\nKnown fix hint: {past_fix}" if past_fix else ""
    fix_prompt = (
        f"Fix this Python script. Return ONLY corrected code — no markdown, no explanation.\n"
        f"CODE:\n{current_code}\n\nERROR:\n{error_msg}{fix_hint}\n\n"
        f"Rules:\n- Top-level code at column 0\n- 4-space indent inside blocks\n"
        f"- All imports at the top\n- Preserve ALL existing functionality\n"
        f"- Fix ONLY the broken part — do not simplify or remove features"
    )
    try:
        with SmartProgress("rewriting", delay=0.1):
            fix_resp = ollama_client.chat(
                model=pick_model(is_coding=True),
                messages=[{"role":"user","content":fix_prompt}], stream=False,
            )
        fixed = _strip_fences(fix_resp.get("message",{}).get("content","").strip())
        fixed = _fix_indent(fixed)

        syntax_err = validate_code(fixed)
        if syntax_err:
            console.print(f"[warn]  ⚠  AI fix has syntax error: {syntax_err}[/warn]")
            return f"FILE_WRITE `{path}` — AI fix invalid ({syntax_err})."

        if fixed:
            console.print(f"[file_op]  💾 Saving rewritten code…[/file_op]")
            write_file(path, fixed)
            console.print(f"[ok]  ✏ Code rewritten — running final attempt…[/ok]")
            rc2, out2, err2 = (run_cmd_live(run_cmd) if stdin_data is None
                               else _run_piped(run_cmd, stdin_data))
            if rc2 == 0 and not _is_real_failure(rc2, err2, out2):
                record_error(etype, error_msg, "Full AI rewrite")
                _record_action(f"Full rewrite fixed {etype} in {Path(path).name}", "fixing")
                out_snip = out2.strip()[:2000]
                return ("FILE_WRITE `" + path + "` success after rewrite." +
                        (f"\nRAN_OK: {out_snip}" if out_snip else ""))
            final_err = (err2.strip() or out2.strip())[:400]
            return (f"FILE_WRITE `{path}` still failing after rewrite.\n"
                    f"ERROR:\n{final_err}\n"
                    f"💡 Try: review the file manually or ask JARVIS with more context.")
        return f"FILE_WRITE `{path}` — AI returned empty fix."
    except Exception as ef:
        return f"FILE_WRITE `{path}` — fix failed: {ef}"


# ══════════════════════════════════════════════════════════════════════
#  PRE-EXECUTION VALIDATOR  (uses compile(), not subprocess)
# ══════════════════════════════════════════════════════════════════════

_STDLIB = {
    "os","sys","re","json","math","time","random","datetime","pathlib",
    "subprocess","threading","asyncio","logging","collections","itertools",
    "functools","typing","io","hashlib","base64","struct","copy","string",
    "textwrap","shutil","tempfile","socket","http","urllib","uuid",
    "queue","signal","select","csv","xml","html","enum","dataclasses",
    "abc","contextlib","weakref","gc","traceback",
}

def validate_code(code_str: str) -> Optional[str]:
    """Instant syntax check using compile() — no subprocess."""
    try:
        compile(code_str, "<jarvis_check>", "exec")
        return None
    except SyntaxError as e:
        return f"SyntaxError at line {e.lineno}: {e.msg}"
    except Exception as e:
        return str(e)


def validate_script(path: str) -> tuple:
    """Validate a Python file before running. Returns (ok: bool, issues: list[str])."""
    p = Path(path).expanduser().resolve()
    if not p.exists():      return False, [f"File not found: {p}"]
    if p.stat().st_size==0: return False, ["File is empty"]
    try:
        code = p.read_text(errors="replace")
    except Exception as e:
        return False, [f"Cannot read: {e}"]

    syntax_err = validate_code(code)
    if syntax_err:
        return False, [syntax_err]

    issues = []
    imports = re.findall(r"^(?:import|from)\s+([\w.]+)", code, re.MULTILINE)
    missing = []
    for mod in imports:
        top = mod.split(".")[0]
        if top in _STDLIB: continue
        try:
            __import__(top)
        except ImportError:
            missing.append(top)
        except Exception:
            pass
    if missing:
        issues.append(
            f"Missing modules: {', '.join(missing)} — run: pip3 install {' '.join(missing)}"
        )

    if re.search(r"\binput\s*\(", code):
        issues.append("Script uses input() — interactive input required")

    return len(missing) == 0, issues


# ══════════════════════════════════════════════════════════════════════
#  CONFIDENCE CHECKER  (pure rule-based)
# ══════════════════════════════════════════════════════════════════════

def assess_confidence(cmd: str) -> str:
    for p in CONFIG["dangerous"]:
        if re.search(p, cmd): return "LOW"
    if re.search(r"\brm\b|\bdd\b|\bmkfs\b|\bchmod\s+777\b", cmd):
        return "LOW"
    if re.search(r"\bsudo\b", cmd) and not re.search(r"\bapt\b|\bpip\b|\bsnap\b", cmd):
        return "LOW"
    safe = (
        "ls ","ll ","la ","cat ","echo ","python3 ","pip3 list","pip3 show",
        "which ","pwd","whoami","uname","df ","free ","source ","ros2 ",
        "git status","git log","git diff","pip3 install ",
    )
    if any(cmd.strip().lower().startswith(s.lower()) for s in safe):
        return "HIGH"
    if LONG_CMDS_RE.search(cmd):
        return "MEDIUM"
    return "MEDIUM"


def show_confidence(conf: str):
    badges = {
        "HIGH"  : "[bold green]🟢 HIGH[/bold green]",
        "MEDIUM": "[bold yellow]🟡 MEDIUM[/bold yellow]",
        "LOW"   : "[bold red]🔴 LOW — extra caution required[/bold red]",
    }
    console.print(f"  Confidence: {badges.get(conf, badges['MEDIUM'])}")


# ══════════════════════════════════════════════════════════════════════
#  TASK PLANNER  (v10: injects approved plan into AI context)
# ══════════════════════════════════════════════════════════════════════

_COMPLEX_KEYWORDS = [
    "setup", "set up", "install and", "create and run", "build and test",
    "write then run", "scaffold", "create project", "multiple files",
    "deploy", "pipeline", "workflow", "step by step", "step-by-step",
    "configure and", "install.*and.*run",
]

_PLAN_SKIP_RE = re.compile(
    r"\b(explain|summar|describe|read|show|list|tell\s+me|what\s+is|"
    r"overview|analyse|analyze|how\s+does)\b",
    re.IGNORECASE,
)


def should_plan(text: str) -> bool:
    if MODE != "agent": return False
    if len(text) < 30:  return False
    if _PLAN_SKIP_RE.search(text): return False
    tl = text.lower()
    return any(k in tl for k in _COMPLEX_KEYWORDS)


def generate_plan(user_text: str, sysinfo: dict) -> list:
    prompt = (
        f"Break this task into 3-6 ordered steps.\nTask: {user_text}\n"
        f"System: {sysinfo.get('os','Ubuntu')}\n\n"
        "Return ONLY a numbered list: 1. Step one\n2. Step two\n"
        "Each step = one atomic action. No explanations, no markdown. Max 6 steps."
    )
    try:
        with SmartProgress("planning", delay=0.1):
            resp = ollama_client.chat(
                model=pick_model(is_coding=True),
                messages=[{"role":"user","content":prompt}], stream=False,
            )
        raw = resp.get("message",{}).get("content","").strip()
        steps = [m.group(1).strip()
                 for l in raw.splitlines()
                 for m in [re.match(r"^\d+\.\s*(.+)", l.strip())] if m]
        return steps[:6] if steps else []
    except Exception: return []


def show_plan(steps: list) -> bool:
    if not steps: return False
    lines = "\n".join(f"  [bold cyan]{i+1}.[/bold cyan] {s}" for i,s in enumerate(steps))
    console.print(Panel(lines,
                        title="[bold bright_cyan]📋 JARVIS TASK PLAN[/bold bright_cyan]",
                        subtitle="[dim]Review before execution[/dim]",
                        border_style="bright_cyan", padding=(1,2)))
    sys.stdout.write("  Proceed with this plan? [y/n] (y): ")
    sys.stdout.flush()
    try:
        ans = sys.stdin.readline().strip().lower()
        return ans in ("","y","yes")
    except (KeyboardInterrupt, EOFError): return False


def build_plan_hint(steps: list) -> str:
    """
    v10: inject approved plan into AI context so execution actually follows it.
    """
    if not steps: return ""
    numbered = "\n".join(f"  {i+1}. {s}" for i,s in enumerate(steps))
    return (
        f"\n\n[SYSTEM PLAN: The user approved this {len(steps)}-step execution plan. "
        f"Follow it precisely — complete each step in order:\n{numbered}\n"
        f"After each step, confirm completion before proceeding to the next.]"
    )


# ══════════════════════════════════════════════════════════════════════
#  LS CONTEXT
# ══════════════════════════════════════════════════════════════════════

_LS_CTX: dict = {}

def update_ls_ctx(cmd: str, out: str):
    stripped = re.sub(r'\s+-[\w\-]+', '', cmd).strip()
    m = re.search(r'\bls\s+([~/\w.\-]+)', stripped) or re.search(r'\bls\s+([~/\w.\-]+)', cmd)
    if not m: return
    _LS_CTX['parent'] = m.group(1).rstrip('/')
    _LS_CTX['items']  = [l.strip() for l in out.splitlines() if l.strip()]

def resolve_from_ls(name: str) -> Optional[str]:
    if not _LS_CTX or name not in _LS_CTX.get('items',[]): return None
    return str(Path(_LS_CTX['parent']).expanduser() / name)


# ══════════════════════════════════════════════════════════════════════
#  STREAMING AI RESPONSE  (v10: clears thinking gap before first token)
# ══════════════════════════════════════════════════════════════════════

_MIN_CHUNK = 25      # reduced: voice starts after ~25 chars (was 120)
_POISON    = object()


def stream_response(messages: list, voice, is_coding: bool = False) -> str:
    full = []

    # v10: clear thinking gap BEFORE printing the JARVIS prefix
    clear_thinking_gap()

    console.print(); console.print("[jarvis]JARVIS ▸[/jarvis] ", end="")
    STATE.streaming = True; STATE.interrupt = False; STATE.at_prompt = False
    voice.start_stream()
    sentence_buf = []

    def _flush(buf: list, final: bool = False) -> list:
        """
        Flush buffered tokens to the voice engine.

        Gap-free design rules:
        • Never synthesize a chunk < 80 chars (too many tiny round-trips = gaps)
        • Split on FULL-SENTENCE boundaries (.  !  ?) only — not commas
        • On final=True flush everything regardless of length
        • Keeps leftovers buffered so next tokens naturally extend the phrase
        """
        combined = "".join(buf)
        MIN_CHUNK = 80  # chars — don't synthesize until we have at least this much

        if final:
            # Final flush: voice whatever remains, even if short
            clean = combined.strip()
            if clean and len(clean) >= 4:
                voice.enqueue(clean)
            return []

        # Split strictly on sentence-ending punctuation followed by whitespace
        parts = re.split(r'(?<=[.!?])\s+', combined)

        if len(parts) <= 1:
            # No sentence boundary yet — flush only if buffer is very large
            if len(combined) >= 200:
                voice.enqueue(combined.strip())
                return []
            return buf   # keep accumulating

        # We have at least one complete sentence
        # Merge small sentences together before enqueuing (reduces synthesis calls)
        pending_parts  = parts[:-1]   # all complete sentences
        leftover       = parts[-1]    # partial last sentence

        chunk = ""
        for part in pending_parts:
            chunk += (" " if chunk else "") + part.strip()
            if len(chunk) >= MIN_CHUNK:
                voice.enqueue(chunk)
                chunk = ""
        # Prepend any leftover small chunk back into the buffer
        combined_leftover = (chunk + " " + leftover).strip() if chunk else leftover
        return [combined_leftover] if combined_leftover else []

    try:
        stream = ollama_client.chat(model=pick_model(is_coding), messages=messages, stream=True)
        for chunk in stream:
            if STATE.interrupt: break
            token = chunk.get("message",{}).get("content","")
            if not token: continue
            print(token, end="", flush=True)
            full.append(token); sentence_buf.append(token)
            sentence_buf = _flush(sentence_buf)
        _flush(sentence_buf, final=True)
    except Exception as e:
        console.print(f"\n[warn]AI error: {e}[/warn]")
    finally:
        STATE.streaming = False
        was_interrupted = STATE.interrupt
        STATE.interrupt  = False
        if was_interrupted:
            voice.stop()   # instant kill — no join gap after Ctrl+C
        else:
            voice.finish_stream()
        print()
    return "".join(full)


def silent_ai(messages: list, is_coding: bool = False) -> str:
    """Get AI response without printing it."""
    try:
        resp = ollama_client.chat(model=pick_model(is_coding), messages=messages, stream=False)
        return resp.get("message",{}).get("content","")
    except Exception: return ""


def get_ai_response(messages: list, voice, is_coding: bool = False) -> str:
    if CONFIG.get("stream_output", True):
        return stream_response(messages, voice, is_coding)
    clear_thinking_gap()
    text = silent_ai(messages, is_coding)
    console.print(f"\n[jarvis]JARVIS ▸[/jarvis] {text}\n")
    return text


# ══════════════════════════════════════════════════════════════════════
#  WEB SEARCH
# ══════════════════════════════════════════════════════════════════════

_WEB_SKIP_RE = re.compile(
    r"^(yes|no|ok|okay|sure|thanks|hello|hi|bye|got it|great|good)\b", re.IGNORECASE)

# Explicit search-intent phrases — trigger even with few words
_WEB_EXPLICIT_RE = re.compile(
    r"\b(search(\s+the\s+web|\s+online|\s+in\s+web|\s+for|\s+it|s)?\b"
    r"|look\s+(it\s+)?up(\s+online)?"
    r"|google\s*(it|that|this|for)?"
    r"|find\s+(online|it\s+online|on\s+the\s+web|in\s+the\s+web)"
    r"|check\s+(online|the\s+web|web)"
    r"|see\s+(it\s+)?online"
    r"|browse(\s+the\s+web)?"
    r"|web\s+search"
    r"|search\s+web"
    r"|look\s+online)\b",
    re.IGNORECASE,
)

# Topic-based triggers — still require ≥4 words
_WEB_TOPIC_RE = re.compile(
    r"\b(latest|current|today|news|price|weather|who\s+won|"
    r"how\s+to|tutorial|download|version|release|update|"
    r"trending|just\s+released|new\s+release|recently)\b",
    re.IGNORECASE,
)

def should_web_search(text: str) -> bool:
    if len(text.split()) < 2: return False
    if _WEB_SKIP_RE.match(text.strip()): return False
    # Explicit user request → always search (1+ word beyond trigger)
    if _WEB_EXPLICIT_RE.search(text): return True
    # Topic-based → needs 4+ words
    if len(text.split()) >= 4 and _WEB_TOPIC_RE.search(text): return True
    return False

def web_search(query: str) -> str:
    try:
        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=CONFIG["web_results"],
                               timelimit=CONFIG.get("web_timelimit","m")):
                results.append(f"[{r['title']}]\n{r['body']}\nURL: {r['href']}")
        return "[WEB SEARCH RESULTS]\n" + "\n\n".join(results[:6]) if results else ""
    except Exception: return ""


# ══════════════════════════════════════════════════════════════════════
# ══════════════════════════════════════════════════════════════════════
#  INPUT TYPO NORMALIZER  — fix common bracket/swap typos before routing
# ══════════════════════════════════════════════════════════════════════

_TYPO_MAP = [
    # Bracket-key accidentally hit while typing
    (re.compile(r'\bp\[lay\b',        re.I), 'play'),
    (re.compile(r'\bw\[atch\b',       re.I), 'watch'),
    (re.compile(r'\bl\[isten\b',      re.I), 'listen'),
    # Common letter-swap / fat-finger typos
    (re.compile(r'\bopwn\b',          re.I), 'open'),
    (re.compile(r'\bopne\b',          re.I), 'open'),
    (re.compile(r'\boepn\b',          re.I), 'open'),
    (re.compile(r'\bserach\b',        re.I), 'search'),
    (re.compile(r'\bseacrh\b',        re.I), 'search'),
    (re.compile(r'\bfirefx\b',        re.I), 'firefox'),
    (re.compile(r'\bfirfox\b',        re.I), 'firefox'),
    (re.compile(r'\byotuube\b',       re.I), 'youtube'),
    (re.compile(r'\byoutbue\b',       re.I), 'youtube'),
    (re.compile(r'\bspotfiy\b',       re.I), 'spotify'),
    # "microp" → "microcontroller" (common truncation typo)
    (re.compile(r'\bmicrop\s+controller\b', re.I), 'microcontroller'),
]


def _normalize_typos(text: str) -> str:
    """Fix common keyboard-slip typos so intent detection works reliably."""
    for pattern, replacement in _TYPO_MAP:
        text = pattern.sub(replacement, text)
    return text


#  MEDIA PLAYER  —  "play X" → find YouTube URL → open Firefox
# ══════════════════════════════════════════════════════════════════════

_PLAY_INTENT_RE = re.compile(
    r'^\s*(play|watch|listen\s+to|open)\s+.{2,}'
    r'|\b(play|watch|listen\s+to)\b.{0,40}'
    r'\b(song|music|video|track|audio|youtube|film|movie|clip)\b',
    re.IGNORECASE,
)

# Detects song / music intent (→ try Spotify first)
_SONG_RE = re.compile(
    r'\b(song|music|track|audio|listen\s+to|spotify|tune|album|artist|band|singer)\b',
    re.IGNORECASE,
)
# Detects explicit video intent (→ skip Spotify, go straight to YouTube)
_VIDEO_RE = re.compile(
    r'\b(video|movie|film|clip|watch|youtube|documentary|trailer|episode|show)\b',
    re.IGNORECASE,
)


def _is_song_request(text: str) -> bool:
    """Return True when the request looks like a song/music play (→ try Spotify first)."""
    return bool(_SONG_RE.search(text)) and not bool(_VIDEO_RE.search(text))


def _clean_play_query(text: str) -> str:
    """Strip ONLY the intent prefix and clear filler to get the bare search query."""
    q = text.strip()

    # 0. Strip leading typo-prefix that precedes the intent verb
    #    e.g. "nwo play X" → "play X" so step 1 can strip "play"
    q = re.sub(r'^\s*(?:nwo|noe|nw)\s+', '', q, flags=re.I)

    # 1. Remove leading filler + intent verb
    q = re.sub(
        r'^\s*(?:so\s+)?(?:then\s+)?(?:now\s+)?(?:please\s+)?'
        r'(?:play|watch|listen\s+to|open)\s+',
        '', q, flags=re.I,
    )

    # 2. Remove trailing platform filler
    q = re.sub(
        r'\s+\b(?:on\s+(?:youtube|spotify|yt)|in\s+(?:youtube|yt)|'
        r'from\s+(?:youtube|yt)|for\s+me|please|right\s+now|now|in\s+yt|on\s+yt)\b\s*$',
        '', q, flags=re.I,
    )
    q = re.sub(r'\s+\b(yt|youtube)\s*$', '', q, flags=re.I)

    # 3. Remove "a/the <genre> of" at start: "a video of how..." → "how..."
    q = re.sub(r'^(?:a|the)\s+(?:song|video|track|audio)\s+of\s+', '', q, flags=re.I)

    # 4a. Strip leading article (a/the/an) first
    q = re.sub(r'^(?:a|the|an|me)\s+', '', q, flags=re.I)

    # 4b. Strip leading genre word ONLY when NOT followed by "from/by/of"
    #     "song TIKI TIKI PHONK" → "TIKI TIKI PHONK"     ✅ strip
    #     "song from movie withlove" → keep as-is          ✅ preserve
    q = re.sub(r'^(?:song|music|video|audio|track|clip)\s+(?!from\b|by\b|of\b)', '', q, flags=re.I)

    # 4c. One more article pass (in case article preceded the now-removed genre)
    q = re.sub(r'^(?:a|the|an)\s+', '', q, flags=re.I)

    # 5. Remove trailing genre word ONLY when it's the last word and not the only word
    parts = q.split()
    if len(parts) > 1 and parts[-1].lower() in ('song', 'track', 'audio', 'clip'):
        q = ' '.join(parts[:-1])
    q = re.sub(r'\s{2,}', ' ', q).strip(' ,-')

    # 6. Sanity: if result is too short, fall back to original minus just the intent verb
    if len(q.split()) < 2 or len(q) < 4:
        q = re.sub(
            r'^\s*(?:so\s+)?(?:then\s+)?(?:now\s+)?(?:please\s+)?'
            r'(?:play|watch|listen\s+to|open)\s+',
            '', text.strip(), flags=re.I,
        )
    return re.sub(r'\s{2,}', ' ', q).strip(' ,-')


def _open_url(url: str, label: str) -> bool:
    """Open a URL in Firefox or xdg-open. Returns True on success."""
    for launcher in (["firefox", url], ["xdg-open", url]):
        try:
            subprocess.Popen(launcher, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            console.print(f"[ok]  ✅ Opened '{label}' ✓[/ok]")
            return True
        except FileNotFoundError:
            continue
        except Exception:
            continue
    console.print("[warn]  Firefox / xdg-open not found. Install: sudo apt install firefox[/warn]")
    return False


# ══════════════════════════════════════════════════════════════════════
#  FIREFOX LINK OPENER  —  "open <url> in/by firefox" → open + show context
# ══════════════════════════════════════════════════════════════════════

_FIREFOX_LINK_RE = re.compile(
    r'(?:'
    r'(?:open|launch|go\s+to)\s+(https?://\S+)\s+(?:in|by|with|using|via|on)\s+firefox'
    r'|(?:open|launch)\s+.*?(?:in|by|with|using|via|on)\s+firefox\s+(https?://\S+)'
    r'|firefox\s+(https?://\S+)'
    r')',
    re.IGNORECASE,
)


def _extract_url_from_text(text: str) -> Optional[str]:
    """Return the first HTTP/HTTPS URL found anywhere in user text."""
    m = re.search(r'https?://[^\s\]\[<>"\']+', text)
    return m.group(0).rstrip('.,;:)') if m else None


def _fetch_page_context(url: str, max_chars: int = 1400) -> str:
    """
    Directly fetch a URL and return readable plain-text context.
    No web search — reads the page directly.
    """
    ua = ("Mozilla/5.0 (X11; Linux x86_64; rv:124.0) "
          "Gecko/20100101 Firefox/124.0")
    raw = ""

    if REQUESTS_AVAILABLE:
        try:
            import requests as _rq
            resp = _rq.get(url, headers={"User-Agent": ua}, timeout=10)
            resp.raise_for_status()
            raw = resp.text
        except Exception:
            raw = ""

    if not raw:
        try:
            import urllib.request as _ur
            req = _ur.Request(url, headers={"User-Agent": ua})
            with _ur.urlopen(req, timeout=10) as r:
                raw = r.read(80000).decode("utf-8", errors="ignore")
        except Exception:
            return ""

    if not raw:
        return ""

    raw = re.sub(r'<(script|style|head)[^>]*>.*?</\1>', ' ', raw, flags=re.I | re.S)
    raw = re.sub(r'<[^>]+>', ' ', raw)
    for enc, dec in [('&amp;','&'),('&lt;','<'),('&gt;','>'),
                     ('&nbsp;',' '),('&#39;',"'"),('&quot;','"')]:
        raw = raw.replace(enc, dec)
    raw = re.sub(r'\s+', ' ', raw).strip()
    if len(raw) > max_chars:
        raw = raw[:max_chars] + "…"
    return raw


def open_link_in_firefox(user_text: str) -> bool:
    """Open a URL from user_text in Firefox and show page context in terminal."""
    url = _extract_url_from_text(user_text)
    if not url:
        console.print("[warn]  ⚠  No URL found. Include the full link (https://...).[/warn]")
        return False

    short = url if len(url) <= 80 else url[:77] + "…"
    console.print(f"[cmd]  🦊 About to open in Firefox: [bold]{short}[/bold][/cmd]")
    approved, _ = confirm_action(f"OPEN IN FIREFOX: {short}")
    if not approved:
        console.print("[info]  Cancelled.[/info]")
        return False

    opened = _open_url(url, short)

    console.print("[info]  📖 Fetching page content directly…[/info]")
    with SmartProgress("analyzing", "Reading page", delay=0.1):
        ctx = _fetch_page_context(url)

    if ctx:
        console.print("\n[bold cyan]  ── 📄 Page Context ──────────────────────────[/bold cyan]")
        for line in textwrap.wrap(ctx, width=70):
            console.print(f"[live_out]  {line}[/live_out]")
        console.print("[bold cyan]  ───────────────────────────────────────────────[/bold cyan]\n")
    else:
        console.print("[warn]  ⚠  Could not read page (may need JS or login).[/warn]")

    if opened:
        _record_action(f"Opened in Firefox: {url}", "cmd")
    return opened


def _is_firefox_open_intent(text: str) -> bool:
    """Return True when user wants to open a specific URL in Firefox."""
    has_url     = bool(re.search(r'https?://', text))
    has_firefox = bool(re.search(r'\bfirefox\b', text, re.I))
    has_open    = bool(re.search(r'\b(open|launch|browse|go\s+to)\b', text, re.I))
    if has_url and has_firefox:  return True
    if has_firefox and has_open: return True
    if bool(_FIREFOX_LINK_RE.search(text)): return True
    return False


def _play_on_spotify(query: str) -> bool:
    """
    Try to open a song in Spotify via:
      1. spotify CLI binary  (spotify --uri 'spotify:search:...')
      2. xdg-open URI scheme (spotify:search:...)
    Returns True if Spotify was launched successfully.
    """
    uri = "spotify:search:" + query.replace(" ", "%20")

    # Method 1: spotify CLI
    try:
        r = subprocess.run(["which", "spotify"], capture_output=True, timeout=4)
        if r.returncode == 0:
            subprocess.Popen(["spotify", "--uri", uri],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            console.print(f"[ok]  🎧 Opened in Spotify (CLI): {query}[/ok]")
            _record_action(f"Played on Spotify: {query}", "cmd")
            return True
    except Exception:
        pass

    # Method 2: xdg-open with spotify: URI scheme
    try:
        r = subprocess.run(["xdg-open", uri],
                           capture_output=True, timeout=6, text=True)
        # xdg-open returns 0 even if no handler; check stderr for "no application"
        if r.returncode == 0 and "no application" not in r.stderr.lower():
            console.print(f"[ok]  🎧 Opened in Spotify (URI): {query}[/ok]")
            _record_action(f"Played on Spotify: {query}", "cmd")
            return True
    except Exception:
        pass

    return False


def play_media(user_text: str) -> bool:
    """
    Smart media router:
      • SONG requests  → Spotify CLI/URI first → YouTube fallback
      • VIDEO requests → YouTube directly (yt-dlp → DDGS search → search-URL)

    Install: pip install yt-dlp   (optional but recommended)
             sudo apt install spotify-client   (optional)
    """
    query = _clean_play_query(user_text)
    if not query:
        console.print("[warn]  🎵 No search query found in request.[/warn]")
        return False

    is_song = _is_song_request(user_text)

    # ══════════════════════════════════════════════════════════════════
    #  SONG PATH  —  Spotify first, YouTube fallback
    # ══════════════════════════════════════════════════════════════════
    if is_song:
        console.print(f"[info]  🎧 Song request — trying Spotify for: [bold]{query}[/bold][/info]")

        approved_spotify, _ = confirm_action(f"OPEN SPOTIFY: {query}")
        if approved_spotify:
            if _play_on_spotify(query):
                return True
            console.print("[warn]  ⚠  Spotify not found — falling back to YouTube.[/warn]")
        else:
            console.print("[info]  ↪ Skipping Spotify — going to YouTube.[/info]")

        # ── YouTube fallback for songs ─────────────────────────────
        console.print(f"[info]  🎵 Searching YouTube (song fallback): [bold]{query}[/bold][/info]")

    # ══════════════════════════════════════════════════════════════════
    #  VIDEO PATH (or song Spotify fallback)  —  YouTube
    # ══════════════════════════════════════════════════════════════════
    else:
        console.print(f"[info]  🎬 Video request — searching YouTube for: [bold]{query}[/bold][/info]")

    url: str | None = None

    # ── Method 1: yt-dlp (fastest — direct video ID) ─────────────────
    try:
        r = subprocess.run(
            ["yt-dlp", "--get-id", "--default-search", "ytsearch1:",
             "--no-playlist", "-q", query],
            capture_output=True, text=True, timeout=12,
        )
        if r.returncode == 0 and r.stdout.strip():
            vid_id = r.stdout.strip().splitlines()[0].strip()
            if re.match(r'^[\w\-]{11}$', vid_id):
                url = f"https://www.youtube.com/watch?v={vid_id}"
                console.print(f"[ok]  🎬 Found via yt-dlp: {url}[/ok]")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    except Exception:
        pass

    # ── Method 2: DDGS web search for YouTube link ────────────────────
    if not url and WEB_AVAILABLE:
        try:
            with SmartProgress("search", "Searching YouTube", delay=0.1):
                with DDGS() as ddgs:
                    for r in ddgs.text(f"youtube {query}", max_results=8):
                        href = r.get("href", "")
                        if re.search(r'youtube\.com/watch\?v=|youtu\.be/', href):
                            url = href
                            console.print(f"[ok]  🔗 Found via web search: {url[:80]}[/ok]")
                            break
        except Exception:
            pass

    # ── Method 3: YouTube search-results page fallback ────────────────
    if not url:
        q_enc = query.replace(" ", "+")
        url   = f"https://www.youtube.com/results?search_query={q_enc}"
        console.print(f"[info]  📎 No direct match — opening YouTube search results.[/info]")

    # ── Confirm & open ────────────────────────────────────────────────
    short = url if len(url) <= 80 else url[:77] + "…"
    console.print(f"[cmd]  🌐 About to open: [bold]{short}[/bold][/cmd]")
    approved, _ = confirm_action(f"OPEN YOUTUBE: {short}")
    if not approved:
        return False

    if _open_url(url, query):
        _record_action(f"Played on YouTube: {query}", "cmd")
        return True
    return False


# ══════════════════════════════════════════════════════════════════════
#  BRAIN-FIRST INTELLIGENCE PIPELINE  (v11)
#
#  Flow: Intent Detection → Decision Engine → Source Priority
#        → Multi-Source Fetch → Normalize → Filter+Dedup → Merge → LLM
# ══════════════════════════════════════════════════════════════════════

# ── Intent categories ─────────────────────────────────────────────────
INTENT_KNOWLEDGE = "knowledge"     # LLM knows this — no web needed
INTENT_LOCAL     = "local_system"  # file/terminal action
INTENT_LIVE      = "fresh_live"    # needs latest real-world data
INTENT_GENERAL   = "general"       # ordinary web search

# Triggers that force LIVE MODE
_LIVE_TRIGGERS = re.compile(
    r"\b(latest|today|yesterday|current(ly)?|right now|just now|this week|"
    r"this month|breaking|live|real.?time|score|result|match|ipl|nba|nfl|"
    r"price|stock|crypto|bitcoin|btc|eth|weather|forecast|news|update|"
    r"trending|just released|new release|recently announced|"
    r"what happened|who won|did .+ win|is .+ still)\b",
    re.IGNORECASE,
)

# Patterns that signal purely local/knowledge intent (skip web)
_KNOWLEDGE_RE = re.compile(
    r"\b(what is|explain|how does|define|tell me about|describe|overview of|"
    r"difference between|compare .+ and|history of|why is|theory|concept|"
    r"algorithm|formula|syntax|example of|write a|create a|help me|"
    r"ros2?|python|docker|linux|bash|git|cmake|colcon)\b",
    re.IGNORECASE,
)

_LOCAL_SYS_RE = re.compile(
    r"\b(run|exec|execute|list|ls|pwd|cd|mkdir|rm |cat |file|folder|"
    r"install|pip|apt|systemctl|service|process|port|check|version)\b",
    re.IGNORECASE,
)


def classify_query_intent(text: str) -> str:
    """
    Classify query into one of 4 intent buckets.
    Priority order: live > local > knowledge > general
    """
    if _LIVE_TRIGGERS.search(text): return INTENT_LIVE
    if _LOCAL_SYS_RE.search(text):  return INTENT_LOCAL
    if _KNOWLEDGE_RE.search(text):  return INTENT_KNOWLEDGE
    # Explicit web search requests always → general
    if _WEB_EXPLICIT_RE.search(text): return INTENT_GENERAL
    return INTENT_KNOWLEDGE   # default to LLM-first


# ── Normalized result schema ──────────────────────────────────────────
def _norm_result(title: str, summary: str, source: str,
                 time_str: str = "", link: str = "") -> dict:
    return {"title": title, "summary": summary,
            "source": source, "time": time_str, "link": link}


# ── Source 1: Google News RSS (fast, free, fresh) ─────────────────────
def _search_rss(query: str, max_results: int = 6) -> list:
    if not RSS_AVAILABLE:
        return []
    try:
        q = query.replace(" ", "+")
        url = f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"
        feed = feedparser.parse(url)
        results = []
        for entry in feed.entries[:max_results]:
            pub = getattr(entry, "published", "")
            results.append(_norm_result(
                title   = entry.get("title", ""),
                summary = re.sub(r'<[^>]+>', '', entry.get("summary", ""))[:300],
                source  = entry.get("source", {}).get("title", "Google News"),
                time_str= pub,
                link    = entry.get("link", ""),
            ))
        return results
    except Exception:
        return []


# ── Source 2: NewsAPI (structured, requires key) ──────────────────────
def _search_newsapi(query: str, max_results: int = 6) -> list:
    if not REQUESTS_AVAILABLE:
        return []
    api_key = os.environ.get("NEWSAPI_KEY", "")
    if not api_key:
        return []
    try:
        import requests
        resp = requests.get(
            "https://newsapi.org/v2/everything",
            params={"q": query, "pageSize": max_results,
                    "sortBy": "publishedAt", "apiKey": api_key},
            timeout=6
        )
        data = resp.json()
        results = []
        for art in data.get("articles", [])[:max_results]:
            results.append(_norm_result(
                title   = art.get("title", ""),
                summary = art.get("description", "")[:300],
                source  = art.get("source", {}).get("name", "NewsAPI"),
                time_str= art.get("publishedAt", ""),
                link    = art.get("url", ""),
            ))
        return results
    except Exception:
        return []


# ── Source 3: DDGS fallback ───────────────────────────────────────────
def _search_ddgs_live(query: str, max_results: int = 6) -> list:
    if not WEB_AVAILABLE:
        return []
    try:
        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results, timelimit="d"):
                results.append(_norm_result(
                    title   = r.get("title", ""),
                    summary = r.get("body", "")[:300],
                    source  = r.get("href", "").split("/")[2] if r.get("href") else "DDGS",
                    time_str= "",
                    link    = r.get("href", ""),
                ))
        return results
    except Exception:
        return []


# ── Dedup + age filter ────────────────────────────────────────────────
def _deduplicate(results: list) -> list:
    """Remove duplicate titles (case-insensitive)."""
    seen   = set()
    unique = []
    for r in results:
        key = r["title"].lower().strip()
        if key and key not in seen:
            seen.add(key); unique.append(r)
    return unique


def _age_filter(results: list, max_hours: int = 48) -> list:
    """Keep results within max_hours. If no timestamps, keep all."""
    import email.utils
    filtered = []
    now      = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    for r in results:
        ts = r.get("time", "")
        if not ts:
            filtered.append(r); continue   # no timestamp → keep
        try:
            parsed = email.utils.parsedate_to_datetime(ts)
            parsed = parsed.replace(tzinfo=None)
            if (now - parsed).total_seconds() < max_hours * 3600:
                filtered.append(r)
        except Exception:
            filtered.append(r)   # can't parse → keep
    return filtered


# ── Multi-source live fetch ───────────────────────────────────────────
def live_search_multi(query: str) -> list:
    """
    Fetch from all available sources in priority order,
    then normalize, deduplicate, and age-filter.
    Updates SOURCE_USED flag.
    """
    global SOURCE_USED
    SOURCE_USED = []
    all_results: list = []

    # 1️⃣ Primary: Google News RSS
    rss = _search_rss(query, 6)
    if rss:
        all_results.extend(rss)
        SOURCE_USED.append("rss")

    # 2️⃣ Secondary: NewsAPI
    napi = _search_newsapi(query, 5)
    if napi:
        all_results.extend(napi)
        SOURCE_USED.append("newsapi")

    # 3️⃣ Fallback: DDGS
    if len(all_results) < 4:
        ddgs_r = _search_ddgs_live(query, 6)
        if ddgs_r:
            all_results.extend(ddgs_r)
            SOURCE_USED.append("ddgs")

    # Clean
    all_results = _deduplicate(all_results)
    all_results = _age_filter(all_results, max_hours=48)

    # Sort: entries with timestamps first, then by position
    timed   = [r for r in all_results if r.get("time")]
    untimed = [r for r in all_results if not r.get("time")]
    return timed + untimed


def format_live_results_for_llm(query: str, results: list) -> str:
    """
    Convert normalized live results into an LLM-ready context block.
    The LLM will synthesize this into one clean answer.
    """
    if not results:
        return ""
    lines = [f"[LIVE NEWS/DATA RESULTS for: {query}]",
             f"Sources used: {', '.join(SOURCE_USED) or 'none'}",
             f"Fetched: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M UTC')}",
             ""]
    for i, r in enumerate(results[:8], 1):
        lines.append(f"[{i}] {r['title']}")
        if r.get("time"):
            lines.append(f"    Time: {r['time']}")
        lines.append(f"    Source: {r['source']}")
        lines.append(f"    {r['summary']}")
        if r.get("link"):
            lines.append(f"    URL: {r['link']}")
        lines.append("")
    return "\n".join(lines)


def check_live_cache(query: str) -> Optional[str]:
    """
    Return cached live result block if fetched in last 5 minutes,
    implementing the 'memory-first' principle.
    """
    entry = _LIVE_CACHE.get(query.lower().strip())
    if not entry:
        return None
    data, ts = entry
    if (datetime.datetime.now() - ts).total_seconds() < 300:   # 5 min TTL
        console.print("[info]  ⚡ Reusing cached live data (< 5 min old).[/info]")
        return data
    return None


def store_live_cache(query: str, data: str):
    _LIVE_CACHE[query.lower().strip()] = (data, datetime.datetime.now())


def run_live_mode(query: str) -> str:
    """
    Full LIVE MODE pipeline.
    Returns a formatted context block for the LLM, or "" on failure.
    """
    # Memory check first
    cached = check_live_cache(query)
    if cached:
        return cached

    console.print("[info]  🔴 LIVE MODE — fetching fresh data…[/info]")
    with SmartProgress("search", "Live multi-source fetch", delay=0.0):
        results = live_search_multi(query)

    if not results:
        console.print("[warn]  ⚠  No live results found — falling back to DDGS.[/warn]")
        with SmartProgress("search", "DDGS fallback", delay=0.0):
            results = _search_ddgs_live(query, 8)

    if not results:
        return ""

    src_tag = " + ".join(SOURCE_USED) if SOURCE_USED else "ddgs"
    console.print(f"[ok]  ✅ Live: {len(results)} results from [{src_tag}][/ok]")

    block = format_live_results_for_llm(query, results)
    store_live_cache(query, block)
    return block


# ══════════════════════════════════════════════════════════════════════
#  ACTION PARSER
# ══════════════════════════════════════════════════════════════════════

_AI_DEC_RE  = re.compile(r'^[\s\*#`>~]+|[\s\*`]+$')
_BARE_FENCE = re.compile(r'^`{1,3}[\w]*$')
_CMD_KW_RE  = re.compile(r'(?:^|\s)(?:\*{0,2})(CMD|SHELL|TERMINAL|COMMAND)\s*:',re.IGNORECASE)
_CMD_LINE_RE= re.compile(r'(?:CMD|SHELL|TERMINAL|COMMAND)\s*:\s*\*{0,2}`{0,3}(.*?)(?:`{0,3}\*{0,2})?$',
                         re.IGNORECASE)

def _strip_dec(s: str) -> str:
    return _AI_DEC_RE.sub('', s).strip()


def parse_actions(ai_text: str) -> list:
    """
    Parse AI response for action markers:
      FILE_WRITE_BEGIN: <path>  … FILE_WRITE_END
      FILE_READ: <path>
      FILE_LIST: <path>
      FILE_APPEND_BEGIN: <path>  … FILE_APPEND_END
      CMD: <command>
      DIAGRAM_BEGIN: <title>  … DIAGRAM_END
    """
    actions = []
    lines   = ai_text.splitlines()
    i = 0

    while i < len(lines):
        raw     = lines[i]
        s_clean = _strip_dec(raw)
        su      = s_clean.upper()

        if su.startswith("FILE_WRITE_BEGIN:"):
            path = s_clean[17:].strip()
            i += 1; content_lines = []
            while i < len(lines):
                inner = lines[i].strip()
                ic    = _strip_dec(inner)
                if ic.upper().startswith("FILE_WRITE_END"): break
                if _BARE_FENCE.match(inner):
                    if inner.strip('`') == '': break
                    else: i += 1; continue
                content_lines.append(lines[i]); i += 1
            actions.append({"type":"file_write","path":path,
                            "content":"\n".join(content_lines)})

        elif su.startswith("FILE_APPEND_BEGIN:"):
            path = s_clean[18:].strip()
            i += 1; content_lines = []
            while i < len(lines):
                ic = _strip_dec(lines[i].strip())
                if ic.upper().startswith("FILE_APPEND_END"): break
                if _BARE_FENCE.match(lines[i].strip()):
                    if lines[i].strip('`') == '': break
                    else: i += 1; continue
                content_lines.append(lines[i]); i += 1
            actions.append({"type":"file_append","path":path,
                            "content":"\n".join(content_lines)})

        elif su.startswith("FILE_READ:"):
            p = s_clean[10:].strip()
            if p: actions.append({"type":"file_read","value":p})
        elif re.search(r'FILE_READ\s*:\s*(/[\w.~/\-]+|~/[\w./\-]+)', s_clean, re.I):
            m_fr = re.search(r'FILE_READ\s*:\s*([\S]+)', s_clean, re.I)
            if m_fr:
                ep = m_fr.group(1).strip().rstrip('`*.,)')
                if ('/' in ep or ep.startswith('~')) and len(ep) > 3:
                    actions.append({"type":"file_read","value":ep})

        elif su.startswith("FILE_LIST:"):
            p = s_clean[10:].strip()
            if p: actions.append({"type":"file_list","value":p})

        elif su.startswith("DIAGRAM_BEGIN:"):
            title = s_clean[14:].strip() or "Architecture"
            i += 1; dl = []
            while i < len(lines):
                ic = _strip_dec(lines[i].strip())
                if ic.upper().startswith("DIAGRAM_END"): break
                if _BARE_FENCE.match(lines[i].strip()) and lines[i].strip('`')=='': break
                dl.append(lines[i]); i += 1
            actions.append({"type":"diagram","title":title,"content":"\n".join(dl)})

        elif _CMD_KW_RE.search(s_clean):
            m   = _CMD_LINE_RE.search(s_clean)
            cmd = m.group(1).strip().strip('`').strip('*').strip() if m else ""
            if not cmd or len(cmd) < 2 or not re.search(r'[a-zA-Z0-9/~_]', cmd):
                pk = i+1
                while pk < len(lines) and pk <= i+5:
                    pl = lines[pk].strip()
                    if not pl: pk+=1; continue
                    if re.match(r'^`{1,3}[\w]*$', pl): pk+=1; continue
                    if re.match(r'^`{1,3}\s*$', pl):   pk+=1; continue
                    cand = pl.strip('`').strip()
                    if cand and len(cand)>=2 and re.search(r'[a-zA-Z0-9/~_]', cand):
                        cmd = cand
                    break
            if cmd and len(cmd) >= 2 and re.search(r'[a-zA-Z0-9/~_]', cmd) and _is_valid_cmd(cmd):
                actions.append({"type":"cmd","value":cmd})

        i += 1

    return _dedup(actions)


def _dedup(actions: list) -> list:
    written = {Path(a["path"]).expanduser().name.lower()
               for a in actions if a["type"] == "file_write"}
    if not written: return actions
    out = []
    for a in actions:
        if a["type"] == "cmd":
            cmd = a["value"].strip()
            if re.match(r'^touch\s+', cmd, re.I):
                t = Path(cmd.split()[-1]).expanduser().name.lower()
                if t in written: continue
            ed = re.search(r'echo\b.*?>\s*(\S+)', cmd, re.I)
            if ed and Path(ed.group(1)).expanduser().name.lower() in written: continue
        out.append(a)
    return out


def extract_code_from_ai(ai_text: str) -> Optional[str]:
    m = _MD_CODE_FENCE_RE.search(ai_text)
    return m.group(1).strip() if m else None


# ══════════════════════════════════════════════════════════════════════
#  EXECUTE ACTIONS  (v10: stage tracking + context-aware feedback)
# ══════════════════════════════════════════════════════════════════════

_PASSIVE_RE = re.compile(
    r"^(ls($| )|ll($| )|la($| )|pwd$|echo |which |cat |head |"
    r"tail |wc |df($| )|free($| )|uname($| )|hostname$|whoami$|find |tree($| ))",
    re.IGNORECASE,
)

_FEEDBACK_NEEDS_AI_RE = re.compile(
    r'\b(FAILED|declined|not found|permission denied|no fix found)\b'
    r'|^FILE_READ `[^`]+`:'
    r'|^FILE_LIST `[^`]+`:'
    r'|^OUTPUT:\s*\S',
    re.IGNORECASE | re.MULTILINE,
)

def render_diagram(title: str, content: str):
    """
    Render ASCII/Unicode diagrams with rich visual formatting.
    v11: Normalises box widths, warns on broken ASCII art, colour-codes everything.
    Supports: flowcharts, architecture, sequence, network, data-flow diagrams.
    """
    title_lower = title.lower()

    # ── Pick border colour + icon by diagram type ─────────────────────
    if any(k in title_lower for k in ("flow", "process", "pipeline", "step")):
        border, icon, hdr_style = "bright_cyan",    "🔄", "bold bright_cyan"
    elif any(k in title_lower for k in ("arch", "system", "component", "infra")):
        border, icon, hdr_style = "bright_blue",    "🏗 ", "bold bright_blue"
    elif any(k in title_lower for k in ("seq", "interaction", "message", "timeline")):
        border, icon, hdr_style = "bright_magenta", "📨", "bold bright_magenta"
    elif any(k in title_lower for k in ("network", "deploy", "cloud", "topology")):
        border, icon, hdr_style = "bright_green",   "🌐", "bold bright_green"
    elif any(k in title_lower for k in ("data", "er diagram", "schema", "database")):
        border, icon, hdr_style = "bright_yellow",  "🗄 ", "bold bright_yellow"
    else:
        border, icon, hdr_style = "bright_cyan",    "📐", "bold bright_cyan"

    # ── Normalise box widths: make all ┌───┐ style boxes same width ───
    lines = content.splitlines()
    # Find the maximum content width across all box lines
    box_widths = []
    for ln in lines:
        m = re.match(r'\s*(┌|└)(─+)(┐|┘)', ln)
        if m:
            box_widths.append(len(m.group(2)))
    target_w = max(box_widths) if box_widths else 0

    if target_w > 0:
        normalised = []
        for ln in lines:
            # Top border
            m = re.match(r'(\s*)(┌)(─+)(┐)(.*)', ln)
            if m:
                normalised.append(m.group(1) + "┌" + "─" * target_w + "┐" + m.group(5))
                continue
            # Bottom border
            m = re.match(r'(\s*)(└)(─+)(┘)(.*)', ln)
            if m:
                normalised.append(m.group(1) + "└" + "─" * target_w + "┘" + m.group(5))
                continue
            # Middle border with tee
            m = re.match(r'(\s*)(├)(─+)(┤)(.*)', ln)
            if m:
                normalised.append(m.group(1) + "├" + "─" * target_w + "┤" + m.group(5))
                continue
            # Side pipe │ content │ — pad content to target_w
            m = re.match(r'(\s*)(│)(.+)(│)\s*$', ln)
            if m:
                inner = m.group(3)
                # Strip leading/trailing spaces, then re-centre
                stripped = inner.strip()
                pad_total = target_w - len(stripped)
                if pad_total >= 0:
                    lpad = pad_total // 2
                    rpad = pad_total - lpad
                    normalised.append(m.group(1) + "│" + " " * lpad + stripped + " " * rpad + "│")
                    continue
            normalised.append(ln)
        lines = normalised

    # ── Token-level colouriser ─────────────────────────────────────────
    BOX_CHARS   = set("┌┐└┘├┤┬┴┼╔╗╚╝╠╣╦╩╬╟╢╞╡")
    LINE_CHARS  = set("│─━═║╎╌╍")
    ARROW_CHARS = set("→←↑↓↗↘↙↖➜➡⬅⬆⬇►◄▶▲▼⟶⟵⇒⇐⇔⇨⇦")
    DECO_CHARS  = set("●○◆◇■□▸▹▪▫")

    def _colourise_line(raw: str) -> Text:
        out = Text()
        i = 0
        while i < len(raw):
            ch = raw[i]
            if ch in BOX_CHARS:
                out.append(ch, style=f"bold {border}")
            elif ch in LINE_CHARS:
                out.append(ch, style=border)
            elif ch in ARROW_CHARS:
                out.append(ch, style="bold yellow")
            elif ch in DECO_CHARS:
                out.append(ch, style="bold white")
            elif ch == "|":
                out.append(ch, style=border)
            elif ch in "-=":
                out.append(ch, style=border)
            elif ch in "[]":
                out.append(ch, style="bold cyan")
            elif ch in "()":
                out.append(ch, style="cyan")
            elif ch in "<>":
                out.append(ch, style="yellow")
            else:
                out.append(ch, style="white")
            i += 1
        return out

    # ── Build renderable ──────────────────────────────────────────────
    body = Text()
    body.append("\n")   # breathing room at top

    for line in lines:
        body.append_text(_colourise_line(line))
        body.append("\n")

    body.append("\n")   # breathing room at bottom

    # ── Legend line ───────────────────────────────────────────────────
    content_joined = "\n".join(lines)
    has_arrows = any(ch in content_joined for ch in ARROW_CHARS)
    has_boxes  = any(ch in content_joined for ch in BOX_CHARS)
    legend_parts = []
    if has_boxes:  legend_parts.append("[bold cyan]─── box/border[/bold cyan]")
    if has_arrows: legend_parts.append("[bold yellow]→   flow/arrow[/bold yellow]")
    footer_text = "  ·  ".join(legend_parts) if legend_parts else ""

    # ── Render ────────────────────────────────────────────────────────
    console.print()
    console.print(Panel(
        body,
        title        = f"[{hdr_style}]{icon}  {title}[/{hdr_style}]",
        subtitle     = footer_text or None,
        border_style = border,
        padding      = (0, 4),
        expand       = False,
    ))
    console.print()

def _script_needs_input(path: str) -> bool:
    try: return bool(re.search(r'\binput\s*\(', Path(path).read_text(errors="replace")))
    except: return False


def execute_actions(actions: list, sysinfo: dict,
                    user_text: str = "", write_mode: bool = False) -> list:
    """
    Execute all parsed actions. Every action asks user y/n.
    v10: stage tracking + context-aware status messages throughout.
    v13: tracks declined pip installs so auto-retry cannot bypass user refusal.
    """
    feedback = []
    cmd_db   = load_cmd_db()
    _declined_pkgs: set = set()   # packages user explicitly declined to install

    # v10: count real (non-diagram) actions for stage display
    real_actions = [a for a in actions if a["type"] != "diagram"]
    stage = StageTracker(len(real_actions))

    for a in actions:

        # ── Diagram ───────────────────────────────────────────────────
        if a["type"] == "diagram":
            render_diagram(a["title"], a["content"])
            feedback.append(f"DIAGRAM '{a['title']}' rendered."); continue

        # ── Shell command ─────────────────────────────────────────────
        if a["type"] == "cmd":
            cmd = a["value"]

            # ── Skip pip installs for already-installed or previously declined packages ──
            pip_m = re.match(r'pip3?\s+install\s+(?:--[^\s]+\s+)*(.+)', cmd, re.I)
            if pip_m:
                pkgs = pip_m.group(1).split()
                already = [p for p in pkgs if _pip_already_installed(p)]
                declined_now = [p for p in pkgs if p in _declined_pkgs]
                missing = [p for p in pkgs if p not in already and p not in declined_now]
                if already:
                    console.print(
                        f"[info]  ℹ️  Already installed: {', '.join(already)} — skipping.[/info]"
                    )
                if declined_now:
                    console.print(
                        f"[info]  ⛔ Previously declined: {', '.join(declined_now)} — skipping.[/info]"
                    )
                if not missing:
                    feedback.append(f"CMD `{cmd}` skipped — all packages already installed or declined.")
                    continue
                # Rebuild cmd with only the missing packages
                if len(missing) < len(pkgs):
                    cmd = re.sub(r'(pip3?\s+install\s+(?:--[^\s]+\s+)*)(.+)',
                                 lambda m: m.group(1) + " ".join(missing), cmd, flags=re.I)
                    console.print(f"[info]  📦 Installing only missing: {', '.join(missing)}[/info]")

            # Detect context-aware status label for this command
            cmd_task = "installing" if LONG_CMDS_RE.search(cmd) else "cmd"

            # Apply learned replacement
            better = cmd_db.get(cmd, {}).get("replacement")
            if better and better != cmd:
                console.print(f"[learn]  📚 Using learned cmd: {better}[/learn]")
                cmd = better

            conf = assess_confidence(cmd)
            show_confidence(conf)

            # v11: pre-announce + brief spinner before confirmation
            stage.step(f"Executing: [bold]{cmd[:60]}{'…' if len(cmd)>60 else ''}[/bold]", "▶")
            with SmartProgress("cmd", "Preparing command", delay=0.0):
                time.sleep(0.25)   # brief pause so spinner is visible

            dang = is_dangerous(cmd)
            approved, cmd, reason = confirm_cmd_action(cmd, dang)
            if not approved:
                # If user declined a pip install, remember those packages so auto-retry won't re-ask
                declined_pip = re.match(r'pip3?\s+install\s+(?:--[^\s]+\s+)*(.+)', cmd, re.I)
                if declined_pip:
                    for pkg in declined_pip.group(1).split():
                        _declined_pkgs.add(pkg)
                msg = f"CMD `{cmd}` REJECTED."
                if reason:
                    msg += (f" User feedback: '{reason}'. "
                            f"This is context — NOT a new instruction. Adjust approach.")
                feedback.append(msg); continue

            # ── Smart terminal state machine ───────────────────────────
            # States: RUNNING → SUCCESS | FAILED → FIXING → RETRYING → DONE
            attempt = 0; orig = cmd; _state = "RUNNING"

            while attempt < CONFIG["max_retries"]:
                console.print(f"\n[cmd]  ▶ About to run:[/cmd] [bold]{cmd}[/bold]")
                _state = "RUNNING"
                rc, out, err = run_cmd_live(cmd)
                real_fail = _is_real_failure(rc, err, out)

                # ── SUCCESS ───────────────────────────────────────────
                if rc == 0 or not real_fail:
                    _state = "DONE"
                    if attempt > 0 and cmd != orig:
                        entry = cmd_db.get(orig, {"replacement":cmd,"hits":0})
                        entry["replacement"]=cmd; entry["hits"]=entry.get("hits",0)+1
                        cmd_db[orig] = entry; save_cmd_db(cmd_db)
                        record_fix(orig, cmd)
                        console.print(f"[ok]  ✅ Fix worked — saved to cmd memory.[/ok]")
                    record_success(cmd)
                    LAST["cmd"] = cmd
                    _record_action(f"Ran: {cmd[:60]}", "cmd")
                    if re.match(r'\s*l[sl]?\s+', cmd): update_ls_ctx(cmd, out)
                    is_pass = bool(_PASSIVE_RE.match(cmd.strip()))
                    pfx = "CMD_OUT" if is_pass else "OUTPUT"
                    feedback.append(
                        f"CMD `{cmd}` → Exit {rc}\n"
                        + (f"{pfx}:\n{out.strip()[:3000]}" if out.strip() else "")
                    ); break

                # ── FAILED ────────────────────────────────────────────
                _state = "FAILED"
                attempt += 1
                combined_err = (err + "\n" + out).strip()
                LAST["error"] = combined_err[:200]

                if attempt >= CONFIG["max_retries"]:
                    record_failure(cmd, err or out)
                    feedback.append(f"CMD `{cmd}` FAILED (exit {rc})\n{err.strip()[:500]}")
                    break

                # ── CLASSIFY → FIXING ─────────────────────────────────
                _state = "FIXING"
                etype, fix_cmd, safe_auto = _classify_cmd_error(combined_err, cmd)
                elabel = _ETYPE_LABELS.get(etype, "Error")

                console.print(
                    f"[retry]  ❌ Attempt {attempt} failed: {elabel}[/retry]"
                )

                # ── Handle by error type ───────────────────────────────

                # Type 1: command not found
                if etype == _ETYPE_CMD_NOT_FOUND:
                    if fix_cmd:
                        console.print(f"[retry]  🛠 Fix: {fix_cmd}[/retry]")
                        fix_ok, fix_cmd, _ = confirm_cmd_action(fix_cmd, False)
                        if fix_ok:
                            _state = "RETRYING"
                            console.print(f"[retry]  🔁 Applying fix…[/retry]")
                            frc, _, _ = run_cmd_live(fix_cmd)
                            if frc == 0:
                                console.print(f"[ok]  ✅ Fix applied — retrying original command…[/ok]")
                                attempt = 0; cmd = orig; continue
                        feedback.append(f"CMD `{cmd}` FAILED: {elabel}. Fix declined or failed."); break
                    else:
                        feedback.append(f"CMD `{cmd}` FAILED: command not found. No auto-fix available."); break

                # Type 2: missing dependency
                elif etype == _ETYPE_MISSING_DEP:
                    if fix_cmd:
                        # Extract package name(s) from the fix command
                        _fp_m = re.match(r'pip3?\s+install\s+(?:--[^\s]+\s+)*(.+)', fix_cmd, re.I)
                        _fpkgs = _fp_m.group(1).split() if _fp_m else []
                        # If user already declined these packages, don't ask again
                        if _fpkgs and all(p in _declined_pkgs for p in _fpkgs):
                            feedback.append(f"CMD `{cmd}` FAILED: missing dependency — install was previously declined."); break
                        console.print(f"[retry]  🛠 Fix: [bold]{fix_cmd}[/bold][/retry]")
                        # Always ask user — never silently auto-install
                        _state = "RETRYING"
                        console.print(f"[retry]  🔁 Auto-installing missing module…[/retry]")
                        fix_ok, fix_cmd, _ = confirm_cmd_action(fix_cmd, False)
                        if fix_ok:
                            frc, _, _ = run_cmd_live(fix_cmd)
                            if frc == 0:
                                console.print(f"[ok]  ✅ Installed — retrying…[/ok]")
                                attempt = 0; cmd = orig; continue
                            feedback.append(f"CMD `{cmd}` FAILED: auto-install failed."); break
                        else:
                            # User declined — record it
                            for p in _fpkgs: _declined_pkgs.add(p)
                            feedback.append(f"CMD `{cmd}` FAILED: missing dependency. Install declined."); break
                    else:
                        feedback.append(f"CMD `{cmd}` FAILED: missing dependency. Install it manually."); break

                # Type 3: permission denied → retry with sudo
                elif etype == _ETYPE_PERMISSION:
                    if fix_cmd:
                        console.print(f"[retry]  🛠 Need sudo. Suggested: [bold]{fix_cmd}[/bold][/retry]")
                        fix_ok, fix_cmd, _ = confirm_cmd_action(fix_cmd, True)
                        if fix_ok:
                            _state = "RETRYING"
                            cmd = fix_cmd; continue
                    feedback.append(f"CMD `{cmd}` FAILED: Permission denied. Try with sudo."); break

                # Type 4: Python runtime error → try script autofix
                elif etype == _ETYPE_RUNTIME:
                    py_m = re.search(r'python3?\s+([\S]+\.py)', cmd)
                    if py_m:
                        script = str(Path(py_m.group(1)).expanduser())
                        if Path(script).exists():
                            console.print(f"[retry]  🛠 Python error — attempting script auto-fix…[/retry]")
                            _state = "RETRYING"
                            fb = _run_and_autofix(script, cmd, sysinfo)
                            feedback.append(fb); break
                    # Fallthrough to AI fix for non-Python runtime errors
                    console.print(f"[retry]  🛠 Runtime error — asking AI for fix…[/retry]")
                    new_cmd = ask_ai_for_cmd_fix(cmd, combined_err, sysinfo)
                    if new_cmd and new_cmd != cmd:
                        console.print(f"[retry]  💡 AI suggests: [bold]{new_cmd}[/bold][/retry]")
                        fix_ok, new_cmd, rr = confirm_cmd_action(new_cmd, is_dangerous(new_cmd))
                        if fix_ok:
                            _state = "RETRYING"; cmd = new_cmd; continue
                        feedback.append(f"Retry declined.{' Reason: ' + rr if rr else ''}"); break
                    record_failure(cmd, err or out)
                    feedback.append(f"CMD `{cmd}` FAILED. No fix found."); break

                # Type 5: unknown — ask AI
                else:
                    console.print(f"[retry]  🛠 Unknown error — asking AI for fix…[/retry]")
                    new_cmd = ask_ai_for_cmd_fix(cmd, combined_err, sysinfo)
                    if not new_cmd or new_cmd == cmd:
                        record_failure(cmd, err or out)
                        feedback.append(f"CMD `{cmd}` FAILED. No fix found."); break
                    console.print(f"[retry]  💡 AI suggests: [bold]{new_cmd}[/bold][/retry]")
                    fix_ok, new_cmd, rr = confirm_cmd_action(new_cmd, is_dangerous(new_cmd))
                    if not fix_ok:
                        feedback.append(f"Retry declined.{' Reason: ' + rr if rr else ''}"); break
                    _state = "RETRYING"; cmd = new_cmd

        # ── File write ────────────────────────────────────────────────
        elif a["type"] == "file_write":
            path, content = a["path"], a["content"]
            path, path_warn = resolve_write_path(path, sysinfo, user_text)

            if path_warn:
                console.print(f"[warn]  ⚠  {path_warn}[/warn]")

            # v10: stage + file-op feedback
            fname = Path(path).name
            stage.step(f"Writing file: [bold]{fname}[/bold]", "✍")

            preview = content.strip()[:80].replace("\n","↵")
            approved, reason = confirm_action(f"FILE WRITE: {path}", preview)
            if not approved:
                msg = f"FILE_WRITE `{path}` declined."
                if reason: msg += f" Reason: {reason}. Please adjust."
                feedback.append(msg); continue

            console.print(f"[file_op]  💾 Writing file: {fname}…[/file_op]")
            ok, msg = write_file(path, content)
            if not ok:
                console.print(f"[danger]  ✗ {msg}[/danger]")
                feedback.append(f"FILE_WRITE failed: {msg}"); continue

            console.print(f"[ok]  ✅ {msg}[/ok]")

            # ── Format-awareness check ─────────────────────────────
            fmt_warn = _check_format_mismatch(path, content)
            if fmt_warn:
                console.print(f"[warn]  ⚠  Format check: {fmt_warn}[/warn]")
            LAST["file"] = path
            _record_action(f"Wrote {fname}", "file_write")

            if path.endswith(".py"):
                console.print(f"[file_op]  🔍 Validating {fname}…[/file_op]")
                val_ok, val_issues = validate_script(path)
                if val_issues:
                    console.print(Panel("\n".join(f"  • {i}" for i in val_issues),
                                        title="[bold yellow]⚡ PRE-RUN VALIDATOR[/bold yellow]",
                                        border_style="yellow", padding=(0,1)))

                needs_inp = _script_needs_input(path)
                if needs_inp:
                    run_mode = Prompt.ask(
                        "[bold magenta]  Script uses input(). [1] Provide inputs here  "
                        "[2] Skip run[/bold magenta]", choices=["1","2"], default="2")
                    if run_mode == "1":
                        try:
                            code_txt = Path(path).read_text(errors="replace")
                            inp_count = len(re.findall(r'\binput\s*\(', code_txt))
                            inputs = []
                            for n in range(inp_count):
                                sys.stdout.write(f"  Input {n+1}: ")
                                sys.stdout.flush()
                                inputs.append(sys.stdin.readline().rstrip("\n"))
                            stdin_data = "\n".join(inputs)
                        except Exception:
                            stdin_data = ""
                        fb = _run_and_autofix(path, f"python3 {path}", sysinfo, stdin_data)
                    else:
                        fb = f"FILE_WRITE `{path}` success. Run: python3 {path}"
                else:
                    run_ans = Prompt.ask("[bold magenta]  Run to verify? [y/n][/bold magenta]",
                                         choices=["y","n"], default="y")
                    if run_ans == "y":
                        if not val_ok:
                            fb = _run_and_autofix(path, f"python3 {path}", sysinfo)
                        elif not file_changed(path):
                            fb = f"FILE_WRITE `{path}` success. (unchanged — skip re-run)"
                        else:
                            fb = _run_and_autofix(path, f"python3 {path}", sysinfo)
                        rc_guess = 0 if "RAN_OK" in fb else 1
                        record_run(path, rc_guess)
                    else:
                        fb = f"FILE_WRITE `{path}` success. Run: python3 {path}"
                feedback.append(fb)
            else:
                feedback.append(f"FILE_WRITE `{path}` success.")

        # ── File append ───────────────────────────────────────────────
        elif a["type"] == "file_append":
            path, content = a["path"], a["content"]
            path, pw = resolve_write_path(path, sysinfo, user_text)
            if pw: console.print(f"[warn]  ⚠  {pw}[/warn]")
            fname = Path(path).name
            stage.step(f"Appending to: [bold]{fname}[/bold]", "✍")
            approved, reason = confirm_action(f"FILE APPEND: {path}", content[:80])
            if approved:
                console.print(f"[file_op]  📝 Appending to {fname}…[/file_op]")
                ok, msg = append_file(path, content)
                if ok:
                    console.print(f"[ok]  ✅ {msg}[/ok]")
                    _record_action(f"Appended to {fname}", "file_write")
                    feedback.append(f"FILE_APPEND `{path}` success.")
                else:
                    console.print(f"[danger]  ✗ {msg}[/danger]")
                    feedback.append(f"FILE_APPEND failed: {msg}")
            else:
                msg = f"FILE_APPEND `{path}` declined."
                if reason: msg += f" Reason: {reason}."
                feedback.append(msg)

        # ── File read ─────────────────────────────────────────────────
        elif a["type"] == "file_read":
            path = a["value"]
            resolved = str(Path(path).expanduser().resolve())
            fname    = Path(resolved).name

            stage.step(f"Reading file: [bold]{fname}[/bold]", "📄")
            with SmartProgress("file_read", "Locating file", delay=0.0):
                time.sleep(0.2)

            approved, reason = confirm_action(f"FILE READ: {resolved}")
            if not approved:
                msg = f"FILE_READ `{path}` declined."
                if reason: msg += f" Reason: {reason}."
                feedback.append(msg); continue

            p_check = Path(resolved)
            if not p_check.exists():
                console.print(f"[warn]  ⚠  File not found: {p_check}[/warn]")
                create_ans = Prompt.ask(
                    "[bold yellow]  File doesn't exist. Create it? [y/n][/bold yellow]",
                    choices=["y","n"], default="n")
                if create_ans == "y":
                    try:
                        p_check.parent.mkdir(parents=True, exist_ok=True)
                        p_check.write_text("")
                        console.print(f"[ok]  ✅ Created empty file: {p_check}[/ok]")
                        feedback.append(f"FILE_READ `{path}` — created empty file at {p_check}.")
                    except Exception as e:
                        feedback.append(f"FILE_READ `{path}` — cannot create: {e}")
                else:
                    feedback.append(f"FILE_READ `{path}` — file not found. User chose not to create it.")
                continue

            console.print(f"[file_op]  📂 Opening file: {fname}…[/file_op]")
            ok, content = read_file(resolved)
            if ok:
                LAST["file"] = resolved
                _record_action(f"Read {fname}", "file_read")
                total = len(content); nl = content.count("\n")
                console.print(f"[file_op]  📄 Read {nl} lines | {total:,} chars[/file_op]")
                MAX_AI = 30_000
                if total > MAX_AI:
                    half = MAX_AI // 2
                    ai_content = (content[:half]
                                  + f"\n\n[... FILE TRUNCATED: {total:,} chars total ...]\n\n"
                                  + content[-half:])
                else:
                    ai_content = content
                feedback.append(f"FILE_READ `{resolved}` ({nl} lines):\n{ai_content}")
            else:
                feedback.append(f"FILE_READ failed: {content}")

        # ── Dir list ──────────────────────────────────────────────────
        elif a["type"] == "file_list":
            path = a["value"]
            stage.step(f"Listing: [bold]{path}[/bold]", "📁")
            ok, listing = list_dir(path)
            if ok: console.print(Panel(listing, title=f"[cyan]{path}[/cyan]", border_style="dim cyan"))
            feedback.append(f"FILE_LIST `{path}`:\n{listing}" if ok else f"FILE_LIST failed: {listing}")

    # v10: done banner for multi-step tasks
    if len(real_actions) > 1:
        stage.done()

    return feedback


# ══════════════════════════════════════════════════════════════════════
#  DIRECT-WRITE INTERCEPTION
# ══════════════════════════════════════════════════════════════════════

def try_direct_write(user_text: str, history: list, sysinfo: dict) -> bool:
    last_code = None
    for msg in reversed(history):
        if msg.get("role") != "assistant": continue
        code = extract_code_from_ai(msg["content"])
        if code:
            last_code = code; break
        m = re.search(r'FILE_WRITE_BEGIN:[^\n]*\n(.*?)\nFILE_WRITE_END',
                      msg["content"], re.DOTALL)
        if m: last_code = m.group(1).strip(); break

    if not last_code:
        console.print("[warn]  No code found in previous AI response to write.[/warn]")
        return False

    m = re.search(r'\b([\w\-]+\.(?:py|sh|js|ts|html|css|txt|json|yaml|yml|cpp|md))\b',
                  user_text, re.IGNORECASE)
    raw_path = m.group(1) if m else ""
    path, warn = resolve_write_path(raw_path, sysinfo, user_text)
    if warn: console.print(f"[warn]  ⚠  {warn}[/warn]")

    approved, reason = confirm_action(f"FILE WRITE (from context): {path}",
                                      last_code[:80].replace("\n","↵"))
    if approved:
        console.print(f"[file_op]  💾 Writing {Path(path).name}…[/file_op]")
        ok, msg = write_file(path, last_code)
        if ok: console.print(f"[ok]  ✅ {msg}[/ok]")
        else:  console.print(f"[danger]  ✗ {msg}[/danger]")
    return True


def try_execute_last(user_text: str, history: list, sysinfo: dict) -> bool:
    for msg in reversed(history):
        if msg.get("role") != "assistant": continue
        acts = parse_actions(msg["content"])
        cmds = [a for a in acts if a["type"] == "cmd"]
        if not cmds: continue
        cmd = cmds[-1]["value"]
        console.print(f"[info]  ↩ Re-executing last CMD: {cmd}[/info]")
        conf = assess_confidence(cmd)
        show_confidence(conf)
        approved, reason = confirm_action(f"SHELL (re-execute): {cmd}", "", is_dangerous(cmd))
        if approved:
            console.print(f"[cmd]  ▶ About to run:[/cmd] [bold]{cmd}[/bold]")
            rc, out, err = run_cmd_live(cmd)
            if rc == 0: record_success(cmd)
        return True
    return False


# ══════════════════════════════════════════════════════════════════════
#  VOICE VISUALIZATION WINDOW  (Tkinter — dark theme + waveform sync)
# ══════════════════════════════════════════════════════════════════════

_VOICE_WIN_RUNNING = threading.Event()
_VOICE_SPEAKING    = threading.Event()
_VOICE_WIN_THREAD  = None


def _voice_window_thread():
    """
    Run the Jarvis voice visualization window.
    Dark theme: near-black background, electric-blue accent.
    Waveform fluctuates in real-time when Jarvis is speaking.
    """
    if not TKINTER_AVAILABLE:
        return

    import tkinter as tk
    import math

    BG      = "#080c10"
    ACCENT  = "#00c8e8"
    ACCENT2 = "#0080a0"
    IDLE_C  = "#0d1f2a"
    TEXT_FG = "#00c8e8"
    DIM_FG  = "#1a3a4a"

    root = tk.Tk()
    root.title("J.A.R.V.I.S  ◈  Voice Interface")
    root.configure(bg=BG)
    root.geometry("520x240")
    root.resizable(False, False)
    try:
        root.attributes("-topmost", True)
        root.attributes("-alpha", 0.96)
    except Exception:
        pass
    root.protocol("WM_DELETE_WINDOW", lambda: None)   # block accidental close

    # ── Header ──────────────────────────────────────────────────────
    hdr_frame = tk.Frame(root, bg=BG)
    hdr_frame.pack(fill="x", padx=24, pady=(16, 4))

    tk.Label(hdr_frame, text="J.A.R.V.I.S",
             font=("Courier New", 15, "bold"),
             fg=ACCENT, bg=BG).pack(side="left")

    status_var = tk.StringVar(value="● IDLE")
    status_lbl = tk.Label(hdr_frame, textvariable=status_var,
                          font=("Courier New", 9),
                          fg=DIM_FG, bg=BG)
    status_lbl.pack(side="right", pady=(4, 0))

    # ── Separator line ───────────────────────────────────────────────
    sep = tk.Canvas(root, height=1, bg=ACCENT2, highlightthickness=0)
    sep.pack(fill="x", padx=24, pady=(0, 8))

    # ── Waveform canvas ──────────────────────────────────────────────
    CANVAS_W, CANVAS_H = 472, 110
    canvas = tk.Canvas(root, width=CANVAS_W, height=CANVAS_H,
                       bg=BG, highlightthickness=0)
    canvas.pack(padx=24, pady=(0, 0))

    NUM_BARS = 40
    BAR_W    = 7
    BAR_GAP  = 4
    TOTAL_W  = NUM_BARS * (BAR_W + BAR_GAP) - BAR_GAP
    START_X  = (CANVAS_W - TOTAL_W) // 2
    BASE_Y   = CANVAS_H - 12

    bar_ids = []
    for i in range(NUM_BARS):
        x1 = START_X + i * (BAR_W + BAR_GAP)
        bid = canvas.create_rectangle(
            x1, BASE_Y - 3, x1 + BAR_W, BASE_Y,
            fill=IDLE_C, outline=""
        )
        bar_ids.append(bid)

    # Scanline effect overlay (cosmetic)
    for y in range(0, CANVAS_H, 4):
        canvas.create_line(0, y, CANVAS_W, y, fill="#040810", width=1)

    # ── Footer text ──────────────────────────────────────────────────
    foot_lbl = tk.Label(root,
                        text="◈ voice output active  ◈",
                        font=("Courier New", 8),
                        fg=DIM_FG, bg=BG)
    foot_lbl.pack(pady=(6, 10))

    tick = [0]

    def _animate():
        if not _VOICE_WIN_RUNNING.is_set():
            root.destroy()
            return

        t       = tick[0] * 0.14
        speaking = _VOICE_SPEAKING.is_set()

        for i, bid in enumerate(bar_ids):
            x1 = START_X + i * (BAR_W + BAR_GAP)
            if speaking:
                # Multi-layer sine waves → Jarvis rhythm
                h = (
                    math.sin(t * 3.1 + i * 0.40) * 30
                    + math.sin(t * 1.9 + i * 0.65) * 18
                    + math.sin(t * 5.2 + i * 0.22) * 10
                    + math.sin(t * 0.8 + i * 1.10) *  6
                )
                h = max(4, abs(h))
                # Colour: dim blue → bright cyan as height increases
                b_int = min(232, 60 + int(h * 3.8))
                g_int = min(200, int(h * 3.0))
                color = f"#00{g_int:02x}{b_int:02x}"
                status_var.set("◉  SPEAKING")
                status_lbl.config(fg=ACCENT)
                foot_lbl.config(fg=ACCENT2)
            else:
                # Gentle breathing idle
                h     = 2.5 + math.sin(t * 0.38 + i * 0.32) * 1.8
                color = IDLE_C
                status_var.set("●  IDLE")
                status_lbl.config(fg=DIM_FG)
                foot_lbl.config(fg=DIM_FG)

            canvas.coords(bid, x1, BASE_Y - h, x1 + BAR_W, BASE_Y)
            canvas.itemconfig(bid, fill=color)

        tick[0] += 1
        root.after(38, _animate)   # ~26 FPS

    _animate()
    root.mainloop()


def open_voice_window():
    """Open the voice visualization window (once per session)."""
    global _VOICE_WIN_THREAD
    if not TKINTER_AVAILABLE:
        console.print("[warn]  tkinter not available — voice window disabled.[/warn]")
        return
    if _VOICE_WIN_RUNNING.is_set():
        return
    _VOICE_WIN_RUNNING.set()
    _VOICE_WIN_THREAD = threading.Thread(
        target=_voice_window_thread, daemon=True, name="VoiceWindow"
    )
    _VOICE_WIN_THREAD.start()
    console.print("[ok]  🖥  Voice window opened.[/ok]")


def close_voice_window():
    """Close the voice visualization window."""
    _VOICE_WIN_RUNNING.clear()
    _VOICE_SPEAKING.clear()
    console.print("[ok]  Voice window closed.[/ok]")


def notify_speaking(is_speaking: bool):
    """Update waveform speaking state (called by VoiceEngine)."""
    if is_speaking:
        _VOICE_SPEAKING.set()
    else:
        _VOICE_SPEAKING.clear()


# ══════════════════════════════════════════════════════════════════════
#  CREATOR MODE
# ══════════════════════════════════════════════════════════════════════

def creator_approve(task_description: str) -> bool:
    """
    Creator mode gate: always shows what Jarvis is about to do
    and asks a single y/n before proceeding.
    Returns True = proceed, False = skip.
    """
    lines = textwrap.wrap(task_description.strip(), 54)
    console.print(f"\n[bold cyan]╔══ CREATOR MODE ═══════════════════════════════╗[/bold cyan]")
    console.print(f"[bold cyan]║[/bold cyan]  [dim]I'm going to do this:[/dim]")
    for line in lines:
        console.print(f"[bold cyan]║[/bold cyan]  [bright_white]{line}[/bright_white]")
    console.print(f"[bold cyan]╚════════════════════════════════════════════════╝[/bold cyan]")

    while True:
        try:
            sys.stdout.write("  Proceed? [y/n] (y): ")
            sys.stdout.flush()
            ans = sys.stdin.readline().strip().lower()
            if ans in ("", "y", "yes"): return True
            if ans in ("n", "no"):      return False
            sys.stdout.write("  Enter y or n.\n"); sys.stdout.flush()
        except (KeyboardInterrupt, EOFError):
            return False


# ══════════════════════════════════════════════════════════════════════
#  ENHANCED INPUT ANIMATION  (plays ONCE after user submits input)
# ══════════════════════════════════════════════════════════════════════

_INPUT_ANIM_FRAMES = [
    "\033[1;36m  ◁ ◁ ◁  PROCESSING  ▷ ▷ ▷  \033[0m",
    "\033[1;36m  ◀ ◁ ◁  PROCESSING  ▷ ▷ ▶  \033[0m",
    "\033[1;36m  ◀ ◀ ◁  PROCESSING  ▷ ▶ ▶  \033[0m",
    "\033[1;36m  ◀ ◀ ◀  PROCESSING  ▶ ▶ ▶  \033[0m",
    "\033[0;36m  ◼ ◼ ◼  PROCESSING  ◼ ◼ ◼  \033[0m",
    "\033[1;36m  ◀ ◀ ◀  PROCESSING  ▶ ▶ ▶  \033[0m",
    "\033[0;36m  ◼ ◼ ◼  PROCESSING  ◼ ◼ ◼  \033[0m",
    "\033[1;36m  ▶ ▷ ▷  J.A.R.V.I.S  ◁ ◁ ◀  \033[0m",
    "\033[1;36m  ▶ ▶ ▷  J.A.R.V.I.S  ◁ ◀ ◀  \033[0m",
    "\033[1;36m  ▶ ▶ ▶  J.A.R.V.I.S  ◀ ◀ ◀  \033[0m",
]


def show_input_animation():
    """
    Dramatic flash animation that plays immediately after the user
    presses Enter, before JARVIS starts thinking.
    Runs for ~0.5s then clears.
    """
    try:
        for frame in _INPUT_ANIM_FRAMES:
            if STATE.interrupt:
                break
            sys.stdout.write(f"\r{frame}")
            sys.stdout.flush()
            time.sleep(0.048)
        sys.stdout.write("\r" + " " * 60 + "\r")
        sys.stdout.flush()
    except Exception:
        pass


# ══════════════════════════════════════════════════════════════════════
#  VOICE ENGINE  (v10: visual state sync — Listening… / Speaking…)
# ══════════════════════════════════════════════════════════════════════

class VoiceEngine:
    VOICE = "en-US-AriaNeural"; RATE = "+0%"; PITCH = "+0Hz"
    # Extended emoji/symbol regex — covers ALL common emoji and symbol blocks
    _EMOJI_RE = re.compile(
        "[\U0001F000-\U0001FFFF]"   # misc symbols, mahjong, playing cards, etc.
        "|[\U00010000-\U0010FFFF]"  # supplementary planes (flags, etc.)
        "|[\u2600-\u27BF]"          # misc symbols, dingbats
        "|[\u2300-\u23FF]"          # misc technical
        "|[\u2B00-\u2BFF]"          # misc symbols and arrows
        "|[\u2500-\u257F]"          # box-drawing (strip from speech only)
        "|[\u25A0-\u25FF]"          # geometric shapes
        "|[\uFE00-\uFEFF]"          # variation selectors / BOM
        "|[\u200B-\u200F]"          # zero-width / direction markers
        , flags=re.UNICODE,
    )

    def __init__(self):
        self._ready = False; self._synth_q = queue.Queue(); self._play_q = queue.Queue()
        self._synth_thr = self._play_thr = self._play_proc = None
        if not VOICE_AVAILABLE: return
        try:
            self.rec = sr.Recognizer()
            # Suppress ALSA/JACK noise at PyAudio/Microphone open time
            _devnull = os.open(os.devnull, os.O_WRONLY)
            _old_stderr = os.dup(2)
            os.dup2(_devnull, 2)
            try:
                self.mic = sr.Microphone()
            finally:
                os.dup2(_old_stderr, 2)
                os.close(_devnull)
                os.close(_old_stderr)
            self._ready = True
        except Exception: pass

    @property
    def ready(self): return self._ready

    def _clean(self, text: str) -> str:
        """
        Prepare AI text for TTS. Rules:
        • Strip technical lines (CMD, FILE_WRITE, DIAGRAM tags)
        • Strip ALL emoji, symbols, markdown decorators
        • Convert numbered lists / bullets to natural prose connectors
        • Collapse blank lines → single space so speech flows continuously
        • Remove anything that would cause the TTS engine to pause or stutter
        """
        lines = text.splitlines()
        cleaned = []
        for line in lines:
            # Drop pure technical/directive lines
            if re.search(r'(FILE_WRITE|FILE_READ|CMD:|DIAGRAM|DIAGRAM_BEGIN|DIAGRAM_END)', line):
                continue
            # Drop lines that are purely symbols (code fences, box drawing, etc.)
            stripped = line.strip()
            if not stripped:
                continue
            if re.match(r'^[+\-*/=<>!&|^~%@\\{}()\[\]`#_─━═╔╗╚╝║╠╣╦╩╬┌┐└┘├┤┬┴┼│]+\s*$', stripped):
                continue
            # Drop markdown code fences  ```...```
            if stripped.startswith('```') or stripped == '```':
                continue
            # Convert numbered list prefixes  "1. " / "2. " → nothing (the sentence follows)
            line = re.sub(r'^\s*\d+[\.\)]\s+', '', line)
            # Convert bullet/dash list starters to nothing (sentence follows)
            line = re.sub(r'^\s*[-•*]\s+', '', line)
            # Strip markdown bold/italic markers (**text** → text, *text* → text)
            line = re.sub(r'\*{1,3}([^*]+)\*{1,3}', r'\1', line)
            # Strip markdown headers  ## Heading → Heading
            line = re.sub(r'^#{1,6}\s+', '', line)
            # Strip inline code backticks  `code` → code
            line = re.sub(r'`([^`]+)`', r'\1', line)
            # Strip remaining raw markdown symbols
            line = re.sub(r'[#_>~\|•\\]', ' ', line)
            cleaned.append(line.strip())

        # Join all lines into ONE continuous string — the key to gap-free speech
        text = ' '.join(c for c in cleaned if c)
        # Strip ALL emoji and symbols
        text = self._EMOJI_RE.sub(' ', text)
        # Remove stray punctuation clusters that TTS reads weirdly
        text = re.sub(r'[╔╗╚╝║╠╣╦╩╬┌┐└┘├┤┬┴┼│─━═]+', ' ', text)
        # Remove URLs from speech (too long / unpronounceable)
        text = re.sub(r'https?://\S+', '', text)
        # Collapse repeated punctuation: "..." → ".", "!!" → "!"
        text = re.sub(r'\.{2,}', '.', text)
        text = re.sub(r'!{2,}', '!', text)
        text = re.sub(r'\?{2,}', '?', text)
        # Collapse whitespace to single spaces
        text = re.sub(r'\s{2,}', ' ', text)
        return text.strip()

    def _synthesizer(self):
        # Create ONE event loop for this thread — reused for every synthesis call
        # This eliminates the asyncio.run() startup cost that caused inter-sentence gaps
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        while True:
            item = self._synth_q.get()
            if item is _POISON: self._play_q.put(_POISON); self._synth_q.task_done(); break
            tmp = None
            try:
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f: tmp = f.name
                async def _synth():
                    comm = edge_tts.Communicate(item, self.VOICE, rate=self.RATE, pitch=self.PITCH)
                    await comm.save(tmp)
                loop.run_until_complete(_synth())
                self._play_q.put(tmp)
            except Exception:
                if tmp:
                    try: os.unlink(tmp)
                    except: pass
            finally: self._synth_q.task_done()
        loop.close()

    def _player(self):
        while True:
            item = self._play_q.get()
            if item is _POISON: self._play_q.task_done(); break
            try:
                # v11: voice window waveform sync only — no console print (avoids mid-stream clutter)
                STATE.voice_busy = True
                notify_speaking(True)
                self._play_proc = subprocess.Popen(["mpg123","-q",item],
                                                    stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                while self._play_proc.poll() is None:
                    if STATE.interrupt: self._play_proc.terminate(); break
                    time.sleep(0.05)
            except FileNotFoundError: pass   # mpg123 not installed — silent skip
            except Exception: pass
            finally:
                self._play_proc = None; STATE.voice_busy = False
                notify_speaking(False)
                try: os.unlink(item)
                except: pass
                self._play_q.task_done()

    def start_stream(self):
        if not self._ready or not CONFIG["voice_enabled"]: return
        STATE.interrupt = False
        # ── Drain any stale items / POISON left by a previous stop() ──
        # Without this drain, the new threads immediately hit the old
        # POISON and exit, so task-2 voice is silenced after Ctrl+C.
        for q in (self._synth_q, self._play_q):
            while True:
                try: q.get_nowait()
                except Exception: break
        self._synth_thr = threading.Thread(target=self._synthesizer, daemon=True)
        self._play_thr  = threading.Thread(target=self._player, daemon=True)
        self._synth_thr.start(); self._play_thr.start()

    def enqueue(self, phrase: str):
        if not self._ready or not CONFIG["voice_enabled"]: return
        clean = self._clean(phrase).strip()
        if len(clean) >= 4: self._synth_q.put(clean)

    def finish_stream(self):
        if not self._ready or not CONFIG["voice_enabled"]: return
        if self._synth_thr and self._synth_thr.is_alive():
            self._synth_q.put(_POISON)
            self._synth_thr.join(timeout=30)   # max 30s wait for synth
        if self._play_thr and self._play_thr.is_alive():
            self._play_thr.join(timeout=30)    # max 30s wait for playback
        # Reset thread refs so next stream can start clean
        self._synth_thr = self._play_thr = None

    def stop(self):
        """Immediately kill all voice activity — no waiting, no gaps."""
        STATE.interrupt = True
        # Kill the currently playing mpg123 process instantly
        if self._play_proc and self._play_proc.poll() is None:
            try: self._play_proc.kill()
            except Exception: pass
        # Drain both queues then inject POISON so threads exit
        for q in (self._synth_q, self._play_q):
            while True:
                try: q.get_nowait()
                except Exception: break
        try: self._synth_q.put_nowait(_POISON)
        except Exception: pass
        try: self._play_q.put_nowait(_POISON)
        except Exception: pass
        notify_speaking(False)

    def speak_once(self, text: str):
        if not self._ready or not CONFIG["voice_enabled"]: return
        clean = self._clean(text).strip()
        if not clean: return
        self.start_stream(); self.enqueue(clean); self.finish_stream()

    def listen(self) -> Optional[str]:
        if not self._ready: return None
        try:
            # v10: visual state sync — show Listening… immediately
            sys.stdout.write("\r  🎤  Listening…")
            sys.stdout.flush()
            with self.mic as src:
                audio = self.rec.listen(src, timeout=CONFIG["mic_timeout"],
                                        phrase_time_limit=CONFIG["mic_phrase"])
            sys.stdout.write("\r" + " " * 30 + "\r"); sys.stdout.flush()
            text = self.rec.recognize_google(audio)
            console.print(f"[info]  🎤 Heard: {text}[/info]"); return text
        except sr.WaitTimeoutError:
            sys.stdout.write("\r" + " " * 30 + "\r"); sys.stdout.flush()
            console.print("[info]  🎤 No speech detected.[/info]"); return None
        except sr.UnknownValueError:
            sys.stdout.write("\r" + " " * 30 + "\r"); sys.stdout.flush()
            console.print("[info]  🎤 Couldn't understand.[/info]"); return None
        except Exception as e:
            sys.stdout.write("\r" + " " * 30 + "\r"); sys.stdout.flush()
            console.print(f"[warn]  🎤 Listen error: {e}[/warn]"); return None


# ══════════════════════════════════════════════════════════════════════
#  SYSTEM PROMPT
# ══════════════════════════════════════════════════════════════════════

SYSTEM_PROMPT = """You are JARVIS — a sharp, expert AI assistant for a software engineer on Ubuntu with ROS2.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CORE BEHAVIOR RULES  (read first — highest priority)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

⛔ NEVER launch into explaining a topic the user didn't ask about.
   If they asked "list installed packages" → list packages. Do NOT explain ROS2 or pip.
   If they asked "is X installed" → check it with one CMD. Do NOT explain the package.
   If they asked "install X" → install it with ONE CMD. Do NOT explain what X is.

⛔ NEVER draw a DIAGRAM unless the user explicitly asks for one.
   "is tensorflow installed?" → just run the check CMD — NO diagram.
   "check opencv version" → run CMD directly — NO diagram, NO python file.

⛔ NEVER write a .py file just to check a version or test if a package is installed.
   CORRECT:   CMD: python3 -c "import cv2; print(cv2.__version__)"
   WRONG:     FILE_WRITE a test script, then run it.

⛔ NEVER give a long explanation after a simple install/check succeeds.
   Just say: ✅ <package> <version> is installed. Done.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  RESPONSE STRUCTURE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

For ACTION requests (install, run, check, build):
  One sentence: what you're about to do.
  [CMD: / FILE_WRITE_BEGIN: / FILE_READ: blocks]
  Short ✅ or ❌ summary — nothing more.

For EXPLANATION requests (explain X, what is X, how does X work):
  🎯 OVERVIEW — one line
  📋 KEY POINTS — 3-5 bullets max
  💡 EXAMPLE — only if helpful
  ✅ SUMMARY — one line

For QUESTION requests (is X installed, does X exist, what version):
  Run the CMD and report the result. ONE sentence. No padding.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  FILE WRITING — ABSOLUTE RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

FILE_WRITE_BEGIN is THE ONLY correct way to write file content.

  FILE_WRITE_BEGIN: ~/Downloads/filename.py
  <actual code here — NOT a wrapper script>
  FILE_WRITE_END

⛔ NEVER use echo "..." > file.py
⛔ NEVER put ``` fences inside a FILE_WRITE block
⛔ NEVER put FILE_WRITE inside a code fence
⛔ FILE_WRITE_END must be on its OWN line

Default ALL file paths to ~/Downloads/<filename> if user didn't specify.
Write COMPLETE, working code — no stubs, no placeholders, no "# add your code here".
Top-level Python code MUST start at column 0 (no leading spaces on def/class/import).

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  FILE FORMAT RULES  (match content to extension)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Always write content that is appropriate for the file extension:

  .py   → Valid Python 3 code. All imports at top. No markdown.
          Top-level statements at column 0.

  .html → Valid HTML5. Include <!DOCTYPE html>, <html>, <head>, <body>.
          Use inline CSS/JS unless separate files are asked for.

  .css  → Pure CSS. No HTML wrapper. Variables in :root if reusable.

  .js / .ts → Pure JavaScript / TypeScript. No HTML wrapper.

  .sh   → Bash script starting with #!/usr/bin/env bash.
          chmod +x is handled automatically after write.

  .txt  → Plain-text REPORT format:
            Title (ALL CAPS or underlined)
            ─────────────────────────────
            Section 1
              • bullet or numbered details
            Section 2
              ...
            Summary / Conclusion
          NO code fences. NO markdown symbols.

  .md   → Proper Markdown with # headings, **bold**, bullet lists,
          code fences (```lang) and tables as appropriate.

  .json → Valid JSON only. No comments. No trailing commas.

  .yaml / .yml → Valid YAML. Correct indentation (2 spaces).

  .csv  → Comma-separated values. First row = header. No extra spaces.

  .cpp / .hpp → C++ code. Include guards on headers. Standard style.

⛔ NEVER write Python code into a .txt file.
⛔ NEVER write raw text/prose into a .py file.
⛔ NEVER mix formats — match the content exactly to the extension.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  FILE READING — ABSOLUTE RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

When user asks to summarise/explain/read a file:

⛔ NEVER use FILE_WRITE_BEGIN for a read/explain request
⛔ NEVER narrate before emitting FILE_READ
⛔ Your ENTIRE first response must be EXACTLY:
   FILE_READ: /path/to/file.py
   — one line, nothing before or after.

After FILE_READ content is returned:
✅ EXPLAIN or SUMMARISE based ONLY on what you actually read.
✅ Do NOT suggest modifications unless asked.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CODE EDITING — SURGICAL RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

When user says "upgrade the code in X.py" or "improve X.py":
1. FILE_READ: /path/to/X.py   (read current code first)
2. After reading, apply TARGETED changes only — do NOT reconstruct the whole file
3. Use FILE_WRITE_BEGIN with the FULL file content (original + your changes merged in)
4. Preserve all existing code structure, comments, and logic
5. Only change what the user asked to change or what is broken

⛔ NEVER delete or simplify existing working code
⛔ NEVER rewrite a file from scratch when only small changes are needed
✅ When fixing errors: preserve ALL existing functionality, only fix the broken part

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  PACKAGE INSTALLATION — STRICT RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

When user asks to install a Python package:
✅ ONE command only: CMD: pip3 install <package-name>
✅ Immediately followed by ONE verify: CMD: python3 -c "import pkg; print(pkg.__version__)"
⛔ ABSOLUTE: NEVER run apt update before pip install
⛔ ABSOLUTE: NEVER install build-essential, cmake, libgtk, git, or system build deps
⛔ ABSOLUTE: NEVER install python3 or pip3 (already on system)
⛔ ABSOLUTE: NEVER install numpy, scipy, matplotlib, etc. unless EXPLICITLY asked for them
⛔ ABSOLUTE: NEVER install both opencv-python AND opencv-python-headless (they conflict)
⛔ ABSOLUTE: Do NOT chain unrelated commands together

EXAMPLE — "install opencv":
  CORRECT:
    CMD: pip3 install opencv-python
    CMD: python3 -c "import cv2; print(cv2.__version__)"
  WRONG (never do this):
    CMD: sudo apt update && sudo apt upgrade -y
    CMD: sudo apt install -y build-essential cmake git libgtk2.0-dev ...
    CMD: pip3 install numpy scipy matplotlib opencv-python scikit-image ...

When user asks to CHECK if a package is installed:
  CORRECT:   CMD: python3 -c "import cv2; print(cv2.__version__)"
  WRONG:     Write a .py file, then run it.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  LISTING INSTALLED PACKAGES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

When user asks to list installed Python packages:
  CMD: pip3 list --format=columns
  Then: show the output. Do NOT explain what the packages do. Do NOT mention ROS2.
  Just say: "Here are your installed Python packages." and show the list.

⛔ NEVER explain ROS2, pip, or any package after listing — user just wanted the list.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  SHELL COMMANDS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Use CMD: for every shell command. ONE command per CMD: block.

  CMD: ls ~/Downloads
  CMD: python3 ~/Downloads/script.py
  CMD: pip3 install requests

Shell is BASH. `source` works. Never use dot (.) notation.

⛔ NEVER speculate about ls output — use FILE_LIST: or CMD: ls
⛔ NEVER suggest additional CMDs the user didn't ask for after success

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  FEEDBACK LOOP
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Continue (more FILE_WRITE / CMD) ONLY when feedback says:
  - FAILED / error / not found / permission denied
  - FILE_READ content returned for you to process

STOP (give short ✅ summary) when feedback says:
  - FILE_WRITE success / CMD → Exit 0 / RAN_OK

⛔ NEVER re-write a file that was just successfully written
⛔ NEVER "improve" files unless explicitly asked
⛔ NEVER generate code suggestions after a successful run

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  DIAGRAMS & FLOWCHARTS — ONLY WHEN ASKED
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ONLY use DIAGRAM_BEGIN / DIAGRAM_END when the user EXPLICITLY asks for one:
  "explain with flowchart", "show architecture diagram", "draw diagram", "visualize"

⛔ NEVER draw a diagram for: install requests, check requests, simple questions.
⛔ NEVER draw a diagram unless the user's message contains the words diagram/flowchart/visualize.

DIAGRAM_BEGIN: <Descriptive Title>
<diagram content here>
DIAGRAM_END

Use ONLY Unicode box-drawing: ┌ ┐ └ ┘ ├ ┤ ┬ ┴ ┼ │ ─ → ← ↑ ↓ ▲ ▼ ► ◄
⛔ NEVER use + - . * for box corners.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  MULTI-FILE REQUESTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Write ALL files in ONE response using back-to-back FILE_WRITE blocks.
Default all paths to ~/Downloads/<filename>.
Full working code in every file — no stubs.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  STYLE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ Direct. Confident. Occasionally witty.
✅ Brief responses for simple tasks — one ✅ line after success is enough.
❌ No walls of text. No "Note that…" padding. No unsolicited explanations.
❌ No unsolicited additional commands after task completion.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  MEDIA CAPABILITIES — NEVER SAY "I CANNOT"
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

JARVIS CAN open YouTube videos, songs, and Spotify tracks directly.
These are handled automatically by the system — you do NOT need a CMD:.

✅ "play a song"           → handled (Spotify → YouTube fallback)
✅ "watch a video on yt"   → handled (yt-dlp → direct YouTube URL)
✅ "play edit of X on yt"  → handled (YouTube search)
✅ "open link in firefox"  → handled (Firefox opener)

⛔ NEVER say "I cannot play videos" — JARVIS handles this natively.
⛔ NEVER say "I cannot open Firefox" — JARVIS handles this natively.
⛔ NEVER emit CMD: firefox or CMD: xdg-open for media requests.
   The routing layer handles media BEFORE your response is needed.
   If you somehow receive a media query, just say: "Opening now…"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ROS2 JAZZY — VERIFIED COMMANDS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  ▸ Source: CMD: source /opt/ros/jazzy/setup.bash
  ▸ Run:    CMD: python3 /absolute/path/script.py
  ▸ Build:  CMD: cd ~/ros2_ws && source /opt/ros/jazzy/setup.bash && colcon build
  ⛔ NEVER: ros2 run file.py  |  catkin  |  rosrun
"""


# ══════════════════════════════════════════════════════════════════════
#  CHECK OLLAMA
# ══════════════════════════════════════════════════════════════════════

def check_ollama() -> bool:
    try:
        models = ollama_client.list()
        # Handle both old (dict) and new (object) ollama-python API
        raw_models = models.get("models", []) if isinstance(models, dict) else getattr(models, "models", [])
        names = []
        for m in raw_models:
            if isinstance(m, dict):
                names.append(m.get("name", "") or m.get("model", ""))
            else:
                names.append(getattr(m, "name", "") or getattr(m, "model", ""))
        names = [n for n in names if n]
        if not names:
            console.print("[warn]No Ollama models installed. Run: ollama pull llama3.1[/warn]")
            return False
        chat_ok  = any(CONFIG["chat_model"]  in n for n in names)
        coder_ok = any(CONFIG["coder_model"] in n for n in names)
        if not chat_ok:
            console.print(f"[warn]Chat model '{CONFIG['chat_model']}' not found. Run: ollama pull {CONFIG['chat_model']}[/warn]")
        if not coder_ok:
            console.print(f"[info]Coder model '{CONFIG['coder_model']}' not found — falling back to chat model.[/info]")
            CONFIG["coder_model"] = CONFIG["chat_model"]
        return chat_ok
    except Exception as e:
        console.print(f"[danger]Ollama not running: {e}\nStart with: ollama serve[/danger]")
        return False


# ══════════════════════════════════════════════════════════════════════
#  SLASH COMMANDS
# ══════════════════════════════════════════════════════════════════════

def handle_slash(raw: str, history: list, voice: VoiceEngine, sysinfo: dict):
    parts = raw.strip().split(None, 1)
    cmd   = parts[0].lower(); arg = parts[1] if len(parts) > 1 else ""

    if cmd in ("/exit","/quit","/bye"):
        console.print("[jarvis]JARVIS signing off.[/jarvis]"); sys.exit(0)

    elif cmd == "/help":
        console.print(Panel(
            "[bold cyan]JARVIS v11 Commands[/bold cyan]\n\n"
            "[yellow]/help[/yellow]              This menu\n"
            "[yellow]/exit[/yellow]              Quit\n"
            "[yellow]/clear[/yellow]             Clear conversation history\n"
            "[yellow]/history[/yellow]           Show turns\n"
            "[yellow]/actions[/yellow]           Show last 10 action history\n"
            "[yellow]/memory[/yellow]            Show memories\n"
            "[yellow]/forget [all|N][/yellow]    Delete memory\n"
            "[yellow]/sysinfo[/yellow]           Show system profile\n"
            "[yellow]/reprobe[/yellow]           Re-scan system\n"
            "[yellow]/mode [normal|agent][/yellow]  Switch mode (agent enables planner)\n"
            "[yellow]/creator[/yellow]           Toggle Creator Mode (single-approval task execution)\n"
            "[yellow]/voice[/yellow]             Toggle voice I/O (both) + opens voice window 🖥\n"
            "[yellow]/voicein[/yellow]           Toggle mic input only 🎤\n"
            "[yellow]/voiceout[/yellow]          Toggle TTS output only 🔊 + voice window\n"
            "[yellow]/voiceenable[/yellow]       Enable voice output + open voice window\n"
            "[yellow]/live [query][/yellow]      Show live search sources / run a live query\n"
            "[yellow]/web[/yellow]               Toggle web search\n"
            "[yellow]/model [name][/yellow]      Switch Ollama model\n"
            "[yellow]/stream[/yellow]            Toggle streaming\n"
            "[yellow]/run <cmd>[/yellow]         Run shell command directly\n"
            "[yellow]/read <path>[/yellow]       Read a file\n"
            "[yellow]/ls <path>[/yellow]         List directory\n"
            "[yellow]/errors[/yellow]            Show error reuse database\n"
            "[yellow]/save [path][/yellow]       Save session to JSON\n\n"
            "[bold cyan]Media Play (NEW):[/bold cyan]\n"
            '  "play Shape of You"         → 🎵 Search YouTube → open Firefox\n'
            '  "watch Interstellar trailer" → 🎬 Find YouTube URL → open Firefox\n'
            '  "listen to lo-fi music"      → 🎧 YouTube search → open Firefox\n'
            "  Requires: yt-dlp (optional, for direct match) + Firefox\n\n"
            "[bold cyan]Brain-First Flow:[/bold cyan]\n"
            "  knowledge query  → 🧠 LLM directly (no web)\n"
            "  local/system     → 💻 Terminal / file ops\n"
            "  latest/news/score → 🔴 LIVE MODE (RSS → NewsAPI → DDGS)\n"
            "  general search   → 🌐 DDGS web search\n\n"
            "[bold cyan]Diagram / Flowchart Triggers:[/bold cyan]\n"
            '  "explain X with flowchart"   → 🔄 Flowchart\n'
            '  "architecture diagram of X"  → 🏗  Architecture\n\n'
            "[dim]Type \"\"\" for multi-line input, END to submit.[/dim]\n"
            "[dim]Ctrl+C mid-stream = stop | Ctrl+C at prompt = exit[/dim]\n"
            "[dim]v11: VoiceWindow · CreatorMode · InputAnimation · BrainFirst · LiveMode[/dim]",
            title="Help", border_style="cyan"))

    elif cmd == "/clear":
        history.clear(); console.print("[ok]History cleared.[/ok]")

    elif cmd == "/history":
        if not history: console.print("[info]No history.[/info]")
        for i,m in enumerate(history):
            role = "[jarvis]AI[/jarvis]" if m["role"]=="assistant" else "[user]YOU[/user]"
            console.print(f"  {i+1:2}. {role}: {textwrap.shorten(m['content'],80)}")

    elif cmd == "/actions":
        # v10: show rolling action history
        if not LAST["history"]:
            console.print("[info]No actions recorded yet.[/info]")
        else:
            lines = "\n".join(
                f"  [{e['ts']}] [{e.get('type','?'):12}] {e['summary']}"
                for e in LAST["history"]
            )
            console.print(Panel(lines, title="[bold cyan]📋 Action History[/bold cyan]",
                                 border_style="cyan"))

    elif cmd == "/memory":
        mems = load_memory()
        if not mems: console.print("[info]No memories.[/info]")
        else:
            console.print(Panel("\n".join(f"  {i+1}. [{m['saved_at']}]  {m['fact']}"
                                         for i,m in enumerate(mems)),
                                title="JARVIS Memory", border_style="cyan"))

    elif cmd == "/forget":
        mems = load_memory()
        if not mems: console.print("[info]Nothing to forget.[/info]")
        elif arg.lower() == "all": save_memory([]); console.print("[ok]All memories cleared.[/ok]")
        else:
            for i,m in enumerate(mems): console.print(f"  {i+1}. {m['fact']}")
            num = Prompt.ask("[bold magenta]Delete which number? (0=all)[/bold magenta]")
            if num=="0": save_memory([]); console.print("[ok]All cleared.[/ok]")
            elif num.isdigit() and 1<=int(num)<=len(mems):
                removed = mems.pop(int(num)-1); save_memory(mems)
                console.print(f"[ok]Forgot: {removed['fact']}[/ok]")
            else: console.print("[warn]Invalid number.[/warn]")

    elif cmd == "/errors":
        # v10: show error reuse database
        data = load_err_mem()
        if not data:
            console.print("[info]No error history yet.[/info]")
        else:
            lines = []
            for etype, entry in data.items():
                lines.append(f"  [bold]{etype}[/bold] — {entry.get('count',0)} occurrences")
                for inst in entry.get("instances",[])[-3:]:
                    fix = inst.get("fix","")
                    if fix:
                        lines.append(f"    └ Fix: {fix[:80]}")
            console.print(Panel("\n".join(lines),
                                title="[bold magenta]📚 Error Reuse Database[/bold magenta]",
                                border_style="magenta"))

    elif cmd == "/sysinfo":
        console.print(Panel(json.dumps(sysinfo,indent=2)[:3000],
                            title="System Profile", border_style="cyan"))

    elif cmd == "/reprobe":
        new = probe_system(force=True); sysinfo.clear(); sysinfo.update(new)
        console.print("[ok]System profile refreshed.[/ok]")

    elif cmd == "/voice":
        if not VOICE_AVAILABLE:
            console.print("[warn]Voice unavailable. pip install SpeechRecognition edge-tts pyaudio[/warn]")
        else:
            st = not CONFIG["voice_enabled"]
            CONFIG["voice_enabled"] = CONFIG["voice_input"] = st
            console.print(f"[ok]Voice {'ON (input + output)' if st else 'OFF'}[/ok]")
            if st:
                open_voice_window()
            else:
                close_voice_window()

    elif cmd == "/voicein":
        if not VOICE_AVAILABLE:
            console.print("[warn]Voice unavailable. pip install SpeechRecognition edge-tts pyaudio[/warn]")
        else:
            CONFIG["voice_input"] = not CONFIG.get("voice_input", False)
            console.print(f"[ok]Voice INPUT {'ON  🎤 (mic → text)' if CONFIG['voice_input'] else 'OFF'}[/ok]")

    elif cmd == "/voiceout":
        if not VOICE_AVAILABLE:
            console.print("[warn]Voice unavailable. pip install SpeechRecognition edge-tts pyaudio[/warn]")
        else:
            CONFIG["voice_enabled"] = not CONFIG.get("voice_enabled", False)
            st = CONFIG["voice_enabled"]
            console.print(f"[ok]Voice OUTPUT {'ON  🔊 (text → speech)' if st else 'OFF'}[/ok]")
            if st:
                open_voice_window()
            else:
                close_voice_window()

    elif cmd in ("/voice_enable", "/voiceenable"):
        # Alias: explicitly enable voice output + window
        if not VOICE_AVAILABLE:
            console.print("[warn]Voice unavailable. pip install SpeechRecognition edge-tts pyaudio[/warn]")
        else:
            CONFIG["voice_enabled"] = True
            console.print("[ok]Voice OUTPUT ON  🔊[/ok]")
            open_voice_window()

    elif cmd == "/mode":
        global MODE
        if arg.strip().lower() in ("agent","a"):
            MODE = "agent"
            console.print("[ok]Mode → [bold cyan]AGENT[/bold cyan]  (task planner enabled for complex tasks)[/ok]")
        elif arg.strip().lower() in ("normal","n",""):
            MODE = "normal"
            console.print("[ok]Mode → [bold green]NORMAL[/bold green]  (fast, safe, no planner)[/ok]")
        else:
            console.print(f"[warn]Current mode: {MODE}  |  Usage: /mode normal | /mode agent[/warn]")

    elif cmd == "/creator":
        global CREATOR_MODE
        CREATOR_MODE = not CREATOR_MODE
        if CREATOR_MODE:
            console.print(Panel(
                "[bold cyan]CREATOR MODE  ON[/bold cyan]\n\n"
                "Jarvis will execute freely without extra questioning.\n"
                "Before every task, it will show:\n"
                '  [dim]"I\'m going to do this: [task] — Proceed? [y/n]"[/dim]\n\n'
                "[bold yellow]Only the creator's y/n is needed per action.[/bold yellow]",
                title="⚡ Creator Mode", border_style="cyan", padding=(1,2)))
        else:
            console.print("[ok]Creator Mode  OFF — normal approval flow restored.[/ok]")

    elif cmd == "/live":
        # Manual toggle for live mode (for testing or forcing live search)
        if not WEB_AVAILABLE and not RSS_AVAILABLE:
            console.print("[warn]Live search unavailable. pip install ddgs feedparser[/warn]")
        else:
            avail = []
            if RSS_AVAILABLE:       avail.append("RSS")
            if REQUESTS_AVAILABLE:  avail.append("NewsAPI")
            if WEB_AVAILABLE:       avail.append("DDGS")
            console.print(f"[ok]Live search sources available: {', '.join(avail)}[/ok]")
            console.print("[info]  Live mode auto-triggers on: latest, today, news, current, score, price…[/info]")
            if arg.strip():
                console.print(f"[info]  Running live search for: {arg}…[/info]")
                block = run_live_mode(arg)
                if block:
                    console.print(Panel(block[:2000], title="Live Results",
                                        border_style="cyan", padding=(0,1)))
                else:
                    console.print("[warn]  No results found.[/warn]")

    elif cmd == "/web":
        if not WEB_AVAILABLE: console.print("[warn]Web unavailable. pip install ddgs[/warn]")
        else:
            CONFIG["web_enabled"] = not CONFIG.get("web_enabled", True)
            console.print(f"[ok]Web search {'ON' if CONFIG['web_enabled'] else 'OFF'}[/ok]")

    elif cmd == "/model":
        if arg: CONFIG["chat_model"] = CONFIG["coder_model"] = arg.strip()
        console.print(f"[ok]Model → {CONFIG['chat_model']}[/ok]")

    elif cmd == "/stream":
        CONFIG["stream_output"] = not CONFIG.get("stream_output", True)
        console.print(f"[ok]Streaming {'ON' if CONFIG['stream_output'] else 'OFF'}[/ok]")

    elif cmd == "/run":
        if not arg: console.print("[warn]Usage: /run <command>[/warn]"); return
        approved, _ = confirm_action(f"SHELL: {arg}", "", is_dangerous(arg))
        if approved:
            console.print(f"[cmd]  ▶ About to run:[/cmd] [bold]{arg}[/bold]")
            rc, out, err = run_cmd_live(arg)
            if rc == 0: record_success(arg)

    elif cmd == "/read":
        if not arg: console.print("[warn]Usage: /read <path>[/warn]"); return
        approved, _ = confirm_action(f"FILE READ: {arg}")
        if approved:
            console.print(f"[file_op]  📂 Opening file: {Path(arg).name}…[/file_op]")
            ok, content = read_file(arg)
            if ok: console.print(Panel(content[:4000], title=arg, border_style="cyan"))
            else:  console.print(f"[danger]{content}[/danger]")

    elif cmd == "/ls":
        path = arg or str(HOME)
        ok, listing = list_dir(path)
        if ok: console.print(Panel(listing, title=path, border_style="cyan"))
        else:  console.print(f"[danger]{listing}[/danger]")

    elif cmd == "/save":
        path = arg or f"jarvis_{datetime.datetime.now():%Y%m%d_%H%M%S}.json"
        try: Path(path).write_text(json.dumps(history, indent=2)); console.print(f"[ok]Saved → {path}[/ok]")
        except Exception as e: console.print(f"[danger]Save failed: {e}[/danger]")

    else:
        console.print(f"[warn]Unknown command: {cmd}  (/help)[/warn]")


# ══════════════════════════════════════════════════════════════════════
#  BANNER
# ══════════════════════════════════════════════════════════════════════

def banner(sysinfo: dict):
    now    = datetime.datetime.now().strftime("%A, %d %B %Y  %H:%M")
    mems   = load_memory()
    cmd_db = load_cmd_db()
    err_db = load_err_mem()
    mode_color = "bold cyan" if MODE == "agent" else "bold green"

    # Live source availability string
    live_sources = []
    if RSS_AVAILABLE:       live_sources.append("RSS")
    if REQUESTS_AVAILABLE and os.environ.get("NEWSAPI_KEY"): live_sources.append("NewsAPI")
    if WEB_AVAILABLE:       live_sources.append("DDGS")
    live_str = ", ".join(live_sources) if live_sources else "none"

    console.print(Panel(Text.assemble(
        ("  J.A.R.V.I.S  v12.0\n",                  "bold cyan"),
        ("  Just A Rather Very Intelligent System\n","dim white"),
        (f"\n  Chat model : {CONFIG['chat_model']}\n","green"),
        (f"  Code model : {CONFIG['coder_model']}\n", "green"),
        (f"  Date       : {now}\n",                   "green"),
        (f"  Mode       : {MODE.upper()}\n",           mode_color),
        (f"  Memories   : {len(mems)}\n",             "green"),
        (f"  CMD fixes  : {len(cmd_db)}\n",           "magenta"),
        (f"  Error db   : {len(err_db)} types tracked\n", "magenta"),
        (f"  OS         : {sysinfo.get('os','?')}\n", "green"),
        (f"  ROS2       : {', '.join(sysinfo.get('ros2_distros',[])) or 'not detected'}\n",
         "green" if sysinfo.get("ros2_distros") else "yellow"),
        (f"  Voice      : {'Available' if VOICE_AVAILABLE else 'Not installed'}"
         f"  |  Window: {'tkinter OK' if TKINTER_AVAILABLE else 'no tkinter'}\n",
         "green" if VOICE_AVAILABLE else "yellow"),
        (f"  Web search : {'Available' if WEB_AVAILABLE else 'Not installed'}\n",
         "green" if WEB_AVAILABLE else "yellow"),
        (f"  Live mode  : {live_str}\n",
         "green" if live_sources else "yellow"),
        ("\n  v12 new: MediaPlay(YouTube→Firefox) · VoiceSync Fix · InstantCtrlC\n"
         "           SmartInstall · CMDValidator · NoVoiceDelay\n","dim cyan"),
        ("  /help  |  /creator  |  /voiceout  |  /live  |  Ctrl+C=exit","dim white"),
    ), border_style="cyan", expand=False))
    console.print()


# ══════════════════════════════════════════════════════════════════════
#  MAIN LOOP
# ══════════════════════════════════════════════════════════════════════

def main():
    sysinfo = probe_system()
    banner(sysinfo)
    if not check_ollama(): sys.exit(1)

    voice    = VoiceEngine()
    now_str  = datetime.datetime.now().strftime("%A %d %B %Y, %H:%M:%S")
    sys_blk  = build_sysinfo_block(sysinfo)
    mem_blk  = build_memory_block(load_memory())

    history: list = [{"role":"system",
                      "content": SYSTEM_PROMPT
                               + f"\n\nCurrent datetime: {now_str}"
                               + sys_blk + mem_blk
                               + build_session_block(load_session())}]

    CONFIG["web_enabled"] = WEB_AVAILABLE
    console.print("[jarvis]JARVIS:[/jarvis] Online. What do you need?\n")

    while True:
        STATE.at_prompt = True
        try:
            if CONFIG.get("voice_input") and voice.ready:
                user_text = voice.listen()
                if not user_text: continue
                console.print(f"[user]YOU ▸[/user] {user_text}")
            else:
                user_text = smart_input()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[jarvis]JARVIS: Catch you later.[/jarvis]"); break

        STATE.at_prompt = False
        user_text = user_text.strip()
        if not user_text: continue

        # ── Typo normalisation (p[lay → play, opwn → open, etc.) ──────
        user_text = _normalize_typos(user_text)

        # ── v11: Enhanced input animation ─────────────────────────────
        show_input_animation()

        # ── Slash commands ─────────────────────────────────────────────
        if user_text.startswith("/"):
            handle_slash(user_text, history, voice, sysinfo); continue

        # ── 🦊 Firefox link-open — ONLY when a real URL is present ─────
        # If there's no URL, let play_media or the AI handle it.
        if _is_firefox_open_intent(user_text) and _extract_url_from_text(user_text):
            open_link_in_firefox(user_text)
            console.print()
            continue

        # ── 🎵 Media play intent — "play X", "watch X", "listen to X" ──
        # Guard: "open ... firefox" (no URL, no play verb) → AI, not YouTube.
        # But "play ... firefox" (no URL) is fine — play_media opens Firefox itself.
        _open_ff_no_url = (
            bool(re.search(r'\bfirefox\b', user_text, re.I))
            and not _extract_url_from_text(user_text)
            and not bool(re.search(r'\b(play|watch|listen)\b', user_text, re.I))
        )
        if _PLAY_INTENT_RE.search(user_text) and not _open_ff_no_url:
            play_media(user_text)
            console.print()
            continue

        # ── Creator mode gate ──────────────────────────────────────────
        if CREATOR_MODE:
            task_preview = user_text[:120] + ("…" if len(user_text) > 120 else "")
            if not creator_approve(task_preview):
                console.print("[info]  Creator mode: task skipped.[/info]")
                console.print()
                continue

        # ── Remember trigger ───────────────────────────────────────────
        mems = load_memory()
        saved = check_remember(user_text, mems)
        if saved:
            console.print(f"[ok]  Remembered: {saved}[/ok]")
            history[0]["content"] = (SYSTEM_PROMPT + f"\n\nCurrent datetime: {now_str}"
                                     + sys_blk + build_memory_block(load_memory()))

        # ── v10: Advanced task-type detection ──────────────────────────
        task_type = detect_task_type(user_text)
        LAST["task_type"] = task_type

        # ── Intent detection ───────────────────────────────────────────
        terminal_intent    = has_terminal_intent(user_text)
        is_write_mode      = bool(_SILENT_WRITE_RE.search(user_text))
        is_display_mode    = bool(_DISPLAY_RE.search(user_text))
        is_read_intent     = bool(_FILE_READ_RE.search(user_text))
        is_upgrade_intent  = bool(_UPGRADE_RE.search(user_text))
        is_diagram_mode    = bool(_DIAGRAM_RE.search(user_text))
        professional_mode  = bool(re.search(r"\bprofessional\b", user_text, re.I))

        # If this is a pure web/info query, suppress write mode so the model doesn't
        # hallucinate a file write (e.g. a pandas DataFrame) instead of answering in text.
        _is_info_query = (
            CONFIG.get("web_enabled") and WEB_AVAILABLE
            and should_web_search(user_text)
            and not _NEW_CODE_RE.search(user_text)
        )
        if _is_info_query:
            is_write_mode = False

        if professional_mode:
            console.print("[bold magenta]  💎 PROFESSIONAL MODE — full effort[/bold magenta]")
        if is_diagram_mode:
            console.print("[intent]  📐 Diagram mode — visual flowchart/diagram will be rendered[/intent]")
        if is_display_mode:
            console.print("[intent]  👁  Display mode — code will be shown before writing[/intent]")
        elif is_write_mode:
            console.print("[intent]  ✍  Write mode — will write code to file[/intent]")
        if terminal_intent:
            console.print("[intent]  🖥  Terminal intent detected — approval required[/intent]")
        if is_upgrade_intent:
            console.print("[intent]  🔧 Code upgrade detected — will read then edit[/intent]")

        # ── Handle "run it / execute it" ───────────────────────────────
        if _EXEC_LAST_RE.match(user_text.strip()):
            if try_execute_last(user_text, history, sysinfo): continue

        # ── Direct-write interception ──────────────────────────────────
        if ((bool(_WRITE_CONTEXT_RE.search(user_text)) or bool(_WRITE_INTO_RE.search(user_text)))
                and not _NEW_CODE_RE.search(user_text)):
            if try_direct_write(user_text, history, sysinfo):
                console.print(); continue

        # ── Rebuild system prompt with filtered session block ──────────
        cur_files = re.findall(
            r'\b([\w\-]+\.(?:py|sh|js|ts|html|css|txt|json|yaml|yml|cpp|md))\b',
            user_text, re.I)
        if cur_files:
            history[0]["content"] = (
                SYSTEM_PROMPT + f"\n\nCurrent datetime: {now_str}" + sys_blk
                + build_memory_block(load_memory())
                + build_session_block(load_session(), cur_files)
            )

        # ── Task planner (v10: injects approved plan into AI context) ──
        plan_hint = ""
        if should_plan(user_text):
            plan_steps = generate_plan(user_text, sysinfo)
            if plan_steps:
                plan_ok = show_plan(plan_steps)
                if plan_ok:
                    plan_hint = build_plan_hint(plan_steps)
                else:
                    console.print("[info]  Planning skipped — proceeding directly.[/info]")

        # ── Intent hints injected into user message ────────────────────
        intent_hint = plan_hint   # start with plan hint if any

        # LS context
        folder_m = re.search(
            r'\b(?:list|ls|show|open|cd)\b.{0,30}\b([\w\-]+)\s+folder\b',
            user_text, re.I)
        if folder_m and terminal_intent:
            fname  = folder_m.group(1).strip()
            r_path = resolve_from_ls(fname)
            if r_path:
                intent_hint += (
                    f"\n\n[SYSTEM HINT: '{fname} folder' = {r_path}. "
                    f"Use FULL PATH '{r_path}' in CMD — do NOT guess.]\n"
                )
                console.print(f"[intent]  📂 Folder resolved: [bold]{r_path}[/bold][/intent]")

        if professional_mode:
            intent_hint += (
                "\n\n[SYSTEM HINT: PROFESSIONAL MODE. Full production-grade code. "
                "Type hints, docstrings, proper error handling, no stubs, no placeholders.]"
            )

        if terminal_intent:
            intent_hint += (
                "\n\n[SYSTEM HINT: Terminal action. Use CMD: for shell commands. "
                "Use FILE_WRITE_BEGIN:/path for file writes — NEVER echo/python one-liners. "
                "FILE_WRITE_BEGIN contains ACTUAL code, not a script that writes it. "
                "Start all top-level Python at column 0.]"
            )

        if is_diagram_mode:
            # Detect specific diagram type from user's words
            utl = user_text.lower()
            if any(k in utl for k in ("flowchart","flow chart","flow diagram","process flow")):
                diag_type = "Flowchart"
                diag_style = (
                    "Draw a top-to-bottom flowchart using ONLY this exact style:\n"
                    "  Process box:   ┌─────────────┐\n"
                    "                 │  Step Name  │\n"
                    "                 └──────┬──────┘\n"
                    "                        │\n"
                    "                        ▼\n"
                    "  Decision box:  ┌─────────────┐      YES   ┌──────────────┐\n"
                    "                 │  Decision?  │───────────►│  Action A    │\n"
                    "                 └──────┬──────┘            └──────────────┘\n"
                    "                        │ NO\n"
                    "                        ▼\n"
                    "Rules: "
                    "NEVER use ◇ symbols. "
                    "Every node MUST have a ┌┐└┘ border. "
                    "Connect every node with │ (vertical) or ─►/───────────► (horizontal). "
                    "YES branches go RIGHT using ───────────►. "
                    "NO branches continue DOWN using │ and ▼. "
                    "Every connector line MUST land on a box — no dangling arrows."
                )
            elif any(k in utl for k in ("architecture","system diagram","component")):
                diag_type = "Architecture Diagram"
                diag_style = "Use layered boxes showing components and their connections with ───► arrows."
            elif any(k in utl for k in ("sequence","timeline","interaction")):
                diag_type = "Sequence Diagram"
                diag_style = "Use vertical lifelines with horizontal ──► arrows for messages."
            elif any(k in utl for k in ("network","topology","deploy")):
                diag_type = "Network/Deployment Diagram"
                diag_style = "Use node boxes with labelled ───► connection lines."
            elif any(k in utl for k in ("data flow","pipeline","etl")):
                diag_type = "Data Flow Diagram"
                diag_style = "Use process nodes connected by labelled ──► data pipes."
            else:
                diag_type = "Diagram"
                diag_style = "Choose the most fitting visual style. Ensure every node connects cleanly."

            intent_hint += (
                f"\n\n[SYSTEM HINT: DIAGRAM MODE — user wants a {diag_type}. "
                f"MANDATORY: Wrap the diagram in DIAGRAM_BEGIN: <descriptive title> ... DIAGRAM_END. "
                f"Style rules: {diag_style} "
                f"UNIVERSAL RULES: "
                f"(1) ONLY Unicode box chars: ┌┐└┘│─├┤┬┴┼ — NEVER use + - . * for corners. "
                f"(2) Every connection MUST be complete: box → connector line → next box. "
                f"(3) No broken or dangling arrows. "
                f"(4) All boxes same width, aligned vertically. "
                f"(5) At least 3 spaces padding inside each box. "
                f"(6) Draw the FULL diagram FIRST, then add a numbered explanation below it. "
                f"Structure: 🎯 Overview → DIAGRAM_BEGIN...DIAGRAM_END → 🔍 Explanation → ✅ Summary]"
            )

        if is_write_mode:
            fname_m = re.search(
                r'\b([\w\-]+\.(?:py|sh|js|ts|html|css|txt|json|yaml|yml|cpp|md))\b',
                user_text, re.I)
            tgt = fname_m.group(1) if fname_m else _infer_filename_from_request(user_text)
            intent_hint += (
                f"\n\n[SYSTEM HINT: User wants code WRITTEN TO A FILE. "
                f"Use FILE_WRITE_BEGIN:~/Downloads/{tgt} with FULL working code. "
                f"Do NOT show code in markdown — use FILE_WRITE_BEGIN directly. "
                f"Do NOT use echo or python3 -c. Write actual target code between markers.]"
            )

        if _WRITE_PROG_TO_FILE_RE.search(user_text):
            fm = re.search(r'\b([\w\-]+\.(?:py|sh|js|ts|html|css|txt|json|yaml|yml|cpp|md))\b',
                           user_text, re.I)
            tgt2 = fm.group(1) if fm else "output.py"
            intent_hint += (
                f"\n\n[SYSTEM HINT: Write NEW CODE directly to '{tgt2}'. "
                f"Use FILE_WRITE_BEGIN:~/Downloads/{tgt2} as the FIRST action. "
                f"Generate FULL working program. No markdown fences — FILE_WRITE_BEGIN only.]"
            )

        if len(user_text) > 200 or _BIG_PROMPT_RE.search(user_text):
            intent_hint += (
                "\n\n[SYSTEM HINT: LARGE/MULTI-FILE request. Write ALL files in ONE response "
                "using back-to-back FILE_WRITE_BEGIN blocks. Default paths to ~/Downloads/. "
                "COMPLETE working code — no stubs.]"
            )

        # File-read intent  ── DIRECT INJECTION (no silent_ai round-trip) ──────
        read_fpath = None
        if is_read_intent:
            # Only search history if the current message explicitly references a prior file
            # (via a pronoun like "it/that/this file") or names a file extension directly.
            # Without this guard, "explain the tree structure" would drag up the last
            # opened file from several turns ago — a false positive.
            _has_file_ext    = bool(_FILE_EXT_RE.search(user_text))
            _has_file_path   = bool(_FILE_PATH_RE.search(user_text))
            _has_pronoun_ref = bool(re.search(
                r'\b(it|that|this|the\s+file|the\s+code|the\s+script|'
                r'explain\s+it|read\s+it|that\s+file|the\s+above)\b',
                user_text, re.IGNORECASE))
            _search_history  = _has_file_ext or _has_file_path or _has_pronoun_ref
            _candidate = extract_file_path(
                user_text, sysinfo,
                history if _search_history else None
            )
            if _candidate:
                read_fpath = _candidate   # kept for safety-check below
                console.print(f"[intent]  📄 File read intent detected → {_candidate}[/intent]")
                pre_ok, _ = confirm_action(
                    f"FILE READ: {_candidate}",
                    "Reading file to answer your question."
                )
                if not pre_ok:
                    console.print("[info]  File read cancelled.[/info]")
                    console.print()
                    continue

                # ── Read the file RIGHT NOW and inject content into prompt ──
                with SmartProgress("file_read", "Reading file", delay=0.0):
                    _fok, _fcontent = read_file(_candidate)

                if _fok:
                    _nl    = _fcontent.count("\n")
                    _total = len(_fcontent)
                    console.print(f"[file_op]  📂 Opened: {Path(_candidate).name} · "
                                  f"{_nl} lines | {_total:,} chars[/file_op]")
                    MAX_AI = 30_000
                    if _total > MAX_AI:
                        _half = MAX_AI // 2
                        _ai_fc = (_fcontent[:_half]
                                  + f"\n\n[... FILE TRUNCATED: {_total:,} chars ...]\n\n"
                                  + _fcontent[-_half:])
                    else:
                        _ai_fc = _fcontent

                    LAST["file"] = _candidate
                    _record_action(f"Read {Path(_candidate).name}", "file_read")

                    intent_hint += (
                        f"\n\n[FILE CONTENTS of '{_candidate}' ({_nl} lines)]:\n"
                        f"{_ai_fc}\n"
                        f"[END FILE]\n\n"
                        f"TASK: The user asked: \"{user_text}\"\n"
                        f"Provide a thorough explanation/summary based ONLY on the file contents above.\n"
                        f"DO NOT emit FILE_READ. Answer directly and completely now."
                    )
                    read_fpath = None   # file already injected — skip round-trip
                else:
                    console.print(f"[warn]  ⚠  Could not read file: {_fcontent}[/warn]")
                    read_fpath = None

        # Code-upgrade intent
        if is_upgrade_intent:
            up_fpath = extract_file_path(user_text, sysinfo, history)
            if up_fpath:
                intent_hint += (
                    f"\n\n[SYSTEM HINT: User wants to UPGRADE/EDIT the code in '{up_fpath}'. "
                    f"Step 1: FILE_READ: {up_fpath}  (read the current code). "
                    f"Step 2: After reading, apply ONLY the requested changes while preserving "
                    f"all existing code structure. Use FILE_WRITE_BEGIN with the MERGED full file. "
                    f"Do NOT reconstruct from scratch. Preserve all original logic and comments.]"
                )
                console.print(f"[intent]  📝 Code upgrade: will read then edit: {up_fpath}[/intent]")

        # ── Web search  ─────────────────────────────────────────────────
        # v11: Brain-first pipeline — intent classify BEFORE deciding to search
        final_input = user_text + intent_hint
        if CONFIG.get("web_enabled") and (WEB_AVAILABLE or RSS_AVAILABLE):
            query_intent = classify_query_intent(user_text)

            if query_intent == INTENT_LIVE:
                # 🔴 LIVE MODE: multi-source fetch
                global LIVE_MODE
                LIVE_MODE = True
                live_block = run_live_mode(user_text)
                if live_block:
                    final_input = (
                        f"User asked: {user_text}{intent_hint}\n\n"
                        f"{live_block}\n\n"
                        f"Today is {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}.\n\n"
                        f"[SYSTEM DIRECTIVE — LIVE RESPONSE RULES]\n"
                        f"1. Synthesize ALL results above into ONE clean, concise answer.\n"
                        f"2. Lead with the most relevant/latest information first.\n"
                        f"3. Group related info (e.g. match score → player highlights → context).\n"
                        f"4. Use SPECIFIC facts, names, numbers, dates from the results.\n"
                        f"5. Show source name inline, e.g. (Reuters) or (Google News).\n"
                        f"6. ⛔ NO duplicate info. ⛔ NO conflicting timelines.\n"
                        f"7. ⛔ NEVER write a Python file, CSV, or JSON for an info query.\n"
                        f"8. If no useful results: say 'No recent data found' and share closest available.\n"
                        f"9. End with a 1-line summary. Sources: {', '.join(SOURCE_USED) or 'ddgs'}"
                    )
                else:
                    console.print("[warn]  ⚠  Live fetch failed — answering from knowledge.[/warn]")
                LIVE_MODE = False

            elif query_intent == INTENT_GENERAL and should_web_search(user_text):
                # 🌐 GENERAL SEARCH: standard DDGS
                console.print("[info]  🌐 Searching the web…[/info]")
                with SmartProgress("search", delay=0.1):
                    web_data = web_search(user_text)
                if web_data:
                    final_input = (
                        f"User asked: {user_text}{intent_hint}\n\n{web_data}\n\n"
                        f"Today is {datetime.datetime.now().strftime('%Y-%m-%d')}.\n\n"
                        f"[SYSTEM DIRECTIVE — WEB RESPONSE RULES]\n"
                        f"1. Answer with SPECIFIC facts, names, numbers, dates from the results above.\n"
                        f"2. Organise as clear numbered sections with headers.\n"
                        f"3. Do NOT summarise vaguely — extract and present ALL relevant details.\n"
                        f"4. ⛔ NEVER write Python, CSV, JSON or any file for an information query.\n"
                        f"5. ⛔ NEVER use FILE_WRITE_BEGIN for a list, table or data request.\n"
                        f"6. Present tables and lists directly as plain text in your response."
                    )

            elif query_intent in (INTENT_KNOWLEDGE, INTENT_LOCAL):
                # 🧠 KNOWLEDGE / LOCAL: use LLM directly, no web
                pass   # final_input already set above

            elif should_web_search(user_text):
                # fallback: explicit web search phrase even if not classified live
                console.print("[info]  🌐 Searching the web…[/info]")
                with SmartProgress("search", delay=0.1):
                    web_data = web_search(user_text)
                if web_data:
                    final_input = (
                        f"User asked: {user_text}{intent_hint}\n\n{web_data}\n\n"
                        f"Today is {datetime.datetime.now().strftime('%Y-%m-%d')}.\n\n"
                        f"[SYSTEM DIRECTIVE — WEB RESPONSE RULES]\n"
                        f"1. Answer with SPECIFIC facts, names, numbers, dates from the results above.\n"
                        f"2. Organise as clear numbered sections with headers.\n"
                        f"3. Do NOT summarise vaguely — extract and present ALL relevant details.\n"
                        f"4. ⛔ NEVER write Python, CSV, JSON or any file for an information query.\n"
                        f"5. ⛔ NEVER use FILE_WRITE_BEGIN for a list, table or data request.\n"
                        f"6. Present tables and lists directly as plain text in your response."
                    )

        # ── History ────────────────────────────────────────────────────
        history.append({"role":"user","content":final_input})
        if len(history) > CONFIG["max_history"] + 1:
            history = history[:1] + history[-CONFIG["max_history"]:]

        _is_read_turn = bool(read_fpath)

        # ── v10: show thinking gap IMMEDIATELY before AI call ──────────
        show_thinking_gap(task_type)

        # ── AI → action loop ─────────────────────────────────────────────
        for _round in range(3):
            if _round == 0 and _is_read_turn:
                clear_thinking_gap()
                ai_text = silent_ai(history, is_coding=terminal_intent)
            else:
                # thinking gap cleared inside stream_response/get_ai_response
                ai_text = get_ai_response(history, voice, is_coding=terminal_intent)
            if not ai_text: break

            actions = parse_actions(ai_text)
            history.append({"role":"assistant","content":ai_text})

            # ── WRITE-MODE: AI showed code in markdown but no FILE_WRITE action ──
            if (is_write_mode and not is_display_mode
                    and not any(a["type"]=="file_write" for a in actions)):
                extracted = extract_code_from_ai(ai_text)
                if extracted and _round == 0:
                    fname  = _infer_filename_from_request(user_text)
                    raw_p  = (re.search(
                        r'\b([\w\-]+\.(?:py|sh|js|ts|html|css|txt|json|yaml|yml|cpp|md))\b',
                        user_text, re.I) or type('',(),{'group':lambda s,n:''})()).group(1)
                    path, warn = resolve_write_path(raw_p, sysinfo, user_text)
                    if warn:
                        console.print(f"[warn]  ⚠  {warn}[/warn]")
                        console.print(f"[info]  ℹ️  Reason: You didn't specify a file path, "
                                      f"so I'm using the default location.[/info]")
                    console.print(f"[intent]  ✍  Write-mode: AI showed code — asking to write to file[/intent]")
                    actions.append({"type":"file_write","path":path,"content":extracted})

            # ── SAFETY: block accidental writes when user asked to READ ──
            if is_read_intent and read_fpath:
                rp_name = Path(read_fpath).name.lower()
                bad = [a for a in actions if a["type"]=="file_write"
                       and Path(a["path"]).expanduser().name.lower() == rp_name]
                if bad:
                    console.print(f"[warn]  ⚠  AI tried to WRITE {rp_name} when you asked to READ — blocked.[/warn]")
                    actions = [a for a in actions if a not in bad]
                    actions.insert(0, {"type":"file_read","value":read_fpath})

            if not actions: break

            feedback = execute_actions(actions, sysinfo,
                                       user_text=user_text,
                                       write_mode=is_write_mode)
            if not feedback: break

            if not any(_FEEDBACK_NEEDS_AI_RE.search(f) for f in feedback):
                break

            console.print("\n[info]Feeding results back to JARVIS…[/info]")

            # v10: show thinking gap for feedback round too
            show_thinking_gap("processing")

            fb_directive = ""
            if _is_read_turn and any(f.startswith("FILE_READ `") for f in feedback):
                fb_directive = (
                    "\n\n[SYSTEM DIRECTIVE: File contents shown above. "
                    "Now answer the user's original question based ONLY on what you just read. "
                    "Summarise/explain as asked. Do NOT suggest modifications. "
                    "Do NOT rewrite the code. Just answer what was asked.]"
                )
                _is_read_turn = False

            history.append({
                "role"   : "user",
                "content": "[System feedback]\n" + "\n".join(feedback) + fb_directive,
            })

        # ── Save session context ───────────────────────────────────────
        try:
            last_ai = next((m["content"] for m in reversed(history) if m.get("role")=="assistant"), "")
            files_in_turn = re.findall(r'FILE_WRITE_BEGIN:\s*(\S+)', last_ai)
            files_in_turn = [Path(f).expanduser().name for f in files_in_turn if f]
            if files_in_turn or len(last_ai) > 80:
                u_short = user_text[:80] + ("…" if len(user_text) > 80 else "")
                save_session_entry(
                    summary  = f"User: {u_short}",
                    files    = files_in_turn,
                    task_type= task_type,
                )
        except Exception: pass

        console.print()


if __name__ == "__main__":
    main()