# INSTRUCTION.md - Complete Beginner's Guide to Voice Assistant

Welcome! This guide assumes you have **never** used Python, Visual Studio
Code, Git, FastAPI, the OpenAI API, or speech recognition software before.
Every step is spelled out - you won't be asked to "just know" anything.

Grab a coffee, follow along in order, and don't skip steps even if they seem
obvious. By the end, you'll have a working AI voice assistant running on your
own computer.

---

## Table of Contents

1. [Installing Python](#1-installing-python)
2. [Installing Visual Studio Code](#2-installing-visual-studio-code)
3. [Installing Git](#3-installing-git)
4. [Required VS Code Extensions](#4-required-vs-code-extensions)
5. [Opening the Project](#5-opening-the-project)
6. [Creating a Virtual Environment](#6-creating-a-virtual-environment)
7. [Activating the Virtual Environment](#7-activating-the-virtual-environment)
8. [Installing Dependencies](#8-installing-dependencies)
9. [Creating the .env File](#9-creating-the-env-file)
10. [Obtaining OpenAI API Keys](#10-obtaining-openai-api-keys)
11. [Configuring Audio Devices](#11-configuring-audio-devices)
12. [Testing the Microphone](#12-testing-the-microphone)
13. [Running the Application](#13-running-the-application)
14. [Testing Voice Recognition](#14-testing-voice-recognition)
15. [Testing Speech Synthesis](#15-testing-speech-synthesis)
16. [Exporting Results](#16-exporting-results)
17. [Common Errors](#17-common-errors)
18. [Troubleshooting](#18-troubleshooting)
19. [FAQ](#19-faq)
20. [Security Recommendations](#20-security-recommendations)
21. [Next Learning Steps](#21-next-learning-steps)

---

## 1. Installing Python

Python is the programming language this project is written in. You need
version **3.12 or newer**.

### Windows

1. Go to **https://www.python.org/downloads/** in your browser.
2. Click the yellow **"Download Python 3.x.x"** button.
3. Run the downloaded installer.
4. **Critical step:** on the very first installer screen, check the box that
   says **"Add python.exe to PATH"** at the bottom, *before* clicking Install.

   ```
   [ Screenshot placeholder: Python installer first screen with
     "Add python.exe to PATH" checkbox highlighted ]
   ```

5. Click **"Install Now"** and wait for it to finish.
6. Click **Close**.

### macOS

1. Go to **https://www.python.org/downloads/** in your browser.
2. Click **"Download Python 3.x.x"** (the macOS installer, a `.pkg` file).
3. Open the downloaded file and click through **Continue -> Continue -> Agree
   -> Install**, entering your Mac password when asked.
4. Click **Close** when finished.

### Verify the installation

Open a terminal:
- **Windows:** press the Windows key, type `cmd`, press Enter.
- **macOS:** press `Cmd+Space`, type `Terminal`, press Enter.

Type this and press Enter:

```bash
python --version
```

If that shows an error on macOS, try:

```bash
python3 --version
```

**Expected output** (your exact number may differ, as long as it starts with 3.12 or higher):

```
Python 3.12.4
```

| Symptom | Meaning |
|---|---|
| `Python 3.12.x` printed | ✅ Success - continue to step 2 |
| `'python' is not recognized...` (Windows) | PATH wasn't set - reinstall and check the PATH box |
| `command not found: python` (macOS) | Use `python3` instead, or reinstall |

---

## 2. Installing Visual Studio Code

Visual Studio Code (VS Code) is the free code editor we'll use to open,
edit, and run the project.

1. Go to **https://code.visualstudio.com/**.
2. Click the big **Download** button (it detects your operating system
   automatically).
3. Run the installer:
   - **Windows:** double-click the `.exe`, accept the agreement, keep the
     default options, click **Next** through the wizard, then **Install**.
   - **macOS:** open the downloaded `.zip`, drag **Visual Studio Code.app**
     into your **Applications** folder.
4. Open VS Code once to confirm it launches.

   ```
   [ Screenshot placeholder: VS Code welcome screen on first launch ]
   ```

---

## 3. Installing Git

Git lets you download ("clone") the project from GitHub and track changes.
You can skip this step if you already have the project files as a `.zip` -
but Git is recommended and used throughout the rest of this guide.

### Windows

1. Go to **https://git-scm.com/download/win** - the download starts
   automatically.
2. Run the installer. Default options are fine for a beginner - keep
   clicking **Next**, then **Install**.

### macOS

1. Open **Terminal**.
2. Type:

   ```bash
   git --version
   ```

3. If Git isn't installed, macOS will prompt you to install the "Command
   Line Developer Tools." Click **Install** and wait for it to finish.

### Verify

```bash
git --version
```

**Expected output:**

```
git version 2.43.0
```

---

## 4. Required VS Code Extensions

Extensions add Python support to VS Code.

1. Open VS Code.
2. Click the **Extensions** icon in the left sidebar (it looks like four
   squares, one detached).
3. Search for and install each of these (click **Install** on each):

| Extension | Publisher | Purpose |
|---|---|---|
| Python | Microsoft | Core Python language support |
| Pylance | Microsoft | Fast autocompletion and type checking |
| Ruff | Astral Software | Code linting/formatting |

```
[ Screenshot placeholder: Extensions panel with "Python" search results ]
```

> Tip: when you open the project folder (next step), VS Code will pop up a
> notification offering to install these automatically - you can click
> **Install All** there instead.

---

## 5. Opening the Project

### Option A - Download as ZIP (simplest)

1. On the project's GitHub page, click the green **Code** button ->
   **Download ZIP**.
2. Extract the ZIP file somewhere easy to find, like your Desktop.

### Option B - Clone with Git (recommended)

1. Open a terminal.
2. Navigate to where you want the project (e.g. your Desktop):

   ```bash
   cd Desktop
   ```

3. Clone it:

   ```bash
   git clone https://github.com/your-username/voice-assistant.git
   ```

### Open it in VS Code

1. In VS Code, go to **File -> Open Folder...** (macOS: **File -> Open...**).
2. Select the `voice-assistant` folder.
3. Click **Select Folder** / **Open**.

```
[ Screenshot placeholder: VS Code Explorer panel showing the project's
  file list after opening the folder ]
```

You should see files like `main.py`, `README.md`, and folders like
`static/` and `templates/` in the left-hand Explorer panel.

---

## 6. Creating a Virtual Environment

A **virtual environment** is an isolated, private copy of Python just for
this project, so its dependencies don't conflict with anything else on your
computer.

1. In VS Code, open the integrated terminal: **Terminal -> New Terminal**
   (or press `` Ctrl+` ``).
2. Make sure you're in the project folder (it should say `voice-assistant`
   in the terminal prompt).
3. Run:

   ```bash
   python -m venv .venv
   ```

   (macOS, if `python` doesn't work: `python3 -m venv .venv`)

This creates a new hidden folder called `.venv` containing a private Python
installation. It takes a few seconds and produces no output when successful.

**Expected result:** a new `.venv` folder appears in the Explorer panel
(you may need to click the refresh icon, or it may be hidden by default -
that's fine, it's working correctly either way).

---

## 7. Activating the Virtual Environment

"Activating" tells your terminal to use the project's private Python instead
of your computer's main Python.

### Windows (Command Prompt)

```bash
.venv\Scripts\activate
```

### Windows (PowerShell)

```powershell
.venv\Scripts\Activate.ps1
```

> If PowerShell shows a red error about "running scripts is disabled," run
> this once, then try activating again:
> ```powershell
> Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
> ```

### macOS

```bash
source .venv/bin/activate
```

**Expected result:** your terminal prompt now starts with `(.venv)`, like:

```
(.venv) C:\Users\You\Desktop\voice-assistant>
```

```
(.venv) yourname@MacBook voice-assistant %
```

You'll need to do this **every time** you open a new terminal to work on the
project (VS Code's built-in terminal usually does this automatically once
you've selected the right interpreter - see step 8).

---

## 8. Installing Dependencies

With the virtual environment activated, install the project's required
packages:

```bash
pip install -r requirements.txt
```

This downloads and installs FastAPI, the OpenAI SDK, and a handful of other
lightweight libraries. It should take under a minute on a normal internet
connection.

**Expected output (abridged):**

```
Collecting fastapi==0.115.6
  Downloading fastapi-0.115.6-py3-none-any.whl
...
Successfully installed fastapi-0.115.6 openai-1.59.6 pydantic-2.10.5 ...
```

Now tell VS Code to use this environment:

1. Press `Ctrl+Shift+P` (macOS: `Cmd+Shift+P`) to open the Command Palette.
2. Type **"Python: Select Interpreter"** and press Enter.
3. Choose the one that mentions `.venv` (usually listed first, marked
   "Recommended").

```
[ Screenshot placeholder: Command Palette showing interpreter list with
  the .venv option highlighted ]
```

---

## 9. Creating the .env File

The `.env` file stores your private settings (like your API key) outside of
the code, so you never accidentally share secrets.

1. In the VS Code Explorer, find the file **`.env.example`**.
2. Right-click it -> **Copy**, then right-click the folder -> **Paste**.
3. Rename the copy to exactly **`.env`** (no `.example`).

Or, from the terminal:

```bash
# Windows
copy .env.example .env

# macOS
cp .env.example .env
```

4. Open `.env` in VS Code (double-click it) and find this line:

   ```
   OPENAI_API_KEY=sk-your-api-key-here
   ```

   Leave it for now - you'll fill in a real key in the next step.

> `.env` is listed in `.gitignore`, so it will never be uploaded if you push
> this project to GitHub. That's intentional and important - see
> [Security Recommendations](#20-security-recommendations).

---

## 10. Obtaining OpenAI API Keys

The assistant's "brain" is powered by OpenAI. You need an API key (different
from a ChatGPT login) and a small amount of billing credit.

1. Go to **https://platform.openai.com/signup** and create an account (or
   log in if you already have one).
2. Go to **https://platform.openai.com/api-keys**.
3. Click **"Create new secret key."**
4. Give it a name, e.g. `voice-assistant`, and click **Create secret key**.
5. **Copy the key immediately** - it starts with `sk-` and is only shown
   once. Store it somewhere safe (like a password manager).

   ```
   [ Screenshot placeholder: OpenAI dashboard "Create new secret key"
     dialog with the generated key partially visible ]
   ```

6. Go to **https://platform.openai.com/settings/organization/billing** and
   add a payment method / a small amount of credit. The models this project
   uses by default (`gpt-4o-mini` family) are inexpensive, but the API will
   not respond without any billing set up.
7. Back in VS Code, open your `.env` file and replace the placeholder:

   ```
   OPENAI_API_KEY=sk-abc123...your-real-key...xyz
   ```

8. Save the file (`Ctrl+S` / `Cmd+S`).

| Symptom | Fix |
|---|---|
| Key doesn't start with `sk-` | You copied the wrong text - go back to the API keys page |
| "Insufficient quota" error later | Add billing credit at the link above |

---

## 11. Configuring Audio Devices

This app records audio through your **browser**, not through Python directly
- so there's nothing extra to install. You just need to make sure your
operating system has a working microphone selected.

### Windows

1. Right-click the speaker icon in the taskbar -> **Sound settings**.
2. Under **Input**, confirm a microphone is listed and the level bar moves
   when you speak.

### macOS

1. Open **System Settings -> Sound -> Input**.
2. Confirm a microphone is listed and the input level bar responds to your
   voice.

```
[ Screenshot placeholder: OS sound settings showing an active microphone
  input level meter ]
```

If you use a headset or USB microphone, make sure it's selected as the
**default input device** - the browser will use whatever your OS considers
the default.

---

## 12. Testing the Microphone

Once the app is running (next section covers how to start it), use its
built-in test page before jumping into a real conversation:

1. Open the app in your browser at `http://127.0.0.1:8000`.
2. Click **Microphone Test** in the left sidebar.
3. Click **Start test recording**, say a sentence, then click **Stop
   recording**.
4. The recording appears in an audio player - click play to confirm you can
   hear yourself.
5. Click **Transcribe recording** to confirm OpenAI can understand it; the
   text should appear below.

```
[ Screenshot placeholder: Microphone Test view with waveform bars active
  during recording ]
```

If your browser asks **"Allow voiceassistant to use your microphone?"**,
click **Allow** - this is expected and required.

---

## 13. Running the Application

You have two ways to start the app.

### Option A - One-click scripts (easiest, after setup above)

- **Windows:** double-click **`Start App.bat`**.
- **macOS:** double-click **`Start App (Mac).command`**.
  - If macOS says the file "cannot be opened because it is from an
    unidentified developer": right-click the file -> **Open** -> confirm
    **Open** in the dialog. You only need to do this once.

The script creates the virtual environment (if needed), installs
dependencies, checks your `.env` file, and opens your browser automatically.

### Option B - Manual (from VS Code's terminal)

With the virtual environment activated (step 7):

```bash
uvicorn main:app --reload
```

**Expected output:**

```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Application startup complete.
```

Then open **http://127.0.0.1:8000** in your browser.

```
[ Screenshot placeholder: Voice Assistant dashboard "Voice Chat" view
  freshly loaded in the browser ]
```

To stop the server at any time, click into the terminal and press `Ctrl+C`.

---

## 14. Testing Voice Recognition

1. On the **Voice Chat** tab, click the round microphone button.
2. It turns red and the "live signal" bars start moving - speak a question,
   e.g. *"What's a good name for a houseplant?"*
3. Click the microphone button again to stop.
4. Within a second or two, your words appear as a message bubble on the
   right side of the chat, and the assistant's reply streams in on the left.

**Expected behavior:** your transcribed text should closely match what you
said. Minor punctuation differences are normal.

If nothing appears, see [Common Errors](#17-common-errors) below.

---

## 15. Testing Speech Synthesis

By default, **"Speak replies aloud"** is checked in the Voice Chat panel, so
you should automatically hear the assistant's reply read aloud after it
finishes streaming.

To try different voices:

1. Go to the **Settings** tab.
2. Choose a different voice from the **Voice** dropdown (e.g. `nova` or
   `onyx`).
3. Click **Save settings**.
4. Return to **Voice Chat** and send another message - the reply will now
   use the new voice.

```
[ Screenshot placeholder: Settings view with the Voice dropdown open ]
```

---

## 16. Exporting Results

Every conversation is saved automatically to a local SQLite database
(`voice_assistant.db`) as you chat - there's nothing to manually save.

To export a specific conversation as a text file:

1. Go to the **History** tab.
2. Find the conversation you want.
3. Click the **download icon** on the right of that row.
4. A `.md` (Markdown) file downloads containing the full transcript with
   timestamps - you can open it in any text editor.

To permanently delete a conversation, click the **trash icon** on that row
instead (this cannot be undone).

---

## 17. Common Errors

| Error message | Cause | Fix |
|---|---|---|
| `'uvicorn' is not recognized` / `command not found: uvicorn` | Virtual environment not activated, or dependencies not installed | Repeat steps 7 and 8 |
| `ModuleNotFoundError: No module named 'fastapi'` | Same as above | Repeat steps 7 and 8 |
| `OPENAI_API_KEY is missing or invalid` (shown in the app) | `.env` file missing, or key not set | Repeat steps 9 and 10 |
| Browser shows "This site can't be reached" | Server isn't running | Repeat step 13 |
| `Address already in use` when starting | Port 8000 is already used by something else | Run `uvicorn main:app --port 8001` and open `http://127.0.0.1:8001` instead |
| Microphone button does nothing | Browser denied microphone permission | Check your browser's site settings (click the padlock icon in the address bar) and allow microphone access, then reload the page |
| `401 Unauthorized` from OpenAI | Invalid or revoked API key | Generate a new key (step 10) |
| `429 Too Many Requests` | Rate limit or no billing credit | Check usage limits and billing on the OpenAI dashboard |

---

## 18. Troubleshooting

**The app starts but the page looks unstyled / broken.**
Make sure you're running the app from the project's root folder (where
`main.py` lives) - the CSS and JS are served from `static/`, which is a
relative path.

**Nothing happens when I click the microphone button.**
Open your browser's Developer Tools (`F12`) -> **Console** tab and look for a
red error message. Most commonly this is a denied microphone permission -
see the Common Errors table above.

**The assistant replies with an error instead of a normal message.**
Open `/api/health` in your browser (e.g. `http://127.0.0.1:8000/api/health`)
to confirm `"openai_configured": true`. If it's `false`, your `.env` file's
`OPENAI_API_KEY` isn't being picked up - double check the filename is
exactly `.env` (not `.env.txt`) and that you restarted the server after
editing it.

**Changes I make to the code don't seem to appear.**
If you started the server with `uvicorn main:app --reload`, it should
auto-reload. If you used one of the one-click scripts, stop it (`Ctrl+C`)
and start it again after saving your changes.

**I want to completely start over.**
Delete the `.venv` folder and the `voice_assistant.db` file, then repeat
from step 6.

---

## 19. FAQ

**Do I need to know how to code to use this?**
No - following this guide is enough to run and use the assistant. Editing
its behavior (like the system prompt) can be done entirely from the
Settings tab in the browser.

**Is this free to use?**
The software itself is free and open source (MIT License). OpenAI charges
per API request based on usage - the default models are inexpensive, but
it is not free to run.

**Does my audio get saved anywhere?**
No. Recordings and generated speech are processed in memory only and are
never written to disk on the server or in the browser.

**Can I use this without an internet connection?**
No - both speech recognition and the AI conversation require calls to
OpenAI's servers.

**Can multiple people use it at the same time?**
The app is designed for a single local user. Conversation history is shared
process-wide rather than per-account.

**Which browsers are supported?**
Recent versions of Chrome, Edge, Firefox, and Safari all support the
microphone and audio APIs this project uses.

---

## 20. Security Recommendations

- **Never commit your `.env` file** to GitHub or share it with anyone - it
  contains your private API key. This project's `.gitignore` already
  excludes it, so don't remove that line.
- **Rotate your key if it leaks.** If you ever accidentally share your key,
  revoke it immediately at
  https://platform.openai.com/api-keys and create a new one.
- **Set a usage limit.** In the OpenAI dashboard under **Limits**, set a
  monthly budget cap so an unexpected bug (or bill) can't run away on you.
- **Keep this app on your local network** unless you understand the
  implications of exposing it publicly. If you do deploy it publicly, put it
  behind authentication - as shipped, anyone who can reach the server can
  use your API key's quota.
- **Keep dependencies up to date.** Periodically run
  `pip install -r requirements.txt --upgrade` to pick up security fixes.

---

## 21. Next Learning Steps

Once you're comfortable running the project, here's where to go deeper:

| Topic | Why it helps | Where to start |
|---|---|---|
| Python basics | Understand and modify `main.py` and the services | https://docs.python.org/3/tutorial/ |
| FastAPI | Add new API routes | https://fastapi.tiangolo.com/tutorial/ |
| Pydantic | Understand the data models in `schemas.py` | https://docs.pydantic.dev/latest/ |
| OpenAI Responses API | Add new AI capabilities (tools, structured output) | https://platform.openai.com/docs/api-reference/responses |
| SQL / SQLite | Understand or extend `repository.py` | https://www.sqlitetutorial.net/ |
| Git & GitHub | Track your changes and share your project | https://docs.github.com/get-started |

Good luck, and enjoy building on top of your new voice assistant!
