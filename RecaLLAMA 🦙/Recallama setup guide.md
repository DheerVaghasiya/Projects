# Running RecaLLAMA Locally — Windows & macOS Setup Guide

> **Note:** RecaLLAMA needs Python and Ollama running on your machine, neither of which iOS
> (iPhone/iPad) supports. This guide covers **Windows** and **macOS** — the two places this
> project can actually run.

---

## PART 1: Running RecaLLAMA on Windows

### Step 1 — Check if Python is installed
Open **PowerShell** (search "PowerShell" in the Start menu) and type:
```powershell
python --version
```
- If you see something like `Python 3.11.x` → good, skip to Step 2.
- If you get an error or it opens the Microsoft Store → go to https://python.org/downloads, download the latest version, run the installer, and **make sure you tick "Add Python to PATH"** during install. Then close and reopen PowerShell and try `python --version` again.

### Step 2 — Check if Ollama is installed
```powershell
ollama --version
```
- If you get a version number → skip to Step 3.
- If not found → go to https://ollama.com/download, download the Windows installer, run it (it installs and starts running automatically in the background).

### Step 3 — Pull a model
Still in PowerShell:
```powershell
ollama pull llama3.2
```
This downloads the model (a few GB — may take a few minutes depending on your internet). Wait until it says `success`.

### Step 4 — Unzip the project
Find `recallama.zip` in your Downloads folder. Right-click it → **Extract All** → choose a location you'll remember, e.g. `C:\Users\YourName\Projects\`. This creates a `recallama` folder.

### Step 5 — Open that folder in PowerShell
```powershell
cd C:\Users\YourName\Projects\recallama
```
(Replace with your actual path — you can also type `cd ` then drag the folder into the PowerShell window, which auto-fills the path.)

### Step 6 — Create a virtual environment
```powershell
python -m venv .venv
```
This creates a `.venv` folder — an isolated space for this project's Python packages, so they don't mess with other projects.

### Step 7 — Activate it
```powershell
.venv\Scripts\activate
```
If it works, you'll see `(.venv)` appear at the start of your PowerShell line.

**If you get a red error about "running scripts is disabled"**, run this once, then retry Step 7:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```
Type `Y` and Enter if it asks to confirm.

### Step 8 — Install the required packages
```powershell
pip install -r requirements.txt
```
Wait for it to finish (installs `openai` and `streamlit`).

### Step 9 — Run the app
```powershell
streamlit run app.py
```
A browser tab should open automatically at `localhost:8501` with the RecaLLAMA chat interface. Type a question and hit enter.

**If it says "couldn't reach Ollama"** — Ollama isn't running. Open a *new* PowerShell window and run:
```powershell
ollama serve
```
Leave that window open, go back to your browser tab, and try again.

To stop the app later: click into the PowerShell window running it and press `Ctrl + C`.

---

## PART 2: Running RecaLLAMA on macOS

### Step 1 — Check if Python is installed
Open **Terminal** (press `Cmd + Space`, type "Terminal", hit Enter) and type:
```bash
python3 --version
```
- If you see something like `Python 3.11.x` → good, skip to Step 2.
- If you get "command not found" → go to https://python.org/downloads, download the macOS installer, and run it. Then close and reopen Terminal and try `python3 --version` again.

> On Mac, the command is always `python3` (not `python`) and `pip3` (not `pip`) — macOS ships with an old system Python 2 that `python`/`pip` alone can point to.

### Step 2 — Check if Ollama is installed
```bash
ollama --version
```
- If you get a version number → skip to Step 3.
- If not found → go to https://ollama.com/download, download the macOS version, open the downloaded file, and drag Ollama into your Applications folder. Open it once from Applications — it'll run quietly in your menu bar from then on.

### Step 3 — Pull a model
Back in Terminal:
```bash
ollama pull llama3.2
```
This downloads the model (a few GB — may take a few minutes depending on your internet). Wait until it says `success`.

### Step 4 — Unzip the project
Find `recallama.zip` in your Downloads folder. Double-click it — macOS extracts it automatically into a `recallama` folder in the same location. Move that folder somewhere you'll remember, e.g. `~/Projects/recallama` (drag it into a `Projects` folder in your Home directory — create one first if it doesn't exist).

### Step 5 — Open that folder in Terminal
```bash
cd ~/Projects/recallama
```
(Replace with your actual path. Tip: type `cd ` with a trailing space, then drag the folder from Finder straight into the Terminal window — it auto-fills the full path for you.)

### Step 6 — Create a virtual environment
```bash
python3 -m venv .venv
```
This creates a `.venv` folder — an isolated space for this project's Python packages, so they don't mess with other projects or your system Python.

### Step 7 — Activate it
```bash
source .venv/bin/activate
```
If it works, you'll see `(.venv)` appear at the start of your Terminal line.

### Step 8 — Install the required packages
```bash
pip3 install -r requirements.txt
```
Wait for it to finish (installs `openai` and `streamlit`).

### Step 9 — Run the app
```bash
streamlit run app.py
```
A browser tab should open automatically at `localhost:8501` with the RecaLLAMA chat interface. Type a question and hit enter.

**If it says "couldn't reach Ollama"** — Ollama isn't running. Open Ollama from your Applications folder (or Spotlight search), or run:
```bash
ollama serve
```
in a *new* Terminal tab/window (`Cmd + T` for a new tab). Leave that running, go back to your browser tab, and try again.

To stop the app later: click into the Terminal window running it and press `Ctrl + C`.

---

## Everyday use, once set up (either OS)

You only do Steps 1–8 once. After that, every time you want to use RecaLLAMA:

**Windows:**
```powershell
cd C:\Users\YourName\Projects\recallama
.venv\Scripts\activate
streamlit run app.py
```

**macOS:**
```bash
cd ~/Projects/recallama
source .venv/bin/activate
streamlit run app.py
```

Make sure Ollama is running in the background first (it usually auto-starts after install/login on both OSes — if in doubt, run `ollama serve` in a spare terminal window).
