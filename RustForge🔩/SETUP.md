# Setup

## 1. Environment

You'll need Python 3.12+ and the course's `llm_engineering` environment (or any environment with `openai`, `python-dotenv`, and `gradio` installed). This project reuses the same `.env` file from the course for API keys.

If you're starting fresh, install the extra dependency this project needs on top of the base course environment:

```bash
pip install gradio
```

## 2. API keys

Create a `.env` file in this folder (or reuse the one from the main course repo) with whichever of these you have:

```
OPENAI_API_KEY=sk-...        # required — used for GPT-5 and as the default client
ANTHROPIC_API_KEY=sk-ant-... # optional — for Claude Sonnet 4.5
GOOGLE_API_KEY=...           # optional — for Gemini 2.5 Pro
GROK_API_KEY=...             # optional — for Grok 4
GROQ_API_KEY=...             # optional — for GPT-OSS 120B via Groq
OPENROUTER_API_KEY=...       # optional — for Qwen3 Coder 30B via OpenRouter
```

Only `OPENAI_API_KEY` is strictly required to run the app. Missing keys for other providers just means those models in the dropdown won't work — the app will tell you which keys it found when it starts up.

## 3. (Optional) Local models via Ollama

Three of the models in the dropdown — `qwen2.5-coder`, `deepseek-coder-v2`, and `gpt-oss:20b` — run locally through Ollama instead of a cloud API. If you want to use them:

1. Install [Ollama](https://ollama.com)
2. Pull the models you want, e.g.:
   ```bash
   ollama pull qwen2.5-coder
   ollama pull deepseek-coder-v2
   ollama pull gpt-oss:20b
   ```
3. Make sure Ollama is running (`ollama serve`, or it may already be running in the background) — the app expects it at `http://localhost:11434`

If you skip this, just stick to the cloud-hosted models in the dropdown.

## 4. (Optional) A Rust or C++ compiler

Running the generated code locally is **optional**. If you'd rather not install anything, you can still generate code with the "Port to Rust" button and read it, or paste it into [programiz.com's online C++ compiler](https://www.programiz.com/cpp-programming/online-compiler/) to try it out that way instead.

If you do want to compile and run locally:

**For Rust (the default):**
- Install via [rustup.rs](https://rustup.rs) — this gives you `rustc` and `cargo`
- `system_info.py` automatically checks for these and reports the active toolchain, so the app will know if Rust is set up

**For C++ (if you flip `language = "C++"` in `app.py`):**
- macOS / Linux usually already have `clang++` or `g++` available
- On Windows, install the MSVC Build Tools, or use WSL for a Linux-style setup

## 5. Run it

```bash
python app.py
```

This launches a browser window with the Gradio UI. Paste in Python code (or use the pre-loaded example), pick a model, and hit "Port to Rust."

## Switching between Rust and C++

Near the top of `app.py`:

```python
language = "Rust"  # or "C++"
```

Change this one line and the file extension, compile command, and prompts all update automatically — no other code needs to change. See `NOTES.md` for exactly how that works under the hood.
