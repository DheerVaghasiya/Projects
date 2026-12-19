# Using SynthLlama

Quick walkthrough of how to actually get this running, plus a couple of things that tripped me up while building it.

## 1. Install stuff

```
pip install -r requirements.txt
```

If you're on Colab (which I'd honestly recommend if you don't have a GPU on your own machine), most of this is already installed, so you really only need:

```
!pip install -q --upgrade bitsandbytes accelerate transformers gradio
```

And make sure you're connected to a T4 GPU runtime first - top right dropdown, same as Day 1. If you skip this and try to run it on CPU it'll either be really slow or just fail on the quantization step, since `bitsandbytes` needs CUDA.

## 2. Hugging Face login (only if you want to use Llama)

Phi-4-mini and Qwen2.5 don't need this at all - you can skip straight to step 3.

If you want the Llama option:

1. Make a free account at huggingface.co
2. Go to huggingface.co/meta-llama/Llama-3.2-3B-Instruct and accept the terms (took me like 2 minutes to get approved)
3. Settings > Access Tokens > make one with Write access
4. Log in - on Colab I just used the key icon on the sidebar to save it as `HF_TOKEN`, then:

```python
from huggingface_hub import login
from google.colab import userdata
login(userdata.get('HF_TOKEN'))
```

before running the app cell.

## 3. Run it

```
python synthllama.py
```

or just run the cell if you're in Colab. It'll print a local link (or embed the UI directly on Colab) - open that up.

## 4. Using it

- Pick a business type from the dropdown
- Set how many rows you want (I kept it capped at 50 so it doesn't take forever)
- Pick a model - the first time you pick one it'll take a bit to download and load, after that it's cached so it's much faster
- Pick a style
- Hit Generate

You get a preview table and a download button for the CSV.

## Things I ran into while testing this

- **First generation with a model is slow** - it's downloading the whole model, could be a couple minutes depending on your connection. After that it stays loaded so it's fast.
- **Switching models means it has to reload** - I only kept one model loaded at a time to save memory, so if you go from Llama to Phi it'll reload again.
- **Sometimes the CSV doesn't parse** - the smaller models especially (Phi, Qwen) occasionally don't follow the "just output CSV" instruction perfectly and add a stray sentence or mess up a column. When that happens the app shows you the raw output instead of crashing, so you can just hit Generate again.
- **This needs a GPU** - I didn't add any CPU fallback for this one, it's set up assuming a T4 like the rest of Week 3. If you try running it without a GPU the quantization step will error out.
