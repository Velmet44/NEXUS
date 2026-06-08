# NEXUS — Windows AI Overlay Assistant
### Project Specification v1.0

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Goals and Non-Goals](#2-goals-and-non-goals)
3. [Tech Stack](#3-tech-stack)
4. [System Architecture](#4-system-architecture)
5. [UI/UX Specification](#5-uiux-specification)
6. [Feature Specifications](#6-feature-specifications)
   - 6.1 Global Hotkey System
   - 6.2 Overlay UI
   - 6.3 Text Input Mode
   - 6.4 Voice Input Mode
   - 6.5 Screen Region Selection
   - 6.6 LLM Routing Engine
   - 6.7 PC Control (Agentic Tools)
   - 6.8 TTS Response
   - 6.9 System Tray & Settings
7. [LLM Tool Schema](#7-llm-tool-schema)
8. [LLM Routing Strategy](#8-llm-routing-strategy)
9. [Free API Budget Breakdown](#9-free-api-budget-breakdown)
10. [Project File Structure](#10-project-file-structure)
11. [Configuration Schema](#11-configuration-schema)
12. [Security & Safety Guardrails](#12-security--safety-guardrails)
13. [Build & Distribution](#13-build--distribution)
14. [Monetization Roadmap](#14-monetization-roadmap)
15. [Known Risks & Mitigations](#15-known-risks--mitigations)

---

## 1. Project Overview

**NEXUS** is a zero-cost, always-available Windows AI overlay assistant inspired by Jarvis. It lives silently in the system tray and activates via global hotkeys, projecting a translucent overlay over the current screen. Users can type or speak queries, optionally attach a screenshot region for visual context, and receive AI-generated responses in text and voice.

NEXUS goes beyond a chat interface: it exposes a **tool-calling layer** that lets the LLM directly control the user's PC — moving the mouse, clicking, typing, opening apps, reading clipboard contents — making it a genuine agentic assistant.

**Target platform:** Windows 10/11 (x64)
**Language:** Python 3.11+
**Budget:** ₹0 / $0 — entirely free-tier APIs and open-source libraries
**Intended user (v1):** Personal use by the developer
**Intended user (v2):** General public via paid license

---

## 2. Goals and Non-Goals

### Goals
- Activate instantly via global hotkey from any application or the desktop
- Display a sleek, minimal overlay with animated glowing screen edges
- Accept typed queries in a floating text box
- Accept voice queries and respond with synthesized voice
- Accept a user-drawn screen region as visual context for the LLM
- Route queries intelligently across free LLM providers (Groq, Cerebras, Gemini)
- Control the PC (mouse, keyboard, clipboard) via LLM-driven tool calls
- Work entirely offline-capable for TTS; require internet only for LLM calls
- Be buildable as a standalone `.exe` via PyInstaller

### Non-Goals (v1)
- macOS or Linux support
- Multi-monitor support (single primary monitor only, v1)
- Persistent conversation memory across restarts (session memory only)
- Custom fine-tuned models
- Plugin marketplace
- Cloud sync or accounts

---

## 3. Tech Stack

### UI Framework
| Library | Purpose | Why |
|---|---|---|
| **PyQt6** | Overlay window, tray icon, screen selection | Best-in-class for transparent, frameless, always-on-top Windows overlays. Native DPI awareness. |
| **keyboard** | Global hotkey registration | Works system-wide without window focus. Simpler than pynput for hotkeys. |
| **mss** | Fast screen capture | 5–10× faster than PIL.ImageGrab for full-screen grabs. |
| **Pillow (PIL)** | Image encoding for LLM API payloads | JPEG compression before base64 encode reduces token cost. |

### LLM APIs (all free tier)
| Provider | Model | Use Case | Free Limit |
|---|---|---|---|
| **Groq** | `llama-3.3-70b-versatile` | Primary chat + tool calling | 30 RPM, 6K TPM, 14,400 req/day |
| **Groq** | `llama3-groq-70b-8192-tool-use-preview` | Tool-calling fallback | Same limits |
| **Cerebras** | `llama-3.3-70b` | Fallback when Groq rate-limited | 1M tokens/day |
| **Google Gemini** | `gemini-2.5-flash` | Vision queries (screenshot context) | 15 RPM, 1,500 req/day |
| **Groq** | `whisper-large-v3-turbo` | Speech-to-text | 2,000 req/day |

All three text providers expose an **OpenAI-compatible API** (`/v1/chat/completions`), meaning a single client class can reach all three with only the base URL and API key swapped.

### TTS (Text-to-Speech)
| Library | Mode | Quality | Notes |
|---|---|---|---|
| **edge-tts** | Online (free) | Neural / excellent | Uses Microsoft Edge's TTS service. No API key. `pip install edge-tts`. ~40 voices. |
| **Kokoro-82M** | Offline | High | 82M param local model, ~350 MB. Apache 2.0. `pip install kokoro`. CPU-capable. Used as fallback when offline. |
| **pyttsx3** | Offline | Basic | Ultra-lightweight fallback using Windows SAPI. |

TTS priority: `edge-tts` → `kokoro` → `pyttsx3`

### PC Control
| Library | Capability |
|---|---|
| **pyautogui** | Mouse move, click, drag, scroll, type, hotkeys, screenshot |
| **pynput** | Low-level keyboard/mouse events (used as pyautogui fallback) |
| **pyperclip** | Clipboard read/write |
| **subprocess** | Launch applications, run shell commands |
| **pygetwindow** | List open windows, bring window to focus |

### Build & Packaging
| Tool | Purpose |
|---|---|
| **PyInstaller** | Bundle into single `.exe` |
| **Inno Setup** | Windows installer (`.msi`/`.exe` installer) for distribution |

---

## 4. System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    NEXUS PROCESS                        │
│                                                         │
│  ┌──────────────┐    ┌─────────────────────────────┐   │
│  │  Tray Icon   │    │     Hotkey Daemon Thread     │   │
│  │  (pystray /  │    │  (keyboard library)          │   │
│  │   Qt Tray)   │    │  - Ctrl+Space  → Text Mode   │   │
│  └──────────────┘    │  - Ctrl+Shift+Space → Voice  │   │
│                      │  - Ctrl+Shift+S  → Capture   │   │
│                      └────────────┬────────────────-─┘   │
│                                   │ Signal                │
│                      ┌────────────▼──────────────────┐   │
│                      │     Overlay Controller        │   │
│                      │     (Qt Main Thread)          │   │
│                      │  - OverlayWindow (PyQt6)      │   │
│                      │  - GlowBorderWidget           │   │
│                      │  - TextInputBar               │   │
│                      │  - RegionSelector             │   │
│                      └────────────┬──────────────────┘   │
│                                   │                       │
│            ┌──────────────────────▼──────────────────┐   │
│            │          Core Engine                    │   │
│            │                                         │   │
│            │  ┌─────────────┐  ┌──────────────────┐ │   │
│            │  │ LLM Router  │  │  Tool Executor   │ │   │
│            │  │  - Groq     │  │  - pyautogui     │ │   │
│            │  │  - Cerebras │  │  - subprocess    │ │   │
│            │  │  - Gemini   │  │  - pyperclip     │ │   │
│            │  └──────┬──────┘  └──────────────────┘ │   │
│            │         │                               │   │
│            │  ┌──────▼──────┐  ┌──────────────────┐ │   │
│            │  │ STT Service │  │   TTS Service    │ │   │
│            │  │ Groq Whisper│  │  edge-tts /      │ │   │
│            │  │             │  │  Kokoro / SAPI   │ │   │
│            │  └─────────────┘  └──────────────────┘ │   │
│            └─────────────────────────────────────────┘   │
│                                                         │
└─────────────────────────────────────────────────────────┘
                           │
              ┌────────────┼──────────────┐
              ▼            ▼              ▼
         Groq API     Cerebras API   Gemini API
         (LLM+STT)    (LLM)          (LLM+Vision)
```

### Data Flow — Text Query with Screen Context

```
User presses Ctrl+Space
        │
        ▼
Overlay appears (PyQt6)
        │
User draws region (optional) → mss capture → Pillow JPEG encode → base64
        │
User types query → presses Enter
        │
        ▼
LLM Router builds message:
  system: NEXUS system prompt
  user: [text query] + [base64 image if captured]
        │
        ▼
LLM responds with:
  - Plain text   → display in overlay + edge-tts speak
  - Tool call(s) → Tool Executor → pyautogui actions → result fed back to LLM
        │
        ▼
Overlay shows streamed response
TTS speaks response (interruptible)
```

---

## 5. UI/UX Specification

### 5.1 Overlay Window

The overlay is a **full-screen, transparent, always-on-top, frameless, click-through** PyQt6 window. It does not steal window focus from the underlying app.

```
┌─────────────────────────────────────────────────────────────────┐
│ ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ │  ← Glow edge
│ ░                                                             ░ │
│ ░                                                             ░ │
│ ░          [Response text streams here in white]             ░ │
│ ░          Max 60% screen width, centered                    ░ │
│ ░          Fade in, word-by-word stream                      ░ │
│ ░                                                             ░ │
│ ░                                                             ░ │
│ ░                                                             ░ │
│ ░  ┌─────────────────────────────────────────────────────┐  ░ │
│ ░  │  🎤  Ask NEXUS anything...                    [⟳]  │  ░ │
│ ░  └─────────────────────────────────────────────────────┘  ░ │
│ ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ │  ← Glow edge
└─────────────────────────────────────────────────────────────────┘
```

**Overlay properties:**
- `Qt.WindowType.FramelessWindowHint | WindowStaysOnTopHint | Tool`
- `setAttribute(Qt.WA_TranslucentBackground, True)`
- Background: `rgba(0, 0, 0, 0)` — fully transparent except drawn elements
- Escape key dismisses overlay

### 5.2 Glow Border Effect

The screen edge glow is rendered as a **custom QPainter draw** on the overlay widget — not a separate window. The glow is a gradient that fades inward from each edge.

- Glow color: electric blue `#00AAFF` in idle state
- Glow color: amber `#FFAA00` while LLM is thinking
- Glow color: green `#00FF88` while TTS is speaking
- Glow color: red `#FF3333` on error
- Animation: subtle pulse on idle (opacity 60–100% sine wave, 2s period)
- Glow width: 18px from each edge, feathered via `QLinearGradient`

Implementation: a `GlowWidget(QWidget)` that overrides `paintEvent` and fills 4 edge strips using `QPainter` with gradient brushes. Redrawn at 30 fps via a `QTimer`.

### 5.3 Text Input Bar

Positioned at the bottom of the screen, 60px from the bottom edge. Centered horizontally, 55% of screen width.

- Height: 52px
- Background: `rgba(15, 15, 20, 210)` — near-black semi-transparent
- Border: `1px solid rgba(0, 170, 255, 0.6)` (matches glow color)
- Border radius: 26px (pill shape)
- Text color: `#F0F0F0`
- Placeholder: "Ask NEXUS anything..." in `rgba(255,255,255,0.35)`
- Font: Segoe UI or Inter, 15px
- Left icon: microphone icon — clicking switches to voice mode
- Right icon: loading spinner (visible while awaiting LLM response)
- Pressing Enter sends the query
- Pressing Escape dismisses the overlay

### 5.4 Response Display

Text response appears above the input bar:

- Max width: 60% of screen width
- Background: `rgba(10, 10, 15, 190)` pill/rounded rectangle
- Text: white `#FFFFFF`, 16px, line height 1.6
- Stream tokens in real time from LLM stream
- Fade-in per token using QPropertyAnimation on opacity
- If the response contains code blocks: monospace font, `rgba(0,0,0,0.5)` background within the pill
- Smooth scroll if response exceeds ~8 lines

### 5.5 Voice Mode Indicator

When activated via the voice hotkey, the input bar morphs:
- Placeholder becomes "Listening..."
- A live waveform visualizer (simple sine approximation, 5 bars) animates inside the bar while recording
- Microphone icon glows red
- Releasing the hotkey (or pressing it again) stops recording and sends to STT

### 5.6 Screen Region Selector

Activated by `Ctrl+Shift+S` or by clicking a "select region" button:
- Overlay temporarily makes the background semi-dark (`rgba(0,0,0,0.4)`)
- Crosshair cursor shown
- User click-drags to define a rectangle
- Rectangle shown with animated marching-ants border (dashed line animation)
- On mouse release: region is captured via `mss`, saved to memory, overlay reverts
- A thumbnail (100×70px) of the captured region appears in the input bar left side as a chip
- User can click the chip to remove the region from context

---

## 6. Feature Specifications

### 6.1 Global Hotkey System

Hotkeys are registered system-wide in a dedicated background thread using the `keyboard` library.

| Hotkey | Action |
|---|---|
| `Ctrl + Space` | Toggle text mode overlay |
| `Ctrl + Shift + Space` | Toggle voice mode overlay |
| `Ctrl + Shift + S` | Start screen region capture (overlay must be open) |
| `Escape` | Dismiss overlay / cancel current action |

**Implementation notes:**
- `keyboard.add_hotkey()` runs in a daemon thread
- Communicates with Qt main thread via `QMetaObject.invokeMethod` or a `pyqtSignal` bridged via a `QObject`
- Hotkeys are configurable in `config.json`
- Suppression of the hotkey keystroke (so it doesn't reach the underlying app) is enabled via `suppress=True`

### 6.2 Overlay UI

The `OverlayWindow` is a singleton QWidget created at startup and hidden. Show/hide is near-instantaneous (no re-creation overhead).

```python
class OverlayWindow(QWidget):
    # Flags:
    # FramelessWindowHint | WindowStaysOnTopHint | Tool
    # WA_TranslucentBackground = True
    # Geometry: full primary screen
    # Mouse passthrough when input_bar not hovered
```

Click-through behavior: when the overlay is visible but the user's cursor is NOT over the input bar or response area, mouse events pass through to the underlying application. Achieved via `QtGui.QRegion` masking updated whenever the input bar focus changes.

### 6.3 Text Input Mode

Flow:
1. Hotkey fires → `OverlayWindow.show()` → input bar receives focus
2. User types text (optionally selects screen region for context)
3. User presses Enter
4. Input bar disables (grayed out), glow turns amber
5. `asyncio` task dispatched: `llm_router.complete(messages, tools, image_b64)`
6. LLM streams back tokens → UI updates in real time via Qt signal
7. If LLM returns a `tool_call`: `ToolExecutor.execute(call)` → result appended to messages → LLM called again
8. Final text response shown in response area
9. `TTSService.speak(response_text)` called in background thread
10. Glow turns green while speaking, returns to idle blue on completion

### 6.4 Voice Input Mode

Flow:
1. Hotkey fires → overlay opens in voice mode
2. `sounddevice` begins recording at 16kHz mono into a rolling buffer
3. Voice activity detection: either hold-hotkey-to-record OR auto-VAD via energy threshold
   - Default: push-to-talk (hold hotkey). Auto-VAD as optional setting.
4. On release/stop: buffer saved to `BytesIO` as WAV
5. Sent to `Groq Whisper` for transcription
6. Transcribed text fills input bar
7. Remainder identical to text mode flow (step 5 onwards above)

**VAD (Voice Activity Detection):** Use `webrtcvad` library (Google's WebRTC VAD, free, offline) for silence detection in auto-VAD mode. Cuts recording after 1.2 seconds of silence.

**STT Service:**
```python
class STTService:
    async def transcribe(self, audio_bytes: bytes) -> str:
        # POST to https://api.groq.com/openai/v1/audio/transcriptions
        # model: whisper-large-v3-turbo
        # response_format: text
```

### 6.5 Screen Region Selection

On activation:
1. Overlay background is set to `rgba(0,0,0,128)` (dim the screen)
2. `RegionSelector(QRubberBand)` activated — user drags a rectangle
3. On mouse-up: `mss.grab(region)` captures the exact pixel rectangle
4. Pillow resizes to max 1024px on longest side, converts to JPEG at quality=75 to minimize token cost
5. Base64-encodes → stored in `session.pending_image`
6. Thumbnail shown in input bar
7. Overlay dimming removed, returns to standard state

Image is injected into the LLM message as:
```json
{
  "role": "user",
  "content": [
    {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,<b64>"}},
    {"type": "text", "text": "<user query>"}
  ]
}
```

Note: Only Gemini Flash is used when an image is attached (Groq/Cerebras text models are not vision-capable). The router automatically redirects vision queries to Gemini.

### 6.6 LLM Routing Engine

The `LLMRouter` class selects the appropriate provider per request based on:
- Whether the query includes an image (→ Gemini only)
- Whether the query requires tool calling (→ Groq preferred, Cerebras fallback)
- Current rate limit / error state of each provider

```python
class LLMRouter:
    providers = [
        GroqProvider(model="llama-3.3-70b-versatile"),
        CerebrasProvider(model="llama-3.3-70b"),
        GeminiProvider(model="gemini-2.5-flash"),
    ]

    async def complete(
        self,
        messages: list,
        tools: list | None = None,
        image_b64: str | None = None,
        stream: bool = True
    ) -> AsyncIterator[str | ToolCall]:
        ...
```

If `image_b64` is set → route to Gemini exclusively.
If Groq returns 429 → retry with Cerebras.
If both fail → fallback to Gemini (text-only mode, strip image).

All providers implement `BaseProvider` with `complete(messages, tools, stream)`.

### 6.7 PC Control (Agentic Tools)

This is where NEXUS becomes a true agent. The LLM is given a set of tools it can call, executed locally via `pyautogui` and `subprocess`.

**Clarification on the user's concern:** Tool calling (function calling) is **fully supported on the free tier of both Groq and Cerebras**. The LLM does not need to return raw JSON — it uses the native OpenAI-compatible `tools` parameter in the API, and the response comes back as structured `tool_use` blocks. The local Python code interprets and executes them. This does NOT require a paid API tier.

The tool set exposed to the LLM is intentionally minimal and safe (see Section 7 for full schemas).

**Available tool categories:**

| Category | Tools |
|---|---|
| Mouse | `move_mouse`, `click`, `double_click`, `right_click`, `drag` |
| Keyboard | `type_text`, `press_key`, `hotkey_combo` |
| Clipboard | `read_clipboard`, `write_clipboard` |
| Screen | `take_screenshot`, `find_on_screen` |
| System | `open_application`, `list_windows`, `focus_window` |
| Shell | `run_shell_command` (sandboxed — user must confirm) |

**Agentic loop:**
```
User: "Open Notepad and type 'Hello World'"
  → LLM calls: open_application(name="Notepad")
  → executor runs: subprocess.Popen("notepad.exe")
  → tool result: {"status": "opened", "window_title": "Untitled - Notepad"}
  → LLM calls: type_text(text="Hello World")
  → executor runs: pyautogui.write("Hello World")
  → tool result: {"status": "typed"}
  → LLM: "Done! I opened Notepad and typed 'Hello World' for you."
```

**Safety gates:**
- `run_shell_command` always requires user confirmation via an in-overlay modal
- Mouse movement restricted to a configurable dead zone (can be turned off)
- Each tool call is logged to `~/.nexus/tool_log.jsonl`
- User can disable the entire tool layer in settings

### 6.8 TTS Response

After a complete text response is received:

```python
class TTSService:
    async def speak(self, text: str, interrupt_if_speaking: bool = True):
        # 1. Try edge-tts (online, neural quality)
        # 2. If offline → fallback to Kokoro
        # 3. If Kokoro unavailable → pyttsx3
```

- `edge-tts` is used asynchronously, streams audio in chunks via `sounddevice` (no temp file needed)
- TTS is interruptible: pressing the hotkey again or pressing Escape stops playback
- Voice is configurable in settings. Default: `en-US-AriaNeural` (edge-tts)
- TTS can be muted globally from tray menu

### 6.9 System Tray & Settings

NEXUS runs as a system tray application (`pystray` or Qt `QSystemTrayIcon`).

**Tray menu:**
```
NEXUS ───────────────────
  ⬤ Active
  ────────────────────────
  Open Settings
  View Tool Log
  ────────────────────────
  Mute Voice Responses  [ ]
  Enable PC Control     [✓]
  ────────────────────────
  Quit
```

**Settings window** (minimal PyQt6 QDialog):
- Hotkey configuration (each hotkey re-bindable)
- TTS voice selection + preview button
- LLM provider priority order
- API key input fields (stored in `~/.nexus/keys.enc` using `cryptography` Fernet)
- System prompt customization
- PC control toggle + tool permission checkboxes

---

## 7. LLM Tool Schema

Tools are defined once in `tools/definitions.py` and passed in every non-vision LLM request.

```json
[
  {
    "type": "function",
    "function": {
      "name": "move_mouse",
      "description": "Move the mouse cursor to absolute screen coordinates.",
      "parameters": {
        "type": "object",
        "properties": {
          "x": {"type": "integer", "description": "X coordinate in pixels"},
          "y": {"type": "integer", "description": "Y coordinate in pixels"},
          "duration": {"type": "number", "description": "Movement duration in seconds (0–2). Default 0.3."}
        },
        "required": ["x", "y"]
      }
    }
  },
  {
    "type": "function",
    "function": {
      "name": "click",
      "description": "Click the mouse at given coordinates. Defaults to left single click at current position.",
      "parameters": {
        "type": "object",
        "properties": {
          "x": {"type": "integer"},
          "y": {"type": "integer"},
          "button": {"type": "string", "enum": ["left", "right", "middle"], "default": "left"},
          "clicks": {"type": "integer", "default": 1}
        },
        "required": []
      }
    }
  },
  {
    "type": "function",
    "function": {
      "name": "type_text",
      "description": "Type a string of text at the current cursor position.",
      "parameters": {
        "type": "object",
        "properties": {
          "text": {"type": "string"},
          "interval": {"type": "number", "description": "Seconds between keystrokes. Default 0.02."}
        },
        "required": ["text"]
      }
    }
  },
  {
    "type": "function",
    "function": {
      "name": "press_key",
      "description": "Press a keyboard key or key combination.",
      "parameters": {
        "type": "object",
        "properties": {
          "keys": {
            "type": "array",
            "items": {"type": "string"},
            "description": "List of keys to press simultaneously. E.g. ['ctrl', 'c'] for copy. Single key: ['enter']."
          }
        },
        "required": ["keys"]
      }
    }
  },
  {
    "type": "function",
    "function": {
      "name": "read_clipboard",
      "description": "Read the current contents of the system clipboard.",
      "parameters": {"type": "object", "properties": {}, "required": []}
    }
  },
  {
    "type": "function",
    "function": {
      "name": "write_clipboard",
      "description": "Write text to the system clipboard.",
      "parameters": {
        "type": "object",
        "properties": {
          "text": {"type": "string"}
        },
        "required": ["text"]
      }
    }
  },
  {
    "type": "function",
    "function": {
      "name": "take_screenshot",
      "description": "Take a screenshot of the full screen or a region and return a description or base64.",
      "parameters": {
        "type": "object",
        "properties": {
          "region": {
            "type": "object",
            "description": "Optional region {x, y, width, height}. Omit for full screen.",
            "properties": {
              "x": {"type": "integer"},
              "y": {"type": "integer"},
              "width": {"type": "integer"},
              "height": {"type": "integer"}
            }
          }
        },
        "required": []
      }
    }
  },
  {
    "type": "function",
    "function": {
      "name": "open_application",
      "description": "Open an application by name or path.",
      "parameters": {
        "type": "object",
        "properties": {
          "name": {"type": "string", "description": "App name like 'Notepad', 'Chrome', or full path."}
        },
        "required": ["name"]
      }
    }
  },
  {
    "type": "function",
    "function": {
      "name": "run_shell_command",
      "description": "Run a Windows shell command. REQUIRES user confirmation before execution.",
      "parameters": {
        "type": "object",
        "properties": {
          "command": {"type": "string"},
          "timeout_seconds": {"type": "integer", "default": 10}
        },
        "required": ["command"]
      }
    }
  }
]
```

---

## 8. LLM Routing Strategy

```
Incoming request
        │
        ├── Has image? ──YES──→ Gemini Flash (only vision-capable free option)
        │
        └── No image
              │
              ├── Has tool calls? ──→ Groq (llama-3.3-70b-versatile) [primary]
              │                          │  429 / timeout?
              │                          └──→ Cerebras (llama-3.3-70b) [fallback]
              │                                    │  429 / timeout?
              │                                    └──→ Gemini Flash [last resort]
              │
              └── Plain text ──→ Groq (llama-3.3-70b-versatile) [primary]
                                     │  429 / timeout?
                                     └──→ Cerebras [fallback]
                                               │  429 / timeout?
                                               └──→ Gemini Flash [last resort]
```

**Rate limit tracking:**
- Each provider has a `RateLimiter` object tracking requests per minute
- On 429 response: mark provider as `backoff_until = now + retry_after`
- Router skips providers currently in backoff
- All rate state resets on process restart

**System prompt (injected on every request):**
```
You are NEXUS, a smart and efficient AI assistant running on the user's Windows PC.
You have access to tools that let you control their computer directly.
Be concise. When using tools, complete the task fully before replying.
If a task requires multiple steps, chain your tool calls.
Never ask for confirmation unless the task seems destructive or irreversible.
For shell commands, always describe what you're about to run before calling run_shell_command.
Current date and time: {datetime}.
Screen resolution: {screen_width}x{screen_height}.
```

---

## 9. Free API Budget Breakdown

Estimated usage for **personal use** (developer, ~50–100 queries/day):

| Service | Free Limit | Estimated Daily Use | Headroom |
|---|---|---|---|
| Groq LLM | 14,400 req/day, 6K TPM | ~80 req | 99% free |
| Groq Whisper | 2,000 req/day | ~20 voice req | 99% free |
| Cerebras LLM | 1M tokens/day | ~50K tokens | 95% free |
| Gemini Flash | 1,500 req/day | ~15 vision req | 99% free |
| edge-tts | Unlimited (Microsoft bears cost) | All TTS | Free |
| Kokoro TTS | Local, no limit | Offline fallback | Free |

**Cost to run NEXUS for personal use: ₹0 / month.**

When opening to paying users: Groq paid tier starts at ~$0.59/1M tokens for Llama 3.3 70B. At 300 tokens/query average, that is **$0.18 per 1,000 queries** — trivially covered by a ₹99/month subscription.

---

## 10. Project File Structure

```
nexus/
│
├── main.py                    # Entry point: starts Qt app, tray, hotkey daemon
├── config.json                # User config (hotkeys, TTS voice, model prefs)
├── requirements.txt
├── build.spec                 # PyInstaller spec
│
├── ui/
│   ├── overlay_window.py      # OverlayWindow (main PyQt6 widget)
│   ├── glow_widget.py         # GlowWidget (QPainter border glow)
│   ├── input_bar.py           # InputBar (floating text input)
│   ├── response_display.py    # ResponseDisplay (streaming text widget)
│   ├── region_selector.py     # RegionSelector (QRubberBand screenshot tool)
│   ├── settings_dialog.py     # Settings window
│   └── tray.py                # System tray icon and menu
│
├── core/
│   ├── hotkey_daemon.py       # Global hotkey registration (keyboard lib)
│   ├── session.py             # Session state (current messages, pending image)
│   └── event_bus.py           # Qt signal bus connecting hotkeys → UI
│
├── llm/
│   ├── router.py              # LLMRouter: provider selection, fallback logic
│   ├── base_provider.py       # Abstract BaseProvider
│   ├── groq_provider.py       # Groq (LLM + Whisper)
│   ├── cerebras_provider.py   # Cerebras
│   ├── gemini_provider.py     # Google Gemini (vision + text)
│   └── rate_limiter.py        # Per-provider rate limit tracker
│
├── tools/
│   ├── definitions.py         # Tool JSON schemas (the list from Section 7)
│   ├── executor.py            # ToolExecutor: dispatches tool calls
│   ├── mouse_tools.py         # move_mouse, click, drag
│   ├── keyboard_tools.py      # type_text, press_key
│   ├── clipboard_tools.py     # read/write clipboard
│   ├── screen_tools.py        # screenshot, find_on_screen
│   └── system_tools.py        # open_application, list_windows, run_shell_command
│
├── services/
│   ├── tts_service.py         # TTSService: edge-tts → kokoro → pyttsx3
│   ├── stt_service.py         # STTService: Groq Whisper
│   └── screen_capture.py     # mss wrapper + Pillow encode
│
├── utils/
│   ├── key_store.py           # Fernet-encrypted API key storage
│   ├── logger.py              # Logging to ~/.nexus/nexus.log
│   └── image_utils.py         # Resize/compress image for API
│
└── assets/
    ├── icon.ico               # Tray icon
    ├── icon_active.png
    └── fonts/                 # Bundled Inter font (if needed)
```

---

## 11. Configuration Schema

`~/.nexus/config.json`:
```json
{
  "hotkeys": {
    "text_mode": "ctrl+space",
    "voice_mode": "ctrl+shift+space",
    "region_select": "ctrl+shift+s",
    "dismiss": "escape"
  },
  "llm": {
    "provider_priority": ["groq", "cerebras", "gemini"],
    "system_prompt_append": "",
    "max_tokens": 1024,
    "temperature": 0.7
  },
  "tts": {
    "enabled": true,
    "engine_priority": ["edge-tts", "kokoro", "pyttsx3"],
    "voice": "en-US-AriaNeural",
    "rate": "+0%",
    "pitch": "+0Hz"
  },
  "stt": {
    "mode": "push_to_talk",
    "language": "en",
    "vad_silence_ms": 1200
  },
  "pc_control": {
    "enabled": true,
    "require_confirm_shell": true,
    "mouse_move_duration": 0.3,
    "type_interval": 0.02,
    "disabled_tools": []
  },
  "ui": {
    "glow_color_idle": "#00AAFF",
    "glow_color_thinking": "#FFAA00",
    "glow_color_speaking": "#00FF88",
    "glow_color_error": "#FF3333",
    "glow_width_px": 18,
    "response_font_size": 16,
    "opacity": 0.92
  },
  "privacy": {
    "log_queries": false,
    "log_tool_calls": true
  }
}
```

API keys are stored separately in `~/.nexus/keys.enc` (Fernet-encrypted, key derived from machine ID).

---

## 12. Security & Safety Guardrails

### API Key Safety
- Keys stored encrypted using `cryptography.Fernet`
- Encryption key derived from `uuid.getnode()` (machine MAC address) — keys are machine-bound
- Keys never logged or displayed in plaintext after initial entry

### PC Control Safety
- `run_shell_command` requires an explicit in-overlay confirmation modal with the command text visible
- Tool calls are logged with timestamps to `~/.nexus/tool_log.jsonl`
- User can disable individual tools or the entire tool layer from settings
- LLM system prompt instructs it not to delete files, access sensitive directories, or exfiltrate data
- Optionally: implement an allowlist of safe application names for `open_application`

### Overlay Privacy
- Overlay never captures audio or screen without explicit user action (hotkey press)
- No telemetry or analytics in v1
- Queries are not logged by default (`log_queries: false`)

### API Data
- Groq and Cerebras do not train on API inputs per their ToS (as of 2025/2026)
- **Gemini free tier DOES use inputs for model improvement** — screen captures sent to Gemini carry this risk. Display a one-time warning on first vision query.

---

## 13. Build & Distribution

### Development Run
```bash
pip install -r requirements.txt
python main.py
```

### PyInstaller Build
```bash
pyinstaller build.spec
# Output: dist/NEXUS.exe (single file, ~120–180 MB)
```

`build.spec` includes:
- `--onefile` for single executable
- `--windowed` (no console window)
- `--icon=assets/icon.ico`
- Hidden imports: `PyQt6`, `edge_tts`, `mss`, `keyboard`, `pyautogui`
- Kokoro model weights bundled (or downloaded on first run to `~/.nexus/models/`)

### Installer (v2/distribution)
- Inno Setup script creates a `.exe` installer
- Installer registers NEXUS as a startup application (optional, user choice)
- Adds NEXUS to Windows startup via registry key `HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Run`
- Uninstaller cleans up `~/.nexus/` optionally

---

## 14. Monetization Roadmap

### Phase 1: Personal Use (Now → Month 1)
- Build and dogfood on own machine
- Zero cost, all free APIs
- Iterate on UX based on daily personal usage
- Goal: it genuinely replaces manual browser/search for at least 10 tasks per day

### Phase 2: Closed Beta (Month 2)
- Share with 5–10 trusted friends/developers
- Collect feedback via a simple Discord or Telegram group
- Fix top bugs, UX gaps, and edge cases
- Begin designing the paid tier API routing (swap Groq free → Groq paid on user's own key, OR proxy through a shared paid key)

### Phase 3: Public Launch (Month 3+)
**Pricing options (evaluate both):**

Option A — **Bring Your Own Key (BYOK)**
- NEXUS is free to download
- Users paste their own Groq/Gemini keys in settings
- Monetize via one-time purchase of Pro features: custom voice, advanced tools, memory

Option B — **Subscription with managed API**
- ₹149/month or ₹999/year
- Developer pays API costs at scale (Groq ~$0.18/1,000 queries → margin at ₹149/mo is very healthy)
- Users get zero-setup experience
- Stripe/Razorpay for payments; Firebase or Supabase for license validation

**Recommended: Start with BYOK (zero marginal cost), add subscription tier once you have user validation.**

### Distribution Channels
- GitHub Releases (primary)
- Product Hunt launch
- Reddit: r/ChatGPT, r/artificialintelligence, r/windows
- YouTube demo video (biggest driver for this category)
- Indie Hackers post

### Competitive Positioning
Closest competitors: Raycast AI (Mac only), Copilot (Microsoft, integrated, limited), FlowLauncher (no AI), OpenInterpreter (terminal, complex). NEXUS uniquely combines:
- Instant overlay UX (sub-200ms hotkey to visible)
- Voice-first option
- Visual context (screenshot region)
- Full PC control
- Free (BYOK) or very cheap

---

## 15. Known Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Groq rate limits hit during heavy use | Medium | Degrades UX | Multi-provider fallback router |
| edge-tts Microsoft service changes/breaks | Low | TTS unavailable | Kokoro offline fallback |
| PyAutoGUI blocked by some games/apps | Medium | PC control fails silently | Return clear error in tool result; inform user |
| PyInstaller antivirus false positives | High | Users scared to install | Code-sign the exe (Windows) — free via Certum open source cert |
| Gemini free tier training on user images | Certain | Privacy concern | Warn user; offer Gemini-off mode (text-only) |
| LLM hallucinates coordinates for PC control | Medium | Wrong clicks | Show pending tool calls in overlay before execution; add confirmation mode |
| `keyboard` lib requires admin on some Win11 builds | Low-Medium | Hotkeys don't work | Document; offer fallback (tray icon click to open) |
| High RAM usage (PyQt6 + Kokoro model loaded) | Low | Slow machines affected | Load Kokoro lazily on first offline TTS call; target <200MB baseline |

---

*Spec version 1.0 — written June 2026*
*Author: NEXUS Project*
*Status: Pre-development*
