# Notes on building SynthLlama

Writing this mostly for future me, to remember why I did things a certain way. This is the Week 3 wrap-up challenge - generate synthetic data, use a few models/prompts, put a Gradio UI on it.

## The basic idea

There's nothing special going on here really - I'm not using some "dataset generation" feature of these models, because that doesn't exist. I'm just asking a normal chat model to write text, and being really specific that the text should look like a CSV. Give it the exact columns, the exact number of rows, and tell it not to add any extra commentary. That's basically the whole trick - the model isn't doing anything different than when it answers a question, I'm just constraining what shape the answer has to be.

## Why I hardcoded the columns instead of letting the model decide

At first I thought about just asking the model "generate columns for a retail dataset" and letting it figure that out too. But then I realized if I do that, every time I generate a new batch the columns might come out slightly different, and I can't really compare batches or stack them together. So I just wrote out the columns myself for each business type and only ask the model to fill in the actual rows. Keeps everything consistent.

## The style dropdown

This was my answer to the "variety of prompts" part of the challenge. I originally just had one generic prompt, and running it a few times gave data that was fine but kind of same-y in tone every time. Adding the three styles (clean, messy, edge-cases) actually changes one sentence in the prompt, but it noticeably changes what comes back - the messy one actually gives you typos and blanks, the edge-case one throws in weird outlier numbers. That was a nice surprise, it's a pretty small prompt change for a real difference in output.

## Reusing the Day 4/5 quantization setup

I basically copy-pasted the `BitsAndBytesConfig` from the meeting minutes project (nf4, double quant, bfloat16 compute) because it's the same problem - fitting a model onto a free T4. Without it I don't think Llama 3.2 3B or Qwen 2.5 3B would fit comfortably, especially if I want to have more than one thing running.

## Keeping track of which model is loaded

I didn't want to reload the whole model from Hugging Face every single time someone clicks Generate - that would mean waiting a minute or two for every single row of fake data, which is silly. So I just have three global variables tracking whatever model is currently loaded, and only reload if someone picks a different model than what's already loaded. Not fancy, but it works and I understand exactly what it's doing, which felt more important than making it clever.

## The chat template stuff

Straight from Day 3 - I'm not sending my prompt string straight to the model. It goes into the `messages` list format first, then `apply_chat_template` turns that into whatever special token format that specific model expects (Llama does this differently than Phi or Qwen, we saw that in the tokenizer comparison). Then `add_generation_prompt=True` on top of that so the model knows it's its turn to respond and doesn't just try to continue my sentence. I got bit by forgetting `add_generation_prompt=True` once while testing and the output was weird - it just felt like it does when this arg is missing based on what we saw in Day 4's example, so I made sure to keep it in.

## Why I used sampling instead of the default

If you don't set `do_sample=True`, `.generate()` just always picks the single most likely next token every time (greedy decoding) - which is what I want for something like "tell one joke" but not for "give me 15 rows of data," because greedy decoding would make every row sound suspiciously similar. Setting `temperature=0.9` and `do_sample=True` makes it actually sample from the probability distribution instead of always taking the top pick, so the rows come out more varied. This took me a minute to actually notice mattered - my first version without sampling gave data that was technically fine but every row felt like a copy of the row before it with the numbers changed slightly.

## Cutting off the prompt after generating

`model.generate()` gives back my input tokens AND the new tokens all stuck together, so I have to slice off just the new part before decoding it, otherwise the "CSV" would have my whole prompt sitting at the top of it. This is the same slicing trick from Day 4's `generate()` function.

## Why I still catch parsing errors

Even with a pretty specific prompt, the models don't always follow "just output CSV" perfectly - I noticed Phi and Qwen especially would sometimes wrap the answer in a code block even after I told them not to (so I strip that out manually), and every once in a while the row count or column count is just off and `pandas.read_csv` throws an error. Instead of letting the whole thing crash, I catch that and just show what the model actually said, so at least I can see what went wrong instead of getting a random Python traceback in the UI.

## Things I didn't do

- No CPU fallback - I just assumed a GPU like the rest of the course does (Colab T4). If I ever want this to run without a GPU I'd need to figure that out separately, didn't want to overcomplicate this version.
- No streaming - the meeting minutes project used `TextStreamer` to show text as it's generated, but that doesn't really make sense here since I need the *whole* CSV before I can parse it into a table, showing half a row at a time wouldn't be useful.
- No OpenAI/frontier model option - wanted this to be something anyone could run for free without needing to pay for API credits.
