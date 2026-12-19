# SynthLlama

This is my project for the Week 3 wrap-up challenge in the LLM Engineering course. The challenge was to build something that generates synthetic datasets, using a few different models/prompts so the output isn't always the same, wrapped in a Gradio UI.

I wanted to keep the whole thing free to run, so there's no OpenAI or any paid API in here - just open source models from Hugging Face, run locally with the same 4-bit quantization setup from Day 4 and Day 5 so it fits on a free Colab T4.

## What it does

You pick a business type (retail, SaaS, restaurant, HR, e-commerce reviews), how many rows you want, which model to use, and a "style" (clean, messy, or edge-case heavy). It builds a prompt out of those choices, asks the model to generate a CSV, shows you a preview table, and gives you a file to download.

## Models

- **Llama 3.2 3B Instruct** - gated, needs a free Hugging Face account and accepting the model's terms (same as Day 1/3/4)
- **Phi-4-mini-instruct** - no sign up needed
- **Qwen2.5 3B Instruct** - no sign up needed

If you don't want to deal with the Llama access step, just pick Phi or Qwen.

## Setup

```
pip install -r requirements.txt
python synthllama.py
```

That's it, no config files or API keys needed since everything runs locally. If you're on Colab, connect to a T4 GPU runtime first (like we did every day this week), then:

```
!pip install -q --upgrade bitsandbytes accelerate transformers gradio
```

before running the app. For the more detailed walkthrough (including the HF login step) see `USAGE.md`.

## Files

- `synthllama.py` - the whole app
- `requirements.txt` - what to install
- `USAGE.md` - step by step guide + a few things that tripped me up
- `NOTES.md` - notes on how I actually built this and what each part is doing
##Example Session


https://github.com/user-attachments/assets/c9dc2a48-48d3-4a59-9cda-5b7ceb757199





