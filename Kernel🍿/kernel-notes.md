# Kernel — How It Works and Why It's Built This Way

Kernel is a small, fully local AI assistant built to apply the Week 2 LLM Engineering patterns — the OpenAI-compatible client interface, Gradio UIs, tool calling, and streaming — entirely against a model running on your own machine, with no cloud API keys involved at all.

This note walks through the architecture end to end: what each piece does, why it's built this way, and what changed compared to a cloud-backed version of the same idea.

## What the app actually does

You type a question about a programming, ML, or CS concept. Kernel answers it using a local model of your choice (via a dropdown), with a system prompt that gives it a consistent "patient technical assistant" persona. If your question touches a term Kernel has an exact definition for — like "overfitting" or "RAG" — the model can call a tool to fetch that definition instead of guessing. The answer streams into the chat as it's generated.

## Why "no API keys" is possible at all

Ollama runs a small local server on your own computer, on `http://localhost:11434`, that speaks the same request/response format as OpenAI's API. That's what makes this possible:

```python
ollama = OpenAI(api_key="ollama", base_url="http://localhost:11434/v1")
```

The `api_key="ollama"` here isn't a real credential — Ollama ignores it entirely. It's only there because the OpenAI Python library requires *some* string in that field before it will let you make a request. There's no billing, no account, and nothing ever leaves your machine once the model itself has been downloaded.

This is the same "point the same client at a different `base_url`" pattern used to reach OpenAI, Claude, or any other provider — Ollama just happens to be the one where the server lives on your own computer instead of someone else's.

## What changed from a cloud-backed version, and why

An earlier version of this project also offered GPT and Claude as model choices, plus spoken (text-to-speech) replies. Going Ollama-only meant removing both, for concrete reasons:

**Text-to-speech is gone.** Spoken replies were generated using OpenAI's TTS API (`audio.speech.create`). Ollama has no equivalent — it serves text-generation models, not speech synthesis. Rather than fake this or silently do nothing, the feature has been removed cleanly. The README lists a local TTS engine (like `pyttsx3`) as a possible future addition, but that would be a separate, local-only speech layer, not something Ollama itself provides.

**Streaming came back.** In the cloud-backed version, replies weren't streamed, because generating speech required the *complete* text first, so there was no point streaming text the user couldn't hear until it was fully generated anyway. With text-to-speech gone, that constraint disappears — so this version streams the response token by token again, which feels noticeably snappier:

```python
stream = ollama.chat.completions.create(model=model_choice, messages=messages, stream=True)
result = ""
for chunk in stream:
    result += chunk.choices[0].delta.content or ""
    yield result
```

**The model dropdown now lists local models instead of providers.** Instead of choosing *which company's API* to call (GPT vs. Claude vs. Ollama), you're now choosing *which locally-downloaded model* to use (`llama3.2`, `qwen2.5`, `mistral-nemo`). Each of these needs to be pulled once with `ollama pull <name>` before it'll appear as a working option — the dropdown doesn't check this for you, so picking a model you haven't pulled yet will error out.

## The tool call still works the same way — with one caveat

The mechanics of tool calling didn't change at all: describe the function to the model with a JSON schema, let the model request it, run the real Python function yourself, and feed the result back before letting the model write its final answer.

```python
response = ollama.chat.completions.create(model=model_choice, messages=messages, tools=tools)
while response.choices[0].finish_reason == "tool_calls":
    tool_message = response.choices[0].message
    responses = handle_tool_calls(tool_message)
    messages.append(tool_message)
    messages.extend(responses)
    response = ollama.chat.completions.create(model=model_choice, messages=messages, tools=tools)
```

What *did* change is reliability. Cloud frontier models like GPT and Claude are specifically trained to follow tool-calling instructions precisely. Smaller open-weight local models vary — some (like `qwen2.5` and recent `llama3.2` builds) handle it reasonably well; older or smaller local models may ignore the tool schema entirely, or format the call incorrectly, causing errors or a plain-text guess instead of a real tool call. This is why the dropdown intentionally only lists a small set of models known to handle tools reasonably — swapping in an arbitrary local model isn't guaranteed to work the same way.

## Why local-only is a genuinely useful thing to build, not just a downgrade

It's worth being explicit about the actual trade-off here, since "no cloud model" can sound like a pure loss:

- **Cost:** completely free to run, no matter how much you use it.
- **Privacy:** nothing you type is ever sent anywhere — useful for sensitive notes, drafts, or just not wanting a third party logging your questions.
- **Offline:** works on a plane, in an exam hall's staff room, anywhere without internet, once the model is downloaded.
- **What you give up:** answer quality and tool-calling reliability, since local open-weight models (especially small ones that run comfortably on a laptop) are generally less capable than frontier cloud models.

This mirrors a real engineering decision teams make constantly: prototype and iterate locally where it's free and private, and only reach for a paid cloud model when the task genuinely needs the extra capability.

## Summary of the moving parts

| Piece | Job |
|---|---|
| `ollama` client | Talks to the local Ollama server using the OpenAI-compatible interface |
| `MODEL_OPTIONS` | The local models offered in the dropdown — must be pulled via `ollama pull` first |
| `SYSTEM_MESSAGE` | Shapes Kernel's persona and behavior |
| `GLOSSARY` + `lookup_glossary_term` | The real function the tool actually runs |
| `glossary_tool` schema | Describes that function to the model in the format it expects |
| `handle_tool_calls` | Executes any tool calls the model requests and reports results back |
| `stream_chat` | Runs the full request → (optional tool call) → streamed final answer cycle |
| `gr.Blocks` + `gr.ChatInterface` | Lays out the model picker above a standard streaming chat UI |

## Where this could go next

- Add a local text-to-speech layer to bring spoken replies back without needing any cloud API.
- Swap the glossary dictionary for a real local RAG pipeline over your own notes, using a local embedding model.
- Add a small check at startup that warns you if a selected model hasn't actually been pulled yet, instead of erroring out mid-conversation.
