# Kernel

A fully local, fully free AI assistant that explains programming, ML, and CS concepts in plain language — backed by a real tool call. Runs entirely on your own machine through [Ollama](https://ollama.com), with no API keys, no cloud costs, and no internet connection required once set up.

Built as a Week 2 project for [Ed Donner's LLM Engineering course](https://github.com/ed-donner/llm_engineering), applying that week's patterns — the OpenAI-compatible client interface, Gradio UIs, streaming, and tool calling — entirely against a local model instead of a cloud one.

## Features

- **100% local** — every model runs on your own machine via Ollama. No `OPENAI_API_KEY`, no `ANTHROPIC_API_KEY`, no billing, nothing sent over the internet after the initial model download.
- **A working tool call** — Kernel can look up exact definitions from a small local glossary instead of guessing, using function calling.
- **Streaming replies** — answers appear token by token as they're generated, instead of waiting for the full response.
- **Switch between local models** — pick between `llama3.2`, `qwen2.5`, or `mistral-nemo` (whichever you've pulled) right from the UI.

## How it works

1. You type a question into the chat box.
2. Kernel is given a system prompt that makes it act as a patient technical assistant, plus a `lookup_glossary_term` tool it can call if your question involves a known term (currently: overfitting, gradient descent, tokenization, embedding, RAG).
3. If it calls the tool, the app looks up the definition locally, sends it back to the model, and the model uses it to write an accurate final answer.
4. The final answer streams into the chat window in real time.

See [`docs/kernel-notes.md`](docs/kernel-notes.md) for a full explanation of the architecture and the concepts behind it.

## Setup

Full step-by-step instructions (Windows and macOS) are in [`docs/SETUP.md`](docs/SETUP.md). Short version:

```
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install openai gradio
ollama pull llama3.2
python kernel.py
```

No `.env` file, no API keys — that's the whole point.

## Project structure

```
kernel/
├── kernel.py               # the app
├── README.md                # this file
└── docs/
    ├── kernel-notes.md       # how and why it's built this way
    └── SETUP.md               # full setup guide, Windows & macOS
```

## Known limitations

- No spoken/audio replies — that feature relied on OpenAI's text-to-speech API, which isn't available now that Kernel is fully local. Ollama has no built-in TTS.
- Tool-calling reliability depends on which local model you pick — smaller or older models may ignore the tool or format calls incorrectly. `llama3.2` and `qwen2.5` tend to handle it reasonably well; very small or very old models may not.
- Answer quality is generally lower than frontier cloud models like GPT or Claude, since local open-weight models are smaller.

## Ideas for extending it(not enough skilled 😭)


- Swap the glossary dictionary for a real RAG pipeline over your own notes.
- Add a local text-to-speech engine (e.g. `pyttsx3` or a local TTS model) to bring back spoken replies without needing any cloud API.
- Add a toggle to fall back to a cloud model (GPT/Claude) for questions the local model struggles with, if you're ever comfortable reintroducing an API key.

## Example session


https://github.com/user-attachments/assets/58817675-43dc-4f4e-9139-47b38845e6e8

