#!/usr/bin/env bash
# Voice Assistant - macOS startup script
# Double-click this file in Finder to set up (first run) and launch the app.

set -uo pipefail
cd "$(dirname "$0")"

echo "======================================================="
echo "  Voice Assistant - Startup (Was made by Oleh Datsyk)"
echo "======================================================="
echo

fail() {
    echo
    echo "------------------------------------------------------------"
    echo "Startup did not complete successfully. See INSTRUCTION.md"
    echo "for troubleshooting steps, or the Troubleshooting section"
    echo "of README.md."
    echo "------------------------------------------------------------"
    echo
    read -n 1 -s -r -p "Press any key to close this window..."
    exit 1
}

# ------------------------------------------------------------------
# 1. Verify Python is installed
# ------------------------------------------------------------------
echo "[1/7] Checking for Python..."
PYTHON_BIN=""
if command -v python3 >/dev/null 2>&1; then
    PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_BIN="python"
fi

if [ -z "$PYTHON_BIN" ]; then
    echo
    echo "ERROR: Python was not found on this computer."
    echo "Please install Python 3.12 or newer from https://www.python.org/downloads/"
    fail
fi

PY_VERSION="$("$PYTHON_BIN" --version 2>&1)"
echo "      Found $PY_VERSION"
echo

# ------------------------------------------------------------------
# 2. Create the virtual environment if it does not exist
# ------------------------------------------------------------------
echo "[2/7] Checking for virtual environment..."
if [ ! -f ".venv/bin/activate" ]; then
    echo "      No virtual environment found - creating one in .venv ..."
    "$PYTHON_BIN" -m venv .venv || fail
    echo "      Virtual environment created."
else
    echo "      Virtual environment already exists."
fi
echo

# ------------------------------------------------------------------
# 3. Activate the virtual environment
# ------------------------------------------------------------------
echo "[3/7] Activating virtual environment..."
# shellcheck disable=SC1091
source ".venv/bin/activate" || fail
echo "      Activated."
echo

# ------------------------------------------------------------------
# 4. Install / update dependencies
# ------------------------------------------------------------------
echo "[4/7] Installing dependencies (this may take a minute the first time)..."
python -m pip install --upgrade pip --quiet || fail
pip install -r requirements.txt --quiet || fail
echo "      Dependencies installed."
echo

# ------------------------------------------------------------------
# 5. Verify the .env file exists
# ------------------------------------------------------------------
echo "[5/7] Checking configuration..."
if [ ! -f ".env" ]; then
    echo "      No .env file found - creating one from .env.example"
    cp ".env.example" ".env"
    echo
    echo "      IMPORTANT: Open the new .env file and set your OPENAI_API_KEY"
    echo "      before using voice or chat features. See INSTRUCTION.md for help."
    echo
else
    echo "      .env file found."
fi
echo

# ------------------------------------------------------------------
# 6. Reminder about microphone access
# ------------------------------------------------------------------
echo "[6/7] Microphone note:"
echo "      Voice recording happens in your browser. When the app opens,"
echo "      click \"Allow\" if your browser asks for microphone permission."
echo "      macOS may also separately ask to allow your browser to use the"
echo "      microphone the first time - approve that too."
echo

# ------------------------------------------------------------------
# 7. Launch the application
# ------------------------------------------------------------------
echo "[7/7] Starting Voice Assistant..."
echo "      Once the server is running, your browser will open at:"
echo "      http://127.0.0.1:8000"
echo
echo "      Press CTRL+C in this window to stop the server."
echo "============================================================"
echo

( sleep 2 && open "http://127.0.0.1:8000" ) &

python -m uvicorn main:app --host 127.0.0.1 --port 8000
STATUS=$?

if [ $STATUS -ne 0 ]; then
    echo
    echo "ERROR: The application stopped unexpectedly. See the messages above."
    fail
fi
