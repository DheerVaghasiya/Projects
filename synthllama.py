# SynthLlama - Week 3 Challenge (synthetic business data generator)
#
# The challenge from Day 5 was: write a model that can generate datasets,
# use a few different models/prompts so the output isn't always the same,
# and wrap it in a Gradio UI. This is my attempt.
#
# I wanted to keep this fully free, so no OpenAI here - just open source
# models running locally, same as Day 4 and Day 5 of the course.
#
# Setup:
#   pip install -r requirements.txt
#   python synthllama.py
#
# If you're running this on Colab (recommended if you don't have a GPU):
#   - connect to a T4 GPU runtime first (top right dropdown, like Day 1)
#   - !pip install -q --upgrade bitsandbytes accelerate transformers gradio
#
# Llama is a gated model, so you'll need to accept the terms on its model
# page (huggingface.co/meta-llama/Llama-3.2-3B-Instruct) and log in with
# huggingface_hub.login() like we did in Day 1/3/4. It's free, just needs
# a HF account. If you don't want to deal with that, just pick Phi or
# Qwen from the dropdown instead - they don't need any of that.

import io
import gradio as gr
import pandas as pd
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig

# the models I'm giving people to choose from - keeping it to 3 like we
# compared in Day 3/4, all small enough to fit on a free T4
LLAMA = "meta-llama/Llama-3.2-3B-Instruct"
PHI = "microsoft/Phi-4-mini-instruct"
QWEN = "Qwen/Qwen2.5-3B-Instruct"

MODEL_CHOICES = {
    "Llama 3.2 3B (needs free HF access)": LLAMA,
    "Phi-4-mini (no sign up needed)": PHI,
    "Qwen2.5 3B (no sign up needed)": QWEN,
}

# same schemas idea as the retail/business examples from the wrap-up slide -
# I'm just hardcoding the columns so the model has less room to go off-script
# and every dataset for the same business type actually looks the same shape
SCHEMAS = {
    "Retail transactions": "transaction_id, date, product_name, category, quantity, unit_price, total, payment_method",
    "SaaS customers": "customer_id, company_name, plan_tier, signup_date, monthly_revenue, seats, industry",
    "Restaurant orders": "order_id, date, table_number, item_name, quantity, price, order_type",
    "HR employee records": "employee_id, department, job_title, hire_date, salary_band, location, performance_rating",
    "E-commerce reviews": "review_id, product_name, rating_1_to_5, review_text, verified_purchase, review_date",
}

# this is the "variety of prompts" part of the challenge - just swapping
# this one line changes the whole feel of the generated data
STYLES = {
    "Clean / formal": "Keep the data clean and realistic, like a well maintained database.",
    "Messy / realistic": "Make it a bit messy - a few typos in text fields, inconsistent formatting, maybe a blank value here and there.",
    "Weird edge cases": "Throw in some edge cases on purpose - unusually big/small numbers, odd dates, duplicate-looking rows.",
}

# same 4-bit quantization setup from Day 4/5 so this actually fits on a T4.
# nf4 + double quant is what we used for the meeting minutes project
quant_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_use_double_quant=True,
    bnb_4bit_compute_dtype=torch.bfloat16,
    bnb_4bit_quant_type="nf4",
)

# just keeping track of whichever model is currently loaded so I'm not
# redownloading/reloading it every single time someone clicks generate
current_model_id = None
current_tokenizer = None
current_model = None


def load_model(model_id):
    global current_model_id, current_tokenizer, current_model

    if model_id == current_model_id:
        # already loaded, don't waste time reloading it
        return current_tokenizer, current_model

    print(f"Loading {model_id}... (this can take a minute the first time)")
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    tokenizer.pad_token = tokenizer.eos_token  # base tokenizers don't always have this set, learned that in Day 4
    model = AutoModelForCausalLM.from_pretrained(model_id, device_map="auto", quantization_config=quant_config)

    current_model_id = model_id
    current_tokenizer = tokenizer
    current_model = model
    return tokenizer, model


def build_prompt(business_type, num_rows, style):
    columns = SCHEMAS[business_type]
    style_note = STYLES[style]
    return (
        f"Generate exactly {num_rows} rows of realistic synthetic data for: {business_type}.\n"
        f"Use these columns in this exact order: {columns}\n"
        f"{style_note}\n"
        f"Only output the CSV - a header row then {num_rows} data rows. "
        f"No code blocks, no explanation, just the raw CSV."
    )


def generate_dataset(business_type, model_choice, num_rows, style):
    num_rows = int(num_rows)
    model_id = MODEL_CHOICES[model_choice]

    tokenizer, model = load_model(model_id)

    prompt = build_prompt(business_type, num_rows, style)
    messages = [{"role": "user", "content": prompt}]

    # same pattern from Day 3/4 - messages list -> chat template -> token ids
    input_ids = tokenizer.apply_chat_template(
        messages, return_tensors="pt", add_generation_prompt=True
    ).to("cuda")
    attention_mask = torch.ones_like(input_ids)

    outputs = model.generate(
        input_ids=input_ids,
        attention_mask=attention_mask,
        max_new_tokens=1200,
        temperature=0.9,   # using sampling instead of greedy so rows don't all look the same
        do_sample=True,
    )

    # cut off the prompt part, we only want the new tokens (same slicing as day4 generate())
    new_tokens = outputs[0][input_ids.shape[-1]:]
    csv_text = tokenizer.decode(new_tokens, skip_special_tokens=True)

    # models sometimes wrap the answer in ```csv even when told not to, so strip that out
    csv_text = csv_text.strip()
    if csv_text.startswith("```"):
        csv_text = "\n".join(
            line for line in csv_text.split("\n") if not line.strip().startswith("```")
        )

    try:
        df = pd.read_csv(io.StringIO(csv_text))
    except Exception as e:
        # if the model messed up the format, at least show what it actually said
        # instead of just crashing
        print("Couldn't parse the CSV, here's what came back:", csv_text[:500])
        return pd.DataFrame({"error": [str(e)], "model_output": [csv_text[:1000]]}), None

    df.to_csv("synthetic_dataset.csv", index=False)
    return df, "synthetic_dataset.csv"


# ---- Gradio UI ----

with gr.Blocks(title="SynthLlama") as demo:
    gr.Markdown("# SynthLlama")
    gr.Markdown("My Week 3 challenge project - generates fake business data using open source models, completely free.")

    with gr.Row():
        business_type = gr.Dropdown(list(SCHEMAS.keys()), value="Retail transactions", label="Business type")
        num_rows = gr.Slider(5, 50, value=15, step=5, label="How many rows")

    model_choice = gr.Dropdown(list(MODEL_CHOICES.keys()), value=list(MODEL_CHOICES.keys())[0], label="Model")
    style = gr.Radio(list(STYLES.keys()), value="Clean / formal", label="Style")

    btn = gr.Button("Generate", variant="primary")

    output_table = gr.Dataframe(label="Preview")
    output_file = gr.File(label="Download")

    btn.click(
        fn=generate_dataset,
        inputs=[business_type, model_choice, num_rows, style],
        outputs=[output_table, output_file],
    )

demo.launch()
