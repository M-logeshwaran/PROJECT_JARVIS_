<div align="center">

<img src="../../assets/jarvis_evolution.svg" alt="JARVIS Version Evolution Timeline" width="100%" />

</div>

# 🗄️ `jarvis_kernel/archive/` — Historical Builds (`ver_1`–`ver_5`)

> **Navigation:** [← Repository Root](../../README.md) • [← `jarvis_kernel`](../README.md) • [Documentation (`docs/`)](../docs/README.md)

Earlier standalone iterations of **J.A.R.V.I.S.** preserved side-by-side so you can trace how a compact **640-line** local Ollama script evolved into the **5,060-line** `jarvis_final.py` (`v12.0`) assistant.

---

## 📊 Side-by-Side Comparison

| File | Lines | Voice Engine | Key Additions |
| :--- | :---: | :--- | :--- |
| `jarvis_ver_1.py` | 640 | `pyttsx3` | Streaming Ollama replies (`llama3.1`), shell command confirmation, file read/write, slash commands |
| `jarvis_ver_2.py` | 654 | `pyttsx3` | Safer action confirmations & streaming refinements |
| `jarvis_ver_3.py` | 935 | **`edge-tts`** | Upgraded to neural TTS + persistent memory (`load_memory`, `save_memory`, `check_remember`) |
| `jarvis_ver_4.py` | 1,106 | `edge-tts` | Added web search (`web_search`, `should_use_web`) + sentence-buffered speech |
| `jarvis_ver_5.py` | 1,145 | `edge-tts` | Added `_State` manager, query enrichment (`_enrich_query`), and pipelined voice + streaming |
| [**`../jarvis_final.py`**](../README.md) | **5,060** | `edge-tts` + **Tkinter UI** | **v12.0 Brain-First Edition:** 27 slash commands, 7 JSON memory files, safe execution state machine, Live RSS/News/DDGS, media playback |

> **Recommendation:** Use [`../jarvis_final.py`](../README.md) for daily use. Install `pyttsx3` manually if you want to run `jarvis_ver_1.py` or `jarvis_ver_2.py`.
