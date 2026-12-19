# Running Kernel — Setup Guide (Windows & macOS)

Kernel runs entirely on your own computer through Ollama — no API keys, no billing, no internet needed once everything is downloaded. This guide walks through the full setup, side by side for Windows and macOS.

## What you'll need before starting

- **Python 3.10 or newer**
- **A terminal** — Command Prompt or PowerShell on Windows, Terminal on macOS
- **Ollama** — the free local model runner (this is the only "install" step that didn't exist in a cloud-API version)
- **~5–10 GB free disk space** per model you pull, and a reasonably modern computer — local models are slower on older hardware

No API keys, no accounts, no `.env` file needed anywhere in this setup.
NOTE:can be also done on collab

---

## Step 1 — Check that Python is installed

**Windows:**
```
python --version
```

**macOS:**
```
python3 --version
```

If you get an error instead of a version number:

- **Windows:** install from [python.org/downloads](https://www.python.org/downloads/). Tick **"Add python.exe to PATH"** during installation — this is the step people most often miss.
- **macOS:** install from [python.org/downloads](https://www.python.org/downloads/), or via Homebrew: `brew install python`.

> macOS ships an old system Python and expects `python3`. Windows installers register plain `python`. Use whichever one worked in this step for every command below.

---

## Step 2 — Get the project files onto your computer

```
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>/kernel
```

Or, if you have the files locally, just open a terminal inside the `kernel` folder. Confirm you're in the right place:

**Windows:** `dir`
**macOS:** `ls`

You should see `kernel.py` and `README.md`.

---

## Step 3 — Create a virtual environment

**Windows:**
```
python -m venv venv
venv\Scripts\activate
```

**macOS:**
```
python3 -m venv venv
source venv/bin/activate
```

You'll know it worked when `(venv)` appears at the start of your terminal prompt. You'll need to run the activate command again each time you open a new terminal to work on this project — but you only need to create the venv once.

---

## Step 4 — Install the required packages

With `(venv)` showing in your prompt:

```
pip install openai gradio
```
or if error then 
```
python -m pip install openai gradio
```
That's the entire dependency list — Kernel doesn't need `anthropic` or `python-dotenv` since there are no cloud keys to load.

---

## Step 5 — Install Ollama

1. Download the installer for your operating system from [ollama.com/download](https://ollama.com/download).
2. Run it like any normal app installer.
3. Open a **new** terminal window afterward (so it picks up the newly installed `ollama` command).

Ollama installs itself as a background service — you don't need to manually start a server before running Kernel.

---

## Step 6 — Pull at least one model

Kernel's dropdown offers `llama3.2`, `qwen2.5`, and `mistral-nemo`, but you only need to pull the ones you actually want to use. Start with `llama3.2` — it's the smallest and fastest, and a good default for most laptops:

```
ollama pull llama3.2
```

This downloads a few gigabytes, so it can take a while depending on your internet speed — but it's a one-time download.

If you want to try the others later:
```
ollama pull qwen2.5
ollama pull mistral-nemo
```

`mistral-nemo` is noticeably larger and will need more RAM and a beefier machine to run smoothly than `llama3.2`.

To confirm what you've pulled:
```
ollama list
```

---

## Step 7 — Run Kernel

**Windows:**
```
python kernel.py
```

**macOS:**
```
python3 kernel.py
```

A browser tab should open automatically at `http://127.0.0.1:7860`. If it doesn't, open that address manually.

You'll see a model dropdown (only pick a model you've actually pulled — see Step 6) and a chat window below it. Try asking *"What is overfitting?"* to see the tool call in action, and watch the reply stream in token by token.

---

## Stopping Kernel

Go back to the terminal and press `Ctrl + C` (same on both operating systems). To run it again later, you only need to reactivate the virtual environment (Step 3) and re-run Step 7 — no need to repeat the installs.

---

## Troubleshooting

| Problem | Likely fix |
|---|---|
| `python` / `python3` not recognized | Python isn't installed, or wasn't added to PATH — revisit Step 1 |
| Selecting a model gives a connection or "model not found" error | You haven't pulled that model yet — run `ollama pull <model-name>` from Step 6, and double-check with `ollama list` |
| Very slow responses | Local models run on your own CPU/GPU — this is expected, especially for larger models like `mistral-nemo` on older hardware. Try `llama3.2` instead, it's the fastest |
| Tool calls seem to be ignored (model just guesses instead of using the glossary) | This varies by model — `llama3.2` and `qwen2.5` tend to handle tool calling reasonably well; if a model consistently ignores it, that model may simply not support it well |
| Port `7860` already in use | Another Gradio app is still running — close it, or restart your computer if it persists |
| `ollama` command not found after installing | Close and reopen your terminal so it picks up the newly installed command; on Windows you may need to restart your computer if it's still not found afterward |

If none of these fix it, copy the exact error message from your terminal — that's almost always enough to pin down the real cause.
