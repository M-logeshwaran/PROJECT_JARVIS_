<p align="center">
  <img src="./assets/banner.svg" alt="PROJECT_JARVIS_ Animated Banner" width="100%" />
</p>

# J.A.R.V.I.S (`PROJECT_JARVIS_`)
## Fully Local, Voice-Enabled, Web-Aware Personal AI Assistant

[![AI Engine](https://img.shields.io/badge/Engine-Ollama_(Local_LLM)-22D3EE.svg?style=flat-square)](https://ollama.com/)
[![Language](https://img.shields.io/badge/Python-3.10+-3776AB.svg?style=flat-square&logo=python)](https://python.org)
[![Edition](https://img.shields.io/badge/Latest_Version-v12.0_(5060_LOC)-3B82F6.svg?style=flat-square)](https://github.com/M-logeshwaran/PROJECT_JARVIS_/tree/JARVIS/JARVIS_INSTALL_GUIDE/PYTHON_TUNED_CODES/FINAL_VER)
[![Privacy](https://img.shields.io/badge/Privacy-100%25_Local_%C2%B7_No_Cloud-10B981.svg?style=flat-square)](#1-executive-summary)

---

## Table of Contents
1. [Executive Summary](#1-executive-summary)
2. [System Architecture](#2-system-architecture)
3. [Version Evolution (`v1` → `v12.0`)](#3-version-evolution-v1--v120)
4. [Branch & Repository Structure](#4-branch--repository-structure)
5. [Core File Inventory (`JARVIS` Branch)](#5-core-file-inventory-jarvis-branch)
6. [Quick Start Guide](#6-quick-start-guide)
7. [Status & License](#7-status--license)

---

## 1. Executive Summary

**J.A.R.V.I.S** (*Just A Rather Very Intelligent System*) is a personal AI assistant inspired by Iron Man's J.A.R.V.I.S., engineered to run **100% locally via Ollama** with zero cloud subscriptions or external API lock-in.

All source versions, setup guides, and documentation live on the **`JARVIS` branch**, while this `main` branch serves as the master architectural overview.

<p align="center">
  <img src="./assets/architecture.svg" alt="J.A.R.V.I.S Animated Cognitive Pipeline" width="100%" />
</p>

---

## 2. System Architecture

```mermaid
flowchart TD
    USER["User (Voice / Keyboard)"] --> INPUT["Input Layer (Wake / STT / Text)"]
    INPUT --> BRAIN["Brain-First Router (Intent & Memory)"]
    BRAIN --> LLM["Ollama Local LLM Runtime"]
    BRAIN --> TOOLS["System Automation & Web Lookup"]
    LLM --> SYNTH["Response Composer"]
    TOOLS --> SYNTH
    SYNTH --> OUT["TTS Audio + Rich Terminal Output"]
```

---

## 3. Version Evolution (`v1` → `v12.0`)

| Version | File | Lines | Milestone |
| :--- | :--- | :---: | :--- |
| **v1** | `jarvis_ver_1.py` | 640 | Initial local Ollama persona wrapper & chat loop |
| **v2** | `jarvis_ver_2.py` | 654 | Refined prompt tuning and interaction handling |
| **v3** | `jarvis_ver_3.py` | 935 | Expanded assistant capabilities and modular helpers |
| **v4** | `jarvis_ver_4.py` | 1,106 | Enhanced reasoning, memory, and workflow integration |
| **v5** | `jarvis_ver_5.py` | 1,145 | Stabilized v5 personal AI architecture |
| **v12.0** | `FINAL_VER/jarvis_final.py` | **5,060** | **Brain-First Intelligence Edition** — flagship release |

---

## 4. Branch & Repository Structure

```text
PROJECT_JARVIS_/
├── [branch: main]
│   ├── README.md                                        # Master overview (this file)
│   └── assets/
│       ├── banner.svg                                   # Animated J.A.R.V.I.S hero banner
│       └── architecture.svg                             # Animated cognitive pipeline
│
└── [branch: JARVIS]
    ├── JARVIS_INSTALL_GUIDE/
    │   ├── README.md                                    # Full 1,053-line install & setup guide
    │   └── PYTHON_TUNED_CODES/
    │       ├── README.md                                # Version archive overview
    │       ├── jarvis_ver_1.py .. jarvis_ver_5.py       # Iterative evolution snapshots
    │       └── FINAL_VER/
    │           ├── README.md                            # Flagship v12.0 docs (626 lines)
    │           └── jarvis_final.py                      # v12.0 engine (5,060 lines)
    └── MY_JARVIS_DOCUMENTATION/
        ├── README.md
        └── JARVIS_DOCUMENTATION.md.pdf                  # Full project PDF documentation
```

---

## 5. Core File Inventory (`JARVIS` Branch)

| Path | Lines / Type | Description |
| :--- | :---: | :--- |
| `JARVIS_INSTALL_GUIDE/README.md` | 1,053 lines | End-to-end installation, Ollama model setup, voice & dependency configuration |
| `JARVIS_INSTALL_GUIDE/PYTHON_TUNED_CODES/FINAL_VER/README.md` | 626 lines | Deep-dive documentation for J.A.R.V.I.S v12.0 |
| `JARVIS_INSTALL_GUIDE/PYTHON_TUNED_CODES/FINAL_VER/jarvis_final.py` | 5,060 lines | Primary flagship Python implementation |
| `MY_JARVIS_DOCUMENTATION/JARVIS_DOCUMENTATION.md.pdf` | PDF | Exported project reference documentation |

---

## 6. Quick Start Guide

```bash
git clone https://github.com/M-logeshwaran/PROJECT_JARVIS_.git
cd PROJECT_JARVIS_
git checkout JARVIS

# Follow the full step-by-step setup guide inside:
# JARVIS_INSTALL_GUIDE/README.md
# and run the latest edition:
python3 JARVIS_INSTALL_GUIDE/PYTHON_TUNED_CODES/FINAL_VER/jarvis_final.py
```

---

## 7. Status & License
> [!NOTE]
> Created and maintained by **M-logeshwaran** ("Loki"). Runs locally on user hardware via Ollama.
