# Voice Assistant

> **Live demo:** [voice-assistant-pe92.onrender.com](https://voice-assistant-pe92.onrender.com) · **Repository:** [OlehDatsyk/voice-assistant](https://github.com/OlehDatsyk/voice-assistant)
>
> Hosted on Render's free plan, so the first visit after a quiet spell can take up to a minute while the service wakes up.

A production-ready AI voice assistant: speak or type to it, it reasons with an
LLM over the **OpenAI Responses API**, remembers the conversation, streams its
reply back in real time, and speaks the answer aloud.

Built with **FastAPI**, **Pydantic v2**, **SQLite**, and a dependency-free
HTML/CSS/JS dashboard - no build tooling required.

> New to Python, VS Code, or APIs in general? Use **[INSTRUCTION.md](INSTRUCTION.md)**
> instead - it's a from-zero, beginner-friendly walkthrough. This README is the
> technical reference.

---

## Table of Contents

- [Features](#features)
- [Voice AI Architecture](#voice-ai-architecture)
- [Speech-to-Text](#speech-to-text)
- [Text-to-Speech](#text-to-speech)
- [Audio Processing](#audio-processing)
- [OpenAI Integration](#openai-integration)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Visual Studio Code Setup](#visual-studio-code-setup)
- [Running the Application](#running-the-application)
- [Configuration Reference](#configuration-reference)
- [API Reference](#api-reference)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Future Improvements](#future-improvements)
- [License](#license)

---

## Features

| Category | Capability |
|---|---|
| Voice input | Browser microphone recording, real-time waveform visualization, speech recognition via OpenAI |
| AI conversation | Streamed replies, per-conversation memory, editable system prompt, structured-output intent classification |
| Voice output | Text-to-speech playback with a choice of voices |
| Dashboard | Voice Chat, History, Settings, and Microphone Test views |
| UX | Dark mode / light mode, fully responsive layout, conversation export to Markdown |
| Storage | Local SQLite database - no external database server needed |

---

## Voice AI Architecture

The project follows **Clean Architecture**: dependencies point inward, and the
AI provider, database, and web framework are all replaceable details rather
than the core of the design.

```
                         ┌─────────────────────────┐
                         │   Browser Dashboard      │
                         │ (templates/, static/js)  │
                         │  mic capture · playback   │
                         └────────────┬─────────────┘
                                      │ HTTP / SSE
                         ┌────────────▼─────────────┐
                         │   Presentation Layer      │
                         │        main.py            │
                         │   FastAPI routes only      │
                         └────────────┬─────────────┘
                                      │
                 ┌────────────────────┼────────────────────┐
                 │                    │                    │
     ┌───────────▼──────────┐ ┌───────▼────────┐ ┌─────────▼─────────┐
     │ conversation_service  │ │  stt_service    │ │   tts_service      │
     │  (application logic)  │ │ (speech -> text) │ │  (text -> speech)   │
     └───────────┬──────────┘ └───────┬────────┘ └─────────┬─────────┘
                 │                    │                    │
     ┌───────────▼──────────┐         └─────────┬──────────┘
     │      ai_service        │                   │
     │ OpenAI Responses API   │◄──────────────────┘
     └───────────┬──────────┘
                 │
     ┌───────────▼──────────┐        ┌────────────────────┐
     │      repository        │◄──────►│    database.py      │
     │  (data access layer)   │        │  SQLite (stdlib)     │
     └────────────────────────┘        └────────────────────┘

     schemas.py (Pydantic v2)  - shared domain contracts, used by every layer
     config.py / logger.py     - cross-cutting infrastructure
```

**Layer responsibilities:**

- **Presentation** (`main.py`, `templates/`, `static/`) - HTTP routes and the
  browser UI. Contains no business logic; it validates input with Pydantic and
  delegates to services.
- **Application** (`conversation_service.py`) - orchestrates a full
  conversation turn: persist the user's message, build recent-history context,
  call the AI service, persist the reply.
- **Domain** (`schemas.py`) - framework-agnostic Pydantic models shared by
  every layer (`Message`, `Conversation`, `VoiceIntent`, request/response
  contracts).
- **Services** (`ai_service.py`, `stt_service.py`, `tts_service.py`) - each
  wraps exactly one external capability of the OpenAI API.
- **Infrastructure** (`database.py`, `repository.py`, `config.py`,
  `logger.py`) - SQLite persistence, environment configuration, logging.

---

## Speech-to-Text

1. The browser records microphone audio with the `MediaRecorder` API
   (`static/js/audio-recorder.js`) as a compact WebM/Opus blob - nothing is
   saved to your computer's disk.
2. The blob is uploaded to `POST /api/transcribe`.
3. `stt_service.py` forwards it to OpenAI's audio transcription endpoint
   (`OPENAI_TRANSCRIPTION_MODEL`, default `gpt-4o-mini-transcribe`) and returns
   plain text.
4. The transcribed text is sent into the same streaming chat pipeline as a
   typed message - voice and text share one code path.

## Text-to-Speech

1. Once the assistant's streamed reply finishes, the frontend calls
   `POST /api/speak` with the full reply text and the selected voice.
2. `tts_service.py` streams synthesized MP3 audio back from OpenAI's audio
   speech endpoint (`OPENAI_TTS_MODEL`, default `gpt-4o-mini-tts`) using
   `StreamingResponse` - playback can begin before the whole file has arrived.
3. The browser plays the audio via the Web Audio `Audio` object; the blob URL
   is revoked after playback to avoid leaking memory.
4. Eight voices are available out of the box: `alloy`, `echo`, `fable`,
   `onyx`, `nova`, `shimmer`, `coral`, `verse`.

## Audio Processing

- All recording, decoding, and visualization happens **client-side** in the
  browser using the Web Audio API (`AnalyserNode` + `requestAnimationFrame`)
  - this is what drives the "live signal" waveform bars.
- Audio is only ever held in memory (as a `Blob` in the browser, as raw
  `bytes` in FastAPI) - the server never writes recordings or generated
  speech to disk, which keeps the repository and runtime storage footprint
  small.
- The Microphone Test view lets you verify recording, playback, and
  transcription independently of the main chat flow.

## OpenAI Integration

The project uses the **OpenAI Responses API** (`client.responses.stream`,
`client.responses.parse`) rather than the legacy Chat Completions API:

- **Streaming** - `ai_service.stream_reply()` opens a `responses.stream()`
  context manager and yields `response.output_text.delta` events as they
  arrive, so the UI can render tokens as they're generated.
- **Structured output** - `ai_service.classify_intent()` uses
  `responses.parse()` with a Pydantic model (`schemas.VoiceIntent`) passed as
  `text_format`, so the model's JSON output is guaranteed to match the schema.
  This is exposed at `POST /api/chat/intent` and demonstrates how to extend
  the assistant with reliable, typed command parsing (e.g. "set a reminder"
  vs. "play music" vs. general conversation).
- **Prompt engineering** - the system prompt (editable from the Settings tab)
  instructs the model to reply concisely and conversationally, since replies
  are read aloud.
- **Memory** - the last `MAX_HISTORY_MESSAGES` messages of a conversation are
  loaded from SQLite and sent as context on every turn.

---

## Project Structure

The project intentionally keeps a **flat layout** - most files live in the
repository root, and folders are only used where they genuinely group related
assets (web assets, tests).

```
voice-assistant/
├── main.py # FastAPI app & routes (presentation layer)
├── config.py # Environment-based settings (Pydantic v2)
├── logger.py # Logging configuration
├── database.py # SQLite connection & schema
├── repository.py # Conversation/message data access
├── schemas.py # Shared Pydantic v2 domain & API models
├── ai_service.py # OpenAI Responses API wrapper (chat, structured output)
├── stt_service.py # Speech-to-text service
├── tts_service.py # Text-to-speech service
├── conversation_service.py # Conversation orchestration (application layer)
├── runtime_state.py # In-memory, user-adjustable runtime settings
├── requirements.txt # Production dependencies
├── requirements-dev.txt # + testing / linting dependencies
├── pyproject.toml # Project metadata, ruff & pytest config
├── .env.example # Environment variable template
├── .gitignore
├── LICENSE
├── README.md
├── INSTRUCTION.md # Beginner installation guide
├── Start App.bat # Windows one-click startup script
├── Start App (Mac).command # macOS one-click startup script
├── static/
│   ├── css/style.css # Design system & UI styling
│   ├── js/app.js # Dashboard application logic
│   ├── js/audio-recorder.js # Mic recording + waveform visualizer
│   └── icons/*.svg # Lightweight icon set
├── templates/
│   └── index.html # Dashboard shell (Jinja2)
├── tests/
│   ├── conftest.py
│   ├── test_health.py
│   └── test_repository.py
└── .vscode/ # Editor settings, launch config, extensions
```

---

## Installation

### Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.12+ | [python.org/downloads](https://www.python.org/downloads/) |
| An OpenAI API key | - | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) |
| A modern browser | Chrome, Edge, Firefox, Safari | Needed for microphone access |

### Quick start

```bash
# 1. Clone the repository
git clone https://github.com/your-username/voice-assistant.git
cd voice-assistant

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure your environment
cp .env.example .env # Windows: copy .env.example .env
# then open .env and set OPENAI_API_KEY

# 5. Run the app
uvicorn main:app --reload
```

Open **http://127.0.0.1:8000** in your browser.

Prefer a guided, click-by-click walkthrough (including installing Python and
VS Code themselves)? See **[INSTRUCTION.md](INSTRUCTION.md)**.

---

## Visual Studio Code Setup

1. Open the project folder in VS Code: `File -> Open Folder...` -> select
   `voice-assistant`.
2. Install the recommended extensions when prompted (or open the Extensions
   panel and install from `.vscode/extensions.json`):
   - **Python** (`ms-python.python`)
   - **Pylance** (`ms-python.vscode-pylance`)
   - **Ruff** (`charliermarsh.ruff`)
3. Select the interpreter: `Ctrl+Shift+P` / `Cmd+Shift+P` -> **Python: Select
   Interpreter** -> choose `.venv` (created during installation).
4. Run the app with the built-in debug configuration: open the **Run and
   Debug** panel (`Ctrl+Shift+D`) and choose **Run Voice Assistant
   (uvicorn)**, or press `F5`. Breakpoints in any route or service work as
   expected.
5. Alternatively, use the integrated terminal (`` Ctrl+` ``) and run
   `uvicorn main:app --reload` directly.

---

## Running the Application

```bash
# Development (auto-reloads on file changes)
uvicorn main:app --reload

# Production-style (no reload, bind to all interfaces)
uvicorn main:app --host 0.0.0.0 --port 8000
```

Or simply double-click **`Start App.bat`** (Windows) or
**`Start App (Mac).command`** (macOS) after your `.env` file is configured -
both scripts create the virtual environment, install dependencies, and launch
the app for you.

---

## Configuration Reference

All configuration lives in `.env` (see `.env.example`). Key variables:

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | *(required)* | Your OpenAI API key |
| `OPENAI_CHAT_MODEL` | `gpt-4o-mini` | Model used for conversation via the Responses API |
| `OPENAI_TRANSCRIPTION_MODEL` | `gpt-4o-mini-transcribe` | Speech-to-text model |
| `OPENAI_TTS_MODEL` | `gpt-4o-mini-tts` | Text-to-speech model |
| `OPENAI_TTS_VOICE` | `alloy` | Default voice |
| `MAX_HISTORY_MESSAGES` | `20` | Messages of memory kept per conversation |
| `DATABASE_PATH` | `voice_assistant.db` | SQLite file location |
| `APP_HOST` / `APP_PORT` | `127.0.0.1` / `8000` | Bind address |
| `LOG_LEVEL` | `INFO` | Python logging level |

---

## API Reference

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Dashboard UI |
| `GET` | `/api/health` | Service health & OpenAI configuration status |
| `GET` | `/api/conversations` | List conversation summaries |
| `GET` | `/api/conversations/{id}` | Fetch a conversation with full message history |
| `DELETE` | `/api/conversations/{id}` | Delete a conversation |
| `GET` | `/api/conversations/{id}/export` | Export a conversation as Markdown |
| `POST` | `/api/chat/stream` | Send a message, receive a streamed SSE reply |
| `POST` | `/api/chat/intent` | Classify a message into a structured `VoiceIntent` |
| `POST` | `/api/transcribe` | Upload audio, receive transcribed text |
| `POST` | `/api/speak` | Synthesize speech audio (MP3) for given text |
| `GET` | `/api/settings` | Get current voice / model / system prompt |
| `POST` | `/api/settings` | Update voice and/or system prompt |

Interactive OpenAPI docs are available at **`/docs`** while the app is running.

---

## Testing

```bash
pip install -r requirements-dev.txt
pytest
```

Tests cover the repository (SQLite) layer and the endpoints that don't
require a live OpenAI API key. Endpoints that call OpenAI are intentionally
excluded from the default test run to keep `pytest` runnable without an API
key or network access.

GitHub Actions runs `ruff check .` and the tests on every push to `main` and
every pull request.

---

## Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| `ModuleNotFoundError` on startup | Virtual environment not activated, or dependencies not installed | Activate `.venv`, then `pip install -r requirements.txt` |
| "OpenAI API key is missing or invalid" | `.env` missing or `OPENAI_API_KEY` unset | Copy `.env.example` to `.env` and set a real key starting with `sk-` |
| Browser doesn't ask for microphone permission | Site opened over `http://` from a non-localhost address | Use `http://127.0.0.1:8000` or `http://localhost:8000` - browsers require a secure context for microphone access |
| Transcription returns empty text | Recording too short, or silent | Speak clearly for at least 1-2 seconds; check the Microphone Test tab |
| `Address already in use` | Another process is using port 8000 | `uvicorn main:app --port 8001` or stop the other process |
| Streaming reply never starts | Invalid or expired API key, or no internet access | Check `/api/health`, verify your key and billing status on OpenAI's dashboard |
| `.venv\Scripts\activate` fails in PowerShell | Script execution disabled | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that PowerShell window, then retry |

---

## Future Improvements

- Wake-word ("Hey Nova") activation using a lightweight on-device model
- Multi-language transcription and reply auto-detection
- Function calling / tool use (e.g. real reminders, calendar, smart-home control)
- User accounts and per-user conversation isolation
- WebSocket transport as an alternative to SSE for bidirectional streaming
- Optional local (offline) STT/TTS backends for privacy-sensitive deployments

---

## License

Released under the [MIT License](LICENSE).
