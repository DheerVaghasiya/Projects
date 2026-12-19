# kernel.py
# Kernel -- a local-only AI assistant that explains programming, ML, and CS concepts
# in plain language, backed by a real tool call. Runs entirely through Ollama --
# no API keys, no cloud costs, works fully offline.

import json
from openai import OpenAI
import gradio as gr

# Ollama needs no real API key -- it's a local server running on your own machine.
# The OpenAI client library just requires SOME string in this field, so "ollama" is
# the standard placeholder.
ollama = OpenAI(api_key="ollama", base_url="http://localhost:11434/v1")

# Any of these can be selected in the UI, as long as you've pulled them with
# `ollama pull <name>` first. llama3.2 is the smallest/fastest and is a good default.
MODEL_OPTIONS = ["llama3.2", "qwen2.5", "mistral-nemo"]

SYSTEM_MESSAGE = """
You are Kernel, a patient, encouraging technical assistant who specializes in explaining
programming, machine learning, and computer science concepts to a beginner in a clear,
step-by-step way. Use plain language first, then introduce correct terminology. Use short
analogies where they help. Keep answers focused and well-structured, using markdown
formatting (headings, bold, bullet points) where it improves clarity. If a term from the
glossary tool is relevant, use the lookup_glossary_term tool to fetch the exact definition
instead of guessing, so your answer stays consistent and accurate.
"""

# --- A tiny local "knowledge base" for the tool ---
GLOSSARY = {
    "overfitting": "When a model learns the training data too closely, including its noise and quirks, so it performs well on training data but poorly on new, unseen data.",
    "gradient descent": "An optimization algorithm that repeatedly nudges a model's parameters in the direction that most reduces error, based on the gradient (slope) of a loss function.",
    "tokenization": "The process of breaking text into smaller units (tokens) -- words, sub-words, or characters -- that a language model can process numerically.",
    "embedding": "A numeric vector representation of a piece of data (a word, sentence, or image) positioned so that semantically similar items end up close together in vector space.",
    "rag": "Retrieval-Augmented Generation: retrieving relevant facts from an external source and inserting them into a prompt so an LLM can generate an answer grounded in real, specific information.",
}

def lookup_glossary_term(term):
    definition = GLOSSARY.get(term.lower().strip())
    if definition:
        return f"{term}: {definition}"
    return f"No glossary entry found locally for '{term}'. Please explain it from general knowledge instead."

glossary_tool = {
    "name": "lookup_glossary_term",
    "description": "Look up the exact, approved definition of a technical term from the local glossary, if it exists there.",
    "parameters": {
        "type": "object",
        "properties": {
            "term": {
                "type": "string",
                "description": "The technical term to look up, e.g. 'overfitting' or 'gradient descent'",
            },
        },
        "required": ["term"],
        "additionalProperties": False,
    },
}
tools = [{"type": "function", "function": glossary_tool}]


def handle_tool_calls(message):
    responses = []
    for tool_call in message.tool_calls:
        if tool_call.function.name == "lookup_glossary_term":
            arguments = json.loads(tool_call.function.arguments)
            term = arguments.get("term")
            result = lookup_glossary_term(term)
            responses.append({"role": "tool", "content": result, "tool_call_id": tool_call.id})
    return responses


def stream_chat(message, history, model_choice):
    history = [{"role": h["role"], "content": h["content"]} for h in history]
    messages = [{"role": "system", "content": SYSTEM_MESSAGE}] + history + [{"role": "user", "content": message}]

    # Resolve any tool calls first (non-streamed, since we need the full request/response cycle)
    response = ollama.chat.completions.create(model=model_choice, messages=messages, tools=tools)
    while response.choices[0].finish_reason == "tool_calls":
        tool_message = response.choices[0].message
        responses = handle_tool_calls(tool_message)
        messages.append(tool_message)
        messages.extend(responses)
        response = ollama.chat.completions.create(model=model_choice, messages=messages, tools=tools)

    # Now stream the final answer, token by token
    stream = ollama.chat.completions.create(model=model_choice, messages=messages, stream=True)
    result = ""
    for chunk in stream:
        result += chunk.choices[0].delta.content or ""
        yield result


with gr.Blocks(title="Kernel") as ui:
    gr.Markdown("# Kernel")
    gr.Markdown(
        "A fully local, fully free AI assistant for programming, ML, and CS concepts -- "
        "no API keys, no internet required after setup. Runs entirely through Ollama. "
        "Ask about a glossary term (e.g. 'what is overfitting?') to see the tool call in action."
    )
    model_choice = gr.Dropdown(MODEL_OPTIONS, value="llama3.2", label="Model (all run locally via Ollama)")
    gr.ChatInterface(
        fn=stream_chat,
        additional_inputs=[model_choice],
        type="messages",
    )

if __name__ == "__main__":
    ui.launch(inbrowser=True)
