#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║                         J.A.R.V.I.S                             ║
║          Just A Rather Very Intelligent System                   ║
║          Powered by Ollama (any model)                           ║
╚══════════════════════════════════════════════════════════════════╝

Install dependencies:
  pip install ollama rich SpeechRecognition pyttsx3 pyaudio

Optional TTS on Ubuntu:
  sudo apt install espeak libespeak1 portaudio19-dev
"""

# ── Standard Library ──────────────────────────────────────────────
import os, re, sys, json, signal, subprocess, textwrap
import datetime, threading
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

# Voice — optional
VOICE_AVAILABLE = False
try:
    import speech_recognition as sr
    import pyttsx3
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
    "voice_rate"    : 165,
    "voice_volume"  : 0.95,
    "mic_timeout"   : 8,
    "mic_phrase"    : 15,
    "max_history"   : 40,
    "stream_output" : True,
    "dangerous"     : [
        r"\brm\s+-rf\b", r"\bdd\b", r"\bmkfs\b",
        r"\bsudo\s+rm\b", r"\bshutdown\b", r"\breboot\b",
        r"\bpkill\b",     r"\bkillall\b",
    ],
}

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
  - If user says delete file A and B, delete ONLY A and B. Not C.
  - If unsure whether to include something, DO NOT include it. Ask first.
  - Do not assume. Do not infer extra cleanup. Do not be helpful beyond the request.

━━ CRITICAL — NO TALKING FOR CMD TASKS ━━
  - When executing commands: emit CMD: lines ONLY. Zero explanation before them.
  - Do NOT say what you are about to do. Just do it.
  - After execution results come back, one SHORT line is ok (e.g. "Done." or "All deleted.").
  - Save explanations for information questions only.

━━ NEVER ━━
  - Don't add commands the user didn't ask for
  - Don't curl an API to answer something you already know
  - Don't ask clarifying questions for simple requests
  - Don't say "Certainly!", "Great question!", "Of course!"
  - Don't narrate before running commands

━━ CMD SYNTAX ━━
  Emit each command on its own line, exactly:
    CMD: <shell command>
  Multiple commands allowed per reply.
  For files:
    FILE_READ: <absolute_path>
    FILE_WRITE: <absolute_path> | <content>

━━ STYLE ━━
  Short question -> short answer.
  CMD task -> commands only, one-liner after done.
  Use markdown only when it genuinely helps (code blocks, tables).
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
}), highlight=False)


# ══════════════════════════════════════════════════════════════════
#  STREAMING  with Ctrl+C stop (does NOT exit JARVIS)
# ══════════════════════════════════════════════════════════════════

_streaming = False   # True while AI is generating tokens

def stream_response(messages: list[dict]) -> str:
    global _streaming
    full = []
    console.print()
    console.print("[jarvis]JARVIS ▸[/jarvis] ", end="")
    _streaming = True
    try:
        stream = ollama_client.chat(
            model=CONFIG["model"],
            messages=messages,
            stream=True,
        )
        for chunk in stream:
            token = chunk.get("message", {}).get("content", "")
            if token:
                print(token, end="", flush=True)
                full.append(token)
    except KeyboardInterrupt:
        print()
        console.print("\n[info]  Stopped. What's next?[/info]")
    except Exception as e:
        console.print(f"\n[danger]Stream error: {e}[/danger]")
    finally:
        _streaming = False
        print()
    return "".join(full)


def blocking_response(messages: list[dict]) -> str:
    global _streaming
    _streaming = True
    try:
        with console.status("[jarvis]JARVIS is thinking…[/jarvis]", spinner="dots"):
            resp = ollama_client.chat(model=CONFIG["model"],
                                      messages=messages, stream=False)
        text = resp.get("message", {}).get("content", "")
        console.print(f"\n[jarvis]JARVIS ▸[/jarvis] {text}\n")
        return text
    except KeyboardInterrupt:
        console.print("\n[info]  Stopped.[/info]")
        return ""
    except Exception as e:
        return f"[ERROR] {e}"
    finally:
        _streaming = False


def get_ai_response(messages: list[dict]) -> str:
    if CONFIG["stream_output"]:
        return stream_response(messages)
    return blocking_response(messages)


# ══════════════════════════════════════════════════════════════════
#  SIGNAL HANDLER
#  Ctrl+C while streaming  -> stop output, back to YOU prompt
#  Ctrl+C at YOU prompt    -> exit cleanly
# ══════════════════════════════════════════════════════════════════

def _sigint(sig, frame):
    if _streaming:
        raise KeyboardInterrupt   # caught inside stream_response
    else:
        console.print("\n[jarvis]JARVIS: Catch you later.[/jarvis]")
        sys.exit(0)

signal.signal(signal.SIGINT, _sigint)


# ══════════════════════════════════════════════════════════════════
#  OLLAMA  — fixed model detection (strips :latest tag)
# ══════════════════════════════════════════════════════════════════

def check_ollama() -> bool:
    try:
        result = ollama_client.list()
        models = result.get("models") or []
        # strip :latest / :8b etc. for comparison
        installed = [
            (m.get("name") or m.get("model") or "").split(":")[0]
            for m in models
        ]
        target = CONFIG["model"].split(":")[0]
        if target not in installed:
            console.print(f"[warn]Model '{CONFIG['model']}' not found.[/warn]")
            console.print(f"[info]Installed models: {', '.join(installed) or 'none'}[/info]")
            console.print(f"[info]Pull it: ollama pull {CONFIG['model']}[/info]")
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
        r = subprocess.run(cmd, shell=True, text=True,
                           capture_output=True, timeout=60)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Timed out after 60 s."
    except Exception as e:
        return -1, "", str(e)


def read_file(path: str) -> tuple:
    try:
        p = Path(path).expanduser().resolve()
        if not p.exists():
            return False, f"Not found: {p}"
        if p.stat().st_size > 2_000_000:
            return False, "File >2 MB."
        return True, p.read_text(errors="replace")
    except PermissionError:
        return False, f"Permission denied: {path}"
    except Exception as e:
        return False, str(e)


def write_file(path: str, content: str) -> tuple:
    try:
        p = Path(path).expanduser().resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return True, f"Written {len(content)} bytes -> {p}"
    except PermissionError:
        return False, f"Permission denied: {path}"
    except Exception as e:
        return False, str(e)


# ══════════════════════════════════════════════════════════════════
#  ACTION PARSER
# ══════════════════════════════════════════════════════════════════

def parse_actions(text: str) -> list:
    actions = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("CMD:"):
            cmd = s[4:].strip()
            if cmd:
                actions.append({"type": "cmd", "value": cmd})
        elif s.startswith("FILE_READ:"):
            p = s[10:].strip()
            if p:
                actions.append({"type": "file_read", "value": p})
        elif s.startswith("FILE_WRITE:") and "|" in s:
            rest = s[11:].strip()
            path, content = rest.split("|", 1)
            actions.append({"type": "file_write",
                            "path": path.strip(), "content": content.strip()})
    return actions


def confirm_action(label: str, detail: str = "", dangerous: bool = False) -> bool:
    color = "danger" if dangerous else "cmd"
    console.print(f"\n[{color}]┌─ Action Request {'─'*38}[/{color}]")
    console.print(f"[{color}]│  {label}[/{color}]")
    if detail:
        console.print(f"[{color}]│  {textwrap.shorten(detail, 70)}[/{color}]")
    if dangerous:
        console.print(f"[danger]│  ⚠  DANGEROUS COMMAND[/danger]")
    console.print(f"[{color}]└{'─'*50}[/{color}]")
    ans = Prompt.ask("[bold magenta]  Approve? [y/n][/bold magenta]",
                     choices=["y", "n", "Y", "N"], default="n")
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
                feedback.append(f"CMD `{cmd}` declined by user.")

        elif a["type"] == "file_read":
            path = a["value"]
            if confirm_action(f"FILE READ: {path}"):
                ok, content = read_file(path)
                if ok:
                    console.print(f"[ok]  Read {path}[/ok]")
                    feedback.append(f"FILE_READ `{path}`:\n{content[:4000]}")
                else:
                    console.print(f"[danger]  {content}[/danger]")
                    feedback.append(f"FILE_READ `{path}` failed: {content}")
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
                    feedback.append(f"FILE_WRITE `{path}` failed: {msg}")
            else:
                feedback.append(f"FILE_WRITE `{path}` declined.")

    return feedback


# ══════════════════════════════════════════════════════════════════
#  VOICE ENGINE
# ══════════════════════════════════════════════════════════════════

class VoiceEngine:
    def __init__(self):
        self._ready = False
        if not VOICE_AVAILABLE:
            return
        try:
            self.rec = sr.Recognizer()
            self.rec.energy_threshold = 300
            self.rec.dynamic_energy_threshold = True
            self.tts = pyttsx3.init()
            self.tts.setProperty("rate",   CONFIG["voice_rate"])
            self.tts.setProperty("volume", CONFIG["voice_volume"])
            self.mic = sr.Microphone()
            with self.mic:
                self.rec.adjust_for_ambient_noise(self.mic, duration=0.5)
            self._ready = True
        except Exception as e:
            console.print(f"[warn]Voice init failed: {e}[/warn]")

    @property
    def ready(self):
        return self._ready

    def listen(self) -> Optional[str]:
        if not self._ready:
            return None
        try:
            console.print("[info]Listening…[/info]")
            with self.mic as src:
                audio = self.rec.listen(src,
                    timeout=CONFIG["mic_timeout"],
                    phrase_time_limit=CONFIG["mic_phrase"])
            text = self.rec.recognize_google(audio)
            console.print(f"[info]Heard: {text}[/info]")
            return text
        except sr.WaitTimeoutError:
            console.print("[info]No speech.[/info]")
            return None
        except sr.UnknownValueError:
            console.print("[info]Couldn't understand.[/info]")
            return None
        except Exception as e:
            console.print(f"[warn]Listen error: {e}[/warn]")
            return None

    def speak(self, text: str):
        if not self._ready or not CONFIG["voice_enabled"]:
            return
        clean = re.sub(r"[#*`_>~\[\]()]", "", text)
        clean = re.sub(r"CMD:.*",        "Running a command.", clean)
        clean = re.sub(r"FILE_READ:.*",  "Reading a file.",    clean)
        clean = re.sub(r"FILE_WRITE:.*", "Writing a file.",    clean)
        clean = clean.strip()
        if clean:
            try:
                self.tts.say(clean)
                self.tts.runAndWait()
            except Exception:
                pass


# ══════════════════════════════════════════════════════════════════
#  SLASH COMMANDS
# ══════════════════════════════════════════════════════════════════

def handle_slash(raw: str, history: list, voice: VoiceEngine):
    parts = raw.strip().split(None, 1)
    cmd = parts[0].lower()
    arg = parts[1] if len(parts) > 1 else ""

    if cmd in ("/exit", "/quit", "/bye"):
        console.print(Panel("[jarvis]JARVIS signing off.[/jarvis]",
                            border_style="cyan"))
        sys.exit(0)

    elif cmd == "/help":
        console.print(Panel(
            "[bold cyan]Commands:[/bold cyan]\n"
            "[yellow]/help[/yellow]           This help\n"
            "[yellow]/exit[/yellow]           Quit JARVIS\n"
            "[yellow]/clear[/yellow]          Clear conversation history\n"
            "[yellow]/history[/yellow]        Show conversation turns\n"
            "[yellow]/voice[/yellow]          Toggle voice I/O on/off\n"
            "[yellow]/voicein[/yellow]        Toggle mic input only\n"
            "[yellow]/voiceout[/yellow]       Toggle TTS output only\n"
            "[yellow]/model <name>[/yellow]   Switch Ollama model\n"
            "[yellow]/stream[/yellow]         Toggle streaming mode\n"
            "[yellow]/run <cmd>[/yellow]      Run a shell command directly\n"
            "[yellow]/read <path>[/yellow]    Read a file directly\n"
            "[yellow]/save [path][/yellow]    Save session to JSON\n"
            "\n[dim]Ctrl+C while JARVIS talks  ->  stop output\n"
            "Ctrl+C at YOU prompt         ->  exit[/dim]",
            title="JARVIS Help", border_style="cyan"))

    elif cmd == "/clear":
        history.clear()
        console.print("[ok]History cleared.[/ok]")

    elif cmd == "/history":
        if not history:
            console.print("[info]No history yet.[/info]")
        for i, m in enumerate(history):
            role = "[jarvis]AI[/jarvis]" if m["role"] == "assistant" else "[user]YOU[/user]"
            console.print(f"  {i+1:2}. {role}: {textwrap.shorten(m['content'], 80)}")

    elif cmd == "/voice":
        if not voice.ready:
            console.print("[warn]Voice unavailable. "
                          "pip install SpeechRecognition pyttsx3 pyaudio[/warn]")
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
            if out:
                console.print(Panel(out.strip(), title=f"stdout [exit {rc}]"))
            if err:
                console.print(Panel(err.strip(), title="stderr",
                                    border_style="yellow"))

    elif cmd == "/read":
        if not arg:
            console.print("[warn]Usage: /read <path>[/warn]")
        else:
            ok, content = read_file(arg)
            if ok:
                console.print(Panel(content[:3000], title=arg))
            else:
                console.print(f"[danger]{content}[/danger]")

    elif cmd == "/save":
        path = arg or f"jarvis_{datetime.datetime.now():%Y%m%d_%H%M%S}.json"
        try:
            Path(path).write_text(json.dumps(history, indent=2))
            console.print(f"[ok]Saved -> {path}[/ok]")
        except Exception as e:
            console.print(f"[danger]Save failed: {e}[/danger]")

    else:
        console.print(f"[warn]Unknown command: {cmd}  (type /help)[/warn]")


# ══════════════════════════════════════════════════════════════════
#  BANNER
# ══════════════════════════════════════════════════════════════════

def banner():
    now = datetime.datetime.now().strftime("%A, %d %B %Y  %H:%M")
    console.print(Panel(Text.assemble(
        ("  J.A.R.V.I.S\n",                           "bold cyan"),
        ("  Just A Rather Very Intelligent System\n", "dim white"),
        (f"\n  Model : {CONFIG['model']}\n",          "green"),
        (f"  Date  : {now}\n",                        "green"),
        (f"  Voice : {'Available' if VOICE_AVAILABLE else 'Not installed (pip install SpeechRecognition pyttsx3 pyaudio)'}\n",
         "green" if VOICE_AVAILABLE else "yellow"),
        ("\n  Ctrl+C mid-response = stop output\n",   "dim white"),
        ("  Ctrl+C at prompt    = exit\n",            "dim white"),
        ("  /help for all commands",                  "dim white"),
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

    now_str = datetime.datetime.now().strftime("%A %d %B %Y, %H:%M:%S")
    history: list[dict] = [{
        "role"   : "system",
        "content": SYSTEM_PROMPT + f"\n\nCurrent datetime: {now_str}",
    }]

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

        # ── Append to history ──────────────────────────────────────
        history.append({"role": "user", "content": user_text})

        # Keep context lean
        if len(history) > CONFIG["max_history"] + 1:
            history = history[:1] + history[-CONFIG["max_history"]:]

        # ── AI -> action loop (up to 6 rounds for chained tasks) ───
        for _ in range(6):
            ai_text = get_ai_response(history)
            if not ai_text:
                break

            actions = parse_actions(ai_text)
            voice.speak(ai_text)
            history.append({"role": "assistant", "content": ai_text})

            if not actions:
                break   # pure conversation — done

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