# RustForge — Python → Rust/C++ Code Porter

Week 4 end-of-week project for [#Project730](https://github.com/DheerVaghasiya/learning-journal), built while going through Week 4 of Ed Donner's LLM Engineering course.

Named RustForge because Rust ended up being the real test this week — every frontier model that crushed the C++ challenge failed outright on Rust, and it took an open-source model to actually "forge" a working solution. This tool exists to find that out for any model, any code, any time.

You paste in some slow Python, pick a model from the dropdown (frontier or open-source), and it ports the code to Rust — or C++, it's a one-line flip — and lets you run both versions side by side to compare output and speed.

## Features

- **9 models to choose from** in one dropdown — GPT-5, Claude Sonnet 4.5, Grok 4, Gemini 2.5 Pro, plus open-source options (Qwen2.5 Coder, DeepSeek Coder v2, GPT-OSS 20B/120B, Qwen3 Coder 30B) across OpenAI, Anthropic, Google, xAI, Groq, OpenRouter, and local Ollama
- **Machine-aware porting** — reads your actual CPU, OS, and installed toolchains and folds that into the prompt, so the generated code (and compile flags) are tuned to your hardware instead of generic defaults
- **Run both sides, not just generate** — "Run Python" and "Run Rust" buttons actually execute both versions so you can compare real output and timing, not just trust the model's claims
- **Rust or C++ from the same codebase** — one variable (`language`) switches the whole pipeline: prompts, file extension, and compile command all adjust automatically
- **No compiler required** — if you don't want to install a Rust or C++ toolchain, you can still generate code and paste it into an online compiler instead

## What's in this repo

| File | What it does |
|---|---|
| `app.py` | The Gradio app — prompting, model routing, and the UI |
| `system_info.py` | Detects OS, CPU, package managers, compilers, and Rust toolchain info |
| `styles.py` | Custom CSS so the Python and generated-code panels are colour-coded |
| `SETUP.md` | How to install and run this |
| `NOTES.md` | A full walkthrough of the code — what everything does and why, for anyone (including future me) trying to understand or extend this |

## What I learned building this

The biggest surprise: the "best" model completely depends on the target language. Every frontier model (GPT-5, Claude, Gemini, even Grok) that dominated the C++ challenge failed outright on the harder Rust test, while a cheaper open-source model (GPT-OSS 120B) won Rust outright. Full write-up of the whole week is in my [Week 4 learning journal notes](../week4-notes.md), under "End-of-week project: RustForge".

## Optional extensions I still want to try

- Make it agentic — if the compile fails, feed the error back to the model and let it retry on its own instead of me manually re-prompting
- Add a docstring/comment generator mode
- Add a unit-test generator mode
