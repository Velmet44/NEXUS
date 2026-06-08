# NEXUS Prototype

NEXUS is a Windows-only AI overlay assistant prototype. It runs as a tray app, opens a translucent always-on-top overlay with `Ctrl+Space`, accepts typed prompts, can attach a selected screen region, streams LLM responses, and can optionally speak responses.

## Setup

Use Python 3.11 or newer on Windows 10/11.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

If the `keyboard` package cannot register global hotkeys on your Windows build, click the NEXUS tray icon to toggle the overlay.

## Build EXE

To build a folder-based Windows executable:

```powershell
.\build_exe.bat
```

The output is `dist\NEXUS\NEXUS.exe`. The build uses PyInstaller `--onedir` and `--windowed`, so the app starts in the system tray without opening a terminal window.

## API Keys

For local testing, create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_key
GEMINI_API_KEY=your_gemini_key
CEREBRAS_API_KEY=
```

Multiple keys are supported for testing. Separate them with commas and NEXUS rotates through them in order for each provider request:

```env
GROQ_API_KEY=key_1,key_2,key_3
GEMINI_API_KEY=key_1,key_2
```

The app also reads provider keys from environment variables, which take priority over `.env` values:

```powershell
$env:GROQ_API_KEY="..."
$env:CEREBRAS_API_KEY="..."
$env:GEMINI_API_KEY="..."
python main.py
```

Text prompts use Groq first, then Cerebras, then Gemini. Prompts with an attached image route to Gemini. If no key is configured or a provider fails, the local mock provider streams a short diagnostic response so the UI remains usable.

## Controls

- `Ctrl+Space`: show or hide overlay
- `Ctrl+F`: focus or unfocus the overlay input
- `Ctrl+Shift+S`: select a screen region and attach it to the next prompt
- `Enter`: submit typed prompt
- `Escape`: unfocus the input; only the input bar remains interactive and desktop clicks pass through everywhere else
- Tray icon click: show or hide overlay

## Architecture

- `nexus/ui`: PyQt6 tray, overlay, input bar, response panel, region selector
- `nexus/core`: Qt event bus, hotkey daemon, session state
- `nexus/llm`: provider interface, OpenAI-compatible providers, Gemini provider, router
- `nexus/services`: screen capture and TTS fallback chain
- `nexus/tools`: isolated safe tool dispatcher
- `nexus/config.py`: JSON config loader

Network calls and TTS run off the Qt main thread. UI code does not call provider APIs directly except through the router worker.

## Safe Tools

The v1 tool dispatcher supports clipboard read/write, opening allowlisted apps, mouse click, and typing. Mouse click and typing require confirmation by default. Shell command execution is intentionally not implemented.

## Not Implemented Yet

- Full autonomous tool-calling loop
- Voice input/STT
- Settings window and encrypted key store
- Installer and PyInstaller build file
- Multi-monitor support
- Persistent memory
- Advanced theming or animations
- Shell command execution

## Known Issues

- Global hotkeys may require administrator privileges on some machines.
- Edge TTS uses a temporary MP3 and `playsound`; if it fails, `pyttsx3` or Windows SAPI is attempted.
- Gemini free-tier privacy behavior should be reviewed before sending sensitive screenshots.
- This is a source-run prototype, not a packaged application.
