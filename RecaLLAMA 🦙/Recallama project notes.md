# RecaLLAMA: How It Works, What It's Made Of, and How to Build Something Like It

## What this project is

RecaLLAMA is a technical tutor that runs entirely on your own computer (no API key, no internet dependency) and — unlike a plain chatbot — **remembers what you personally know**. Ask it about generators today, ask about them again next week, and it recalls whether you struggled or breezed through last time, and paces its explanation accordingly.

The point of this note isn't just "here's what I built" — it's written so that someone with no prior exposure to this project could read it and rebuild the same thing themselves, understanding *why* every piece is there.

---

## The concepts you need before touching the code

If any of these are unfamiliar, it's worth a quick side-read before diving into the project itself. Everything below is used directly in RecaLLAMA's code.

### 1. What an LLM API call actually looks like
Every call to a model (OpenAI, Ollama, anything) is built from a `messages` list — a sequence of turns, each with a `role` (`system`, `user`, or `assistant`) and `content` (the text). The `system` role sets the model's behavior/personality; `user` and `assistant` are the back-and-forth conversation.

```python
messages = [
    {"role": "system", "content": "You are a helpful tutor."},
    {"role": "user", "content": "What is a for loop?"}
]
```

### 2. Classes and `__init__`
A class is a blueprint for an object that bundles data and behavior together. `__init__` runs once when you create the object, setting up its starting state.

```python
class Dog:
    def __init__(self, name):
        self.name = name  # stored on the object

    def bark(self):
        return f"{self.name} says woof"
```

RecaLLAMA uses two classes: `TechnicalTutor` (talks to the model) and `LearnerProfile` (remembers what you know).

### 3. Generators and `yield`
A normal function returns one value and ends. A generator function uses `yield` instead of `return`, which lets it hand back a value, *pause*, and continue later when asked for the next one. This is exactly how streaming works — the model sends back tiny pieces of text one at a time, and a generator is how Python represents "a sequence of things that arrive over time" rather than "one thing that showed up all at once."

```python
def countdown(n):
    while n > 0:
        yield n
        n -= 1

for number in countdown(3):
    print(number)  # prints 3, 2, 1 — one at a time, not all at once
```

### 4. JSON and `json.loads` / `json.dumps`
JSON is a plain-text format for structured data (like a Python dictionary, but universal across programming languages). `json.dumps(python_dict)` turns a dictionary into JSON text; `json.loads(json_text)` turns JSON text back into a Python dictionary. RecaLLAMA relies on this constantly — both for saving your learning profile to disk, and for getting the model to hand back structured data instead of free-form prose.

### 5. Dictionaries and `.get()`
`some_dict.get("key")` reads a value out of a dictionary but returns `None` (instead of crashing) if the key doesn't exist — safer than `some_dict["key"]` when you're not 100% sure the key is there. Used throughout to safely pull fields out of the model's JSON responses.

### 6. Type hints (`str`, `list[dict]`, `int | None`)
Things like `def ask(self, question: str) -> str:` are type hints — they document what type of data goes in and comes out, without actually being enforced at runtime. They're there purely to make the code easier to read and to catch mistakes early if you use an editor that understands them (like VS Code).

### 7. f-strings
`f"Hello {name}"` is Python's way of embedding a variable directly inside a string. Used everywhere in this project to build prompts dynamically.

---

## The building blocks (technologies) used

| Component | What it is | Why it's here |
|---|---|---|
| **Ollama** | A program that runs open-weight LLMs (Llama, Qwen, Mistral, etc.) locally on your own machine | Lets the whole project run with zero API cost and zero internet dependency |
| **Ollama's OpenAI-compatible API** | Ollama exposes a local server that speaks the exact same API shape as OpenAI's | Means we get to use the well-documented, well-supported `openai` Python library to talk to a *local* model, instead of writing custom networking code |
| **`openai` Python library** | The official client library for calling OpenAI-shaped chat APIs | Handles all the HTTP requests/responses for us — we just call `.chat.completions.create(...)` |
| **Streamlit** | A Python library for building simple, interactive web apps with no HTML/CSS/JavaScript required | Gives us a real chat interface (`app.py`) in a few dozen lines of pure Python |
| **JSON mode (`response_format`)** | An API setting that forces the model's raw output to be valid JSON | Used for the "profiling" step, where we need the model's output to be data our code can loop over, not prose a human reads |
| **A local JSON file (`profile.json`)** | The simplest possible "database" — just a text file | Stores your learning profile between sessions, with zero setup (no real database needed for a project this size) |
| **A second JSON file (`conversations.json`)** | Same idea, a different file | Stores every past conversation — title, timestamps, full message history — so the app can show a ChatGPT/Claude-style sidebar of past chats |
| **`uuid`** (Python standard library) | Generates random, near-guaranteed-unique IDs | Gives every saved conversation a short, unique identifier without needing a real database's auto-increment |
| **`datetime`** (Python standard library) | Reads and formats the current date/time | Timestamps each conversation so the sidebar can sort by "most recently updated" |

---

## How the whole system fits together

```
 You ask a question
        │
        ▼
┌─────────────────┐
│   app.py /        │   1. Reads your current profile.json
│   cli.py           │   2. Sends question + profile summary + history to tutor.py
│  (the interface)   │   4. Displays the streamed answer as it arrives
└─────────────────┘   6. Hands the finished answer back to tutor.py for analysis
        │       │              7. Also saves this exchange to conversations.json
        ▼       └──────────────────────────────┐
┌─────────────────┐                          ▼
│    tutor.py        │   3. Builds the full prompt,   ┌────────────────────┐
│ (TechnicalTutor)   │      calls Ollama, streams the  │   chat_store.py       │
│                    │      answer back                │  (ChatStore)          │
│                    │   5. After the answer is done,   │  reads/writes         │
│                    │      makes a SECOND quiet call    │  conversations.json    │
│                    │      to tag topics + familiarity  └────────────────────┘
└─────────────────┘
        │
        ▼
┌─────────────────┐
│ learner_profile.py │   8. Takes those tags, blends them into your saved mastery
│ (LearnerProfile)   │      scores, and writes the update to profile.json
└─────────────────┘
```

Two LLM calls happen per question, not one: the first *answers* your question, the second *analyzes* the exchange to update what the tutor knows about you. You never see the second call — it's silent bookkeeping. Separately (and independently of either LLM call), every exchange also gets appended to that conversation's saved history, so the whole thing is recoverable later exactly as it happened.

---

## File by file: what each piece does and how

### `learner_profile.py` — the memory

This file's only job is reading and writing `profile.json`, and turning the raw numbers into something the model can use.

**The data shape.** Each topic gets stored like this:
```json
{
  "topics": {
    "generators": {"mastery": 62, "times_asked": 3, "last_seen": "2026-07-25"}
  },
  "total_questions": 3
}
```
`mastery` is a 0–100 score. 0–30 means "weak," 30–70 "in progress," 70–100 "strong."

**The moving average update.** Every time a topic comes up again, we don't just overwrite the old score — we blend it:
```python
new_score = round(existing["mastery"] * 0.7 + level_score * 0.3)
```
This means the *old* score still counts for 70% of the new one, and the newest observation only nudges it by 30%. Why do this instead of just replacing the score? Because a single question is a noisy signal — maybe you asked a simple question about a topic you actually know well because you were double-checking something. A moving average means one odd data point doesn't wildly swing your whole profile; it takes a *pattern* of questions to meaningfully shift a score.

**Turning numbers into a paragraph the model can read.** `summary_text()` doesn't hand the raw JSON to the model — it converts the numbers into plain English:
```python
"Topics they're already strong in (skip the basics, go faster and deeper here): decorators (85/100)"
```
This matters because LLMs are much better at following natural-language instructions embedded in a sentence than at parsing raw structured data mid-prompt. We do the "translation from numbers to instructions" ourselves in Python, so the model doesn't have to.

**Manual overrides.** `adjust_topics()` and `manual_set()` exist so a human (you) can directly correct the tutor's inferred guess — clicking "I understood this well" calls `adjust_topics([...], +15)`, nudging those topics up regardless of what the model guessed.

---

### `tutor.py` — the brain

This is the only file that actually talks to the model. Everything else goes through it.

**Connecting to a local model instead of OpenAI's servers:**
```python
self.client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
```
This one line is the entire trick behind "free, local AI." The `OpenAI` class doesn't actually know or care that it's OpenAI's own servers — you can point `base_url` anywhere that speaks the same API shape. Ollama runs a tiny local web server at `localhost:11434` that speaks that exact shape, so this line redirects every request there instead. The `api_key` is required by the library's code but Ollama doesn't actually check it — hence the placeholder string `"ollama"`.

**Building the prompt with personalization folded in:**
```python
def _build_messages(self, question, history=None, profile_summary=None):
    system_content = self.system_prompt
    if profile_summary:
        system_content += f"\n\n---\nHere is what you currently know about THIS learner...\n{profile_summary}\n---"
    messages = [{"role": "system", "content": system_content}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": question})
    return messages
```
This is the single most important function in the project. It takes the tutor's baseline personality (`self.system_prompt`), and — only if we have profile data — appends the learner's strengths/weaknesses paragraph directly onto the end of the system message. The model reads this once, before it ever sees your question, so by the time it starts answering, it already "knows" to slow down on weak topics and speed up on strong ones.

**Streaming the answer:**
```python
def ask_stream(self, question, history=None, profile_summary=None):
    stream = self.client.chat.completions.create(
        model=self.model,
        messages=self._build_messages(question, history, profile_summary),
        stream=True,
    )
    for chunk in stream:
        content = chunk.choices[0].delta.content
        if content:
            yield content
```
`stream=True` tells the API to send the response back as a sequence of small pieces instead of one big blob. Each `chunk` is a tiny fragment; `chunk.choices[0].delta.content` pulls the actual new text out of it (it's sometimes empty/`None`, hence the `if content:` check). Using `yield` here (rather than `return`) is what turns this into a generator — the caller (`app.py`/`cli.py`) can loop over it and print/display each piece the instant it arrives, instead of waiting for the whole answer.

**The silent profiling call — this is what makes it "personalized" rather than just "local":**
```python
def analyze_interaction(self, question, answer):
    prompt = f"Student's question:\n{question}\n\nAnswer they were given:\n{answer[:800]}"
    response = self.client.chat.completions.create(
        model=self.model,
        messages=[
            {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
    )
    result = response.choices[0].message.content
    return json.loads(result)
```
Notice this is a completely separate call from the one that answered your question — same model, different job. Its system prompt (`ANALYSIS_SYSTEM_PROMPT`) tells the model: don't talk to the student, just look at the exchange and tag which topics it covered and how comfortable the student seemed, based only on how the question was phrased. `response_format={"type": "json_object"}` forces the reply to be valid JSON (rather than a conversational sentence), because the very next line, `json.loads(result)`, needs to parse it as data. If this call fails for any reason (bad JSON, model hiccup, Ollama not running), it's wrapped in a `try/except` that just returns `None` — this analysis step should never be able to crash the actual tutoring experience.

**Why estimate familiarity from the question, not the answer?** Because the answer is written by the tutor, not the student — it doesn't tell you anything about what the *student* already knew. But how someone phrases a question is a genuine signal: "what is a decorator?" reads very differently from "why does my decorator lose the wrapped function's docstring?" The second question could only be asked by someone who already understands decorators at a working level — that's the exact kind of pattern-detection an LLM is well suited for.

---

### `chat_store.py` — saved conversation history (the ChatGPT/Claude-style sidebar)

This file's only job is turning past conversations into something you can browse, resume, and delete — the same experience as the chat history sidebar in ChatGPT or Claude, built from scratch with nothing but a JSON file.

**Generating a unique ID for each conversation:**
```python
conv_id = uuid.uuid4().hex[:8]
```
`uuid.uuid4()` (part of Python's standard library — no installation needed) generates a random identifier so astronomically unlikely to collide with another one that we don't need to check for duplicates. `.hex[:8]` just shortens it to 8 characters, which is still plenty unique for a personal project, and reads a lot better than a full 32-character UUID.

**Auto-generating a title, the way ChatGPT/Claude do:**
```python
def _make_title(first_message: str) -> str:
    title = " ".join(first_message.split())
    if len(title) > TITLE_MAX_LENGTH:
        title = title[:TITLE_MAX_LENGTH].rstrip() + "..."
    return title or "Untitled chat"
```
`first_message.split()` breaks the message into a list of words (splitting on any whitespace, including newlines), and `" ".join(...)` glues them back together with single spaces — a quick way to collapse multi-line pasted code or messy spacing into one clean line for a title. Then it's just truncated to a sensible length with `...` appended if it's too long.

**Storing everything in one dictionary, keyed by ID:**
```python
self.data[conv_id] = {
    "id": conv_id,
    "title": _make_title(first_message),
    "created_at": timestamp,
    "updated_at": timestamp,
    "messages": [],
}
```
The whole file is one big dictionary where each key is a conversation's ID and each value is that conversation's data. This is what makes `delete_conversation()` and `update_messages()` trivially simple — they just look up `self.data[conv_id]` directly instead of searching through a list.

**Sorting conversations for the sidebar:**
```python
def list_conversations(self) -> list[dict]:
    conversations = list(self.data.values())
    conversations.sort(key=lambda c: c["updated_at"], reverse=True)
    return conversations
```
`.values()` pulls out just the conversation dictionaries (ignoring the keys/IDs), and `.sort(key=..., reverse=True)` orders them newest-updated-first — exactly how a chat sidebar should read, with whatever you were just talking about at the very top. Because `updated_at` is stored as an ISO-format timestamp string (`"2026-07-25T10:07:12"`), plain string sorting already puts them in the right chronological order — no need to parse dates back into actual `datetime` objects just to sort them.

**Why a completely separate file from `profile.json`?** They store fundamentally different things: `profile.json` is *what you know* (a handful of topic-mastery scores that get updated in place), while `conversations.json` is *what you said* (the full, unedited history of every exchange). Keeping them apart also means either one can be reset independently — clearing your chat history doesn't erase your learning profile, and vice versa.

---

### `app.py` — the Streamlit interface

Streamlit's whole philosophy: write plain Python top to bottom, and it re-runs your entire script from top to bottom every time something changes (like a button click or new chat message) — no manual UI-refresh logic needed.

**Session state — remembering things across reruns:**
```python
if "messages" not in st.session_state:
    st.session_state.messages = []
```
Because Streamlit reruns the whole script constantly, a plain Python variable would reset every time. `st.session_state` is a special dictionary that *survives* reruns for as long as your browser tab stays open — it's how the chat history and last-tracked-topics persist across each new message.

**Streaming into the UI:**
```python
placeholder = st.empty()
full_answer = ""
for chunk in tutor.ask_stream(question, history=..., profile_summary=...):
    full_answer += chunk
    placeholder.markdown(full_answer + "▌")
placeholder.markdown(full_answer)
```
`st.empty()` reserves an empty spot on the page that we can keep overwriting. Each time a new chunk of text arrives from the generator, we append it to `full_answer` and re-render that same spot — the trailing `"▌"` is a fake cursor that makes it look like the text is actively being typed. Once the loop ends, we do one final render without the cursor.

**Wiring in the chat history sidebar:**
```python
for conv in chat_store.list_conversations():
    is_active = conv["id"] == st.session_state.active_conversation_id
    col1, col2 = st.columns([5, 1])
    if col1.button(conv["title"], key=f"load_{conv['id']}"):
        load_chat(conv["id"])
        st.rerun()
    if col2.button("🗑️", key=f"delete_{conv['id']}"):
        chat_store.delete_conversation(conv["id"])
```
Every past conversation becomes one clickable button in the sidebar, plus a small delete button next to it. Notice each button needs a unique `key=` — Streamlit identifies widgets by their key, and without one, it can't tell two buttons with different conversation IDs apart if they happen to render with the same label. `load_chat()` (defined earlier in the file) just copies that conversation's saved messages into `st.session_state.messages`, so the whole page re-renders showing that history as if you'd never left it.

**When a saved record actually gets created:**
```python
if st.session_state.active_conversation_id is None:
    st.session_state.active_conversation_id = chat_store.create_conversation(question)
```
A brand-new chat doesn't get saved the instant you open the app — it only becomes a real, titled entry in `conversations.json` the moment you send your *first* message, since that's the earliest point a sensible title can be generated. Every message after that just calls `chat_store.update_messages(...)`, overwriting that conversation's stored message list with the latest version.

**Wiring in the feedback buttons:**
```python
if col1.button("👍 I understood this well"):
    profile.adjust_topics(st.session_state.last_topics, +15)
```
`st.session_state.last_topics` holds whichever topics the *most recent* answer was tagged with (set right after `update_profile_from_interaction` runs). Clicking the button calls `adjust_topics` with a `+15` or `-15` nudge — a direct, human override sitting right next to the automatic inference.

---

### `cli.py` — the terminal interface

Same underlying engine (`tutor.py` + `learner_profile.py`), just a plain `while True:` loop reading input from the keyboard instead of a web page. It supports typed commands (`profile`, `good`, `bad`, `reset`, `exit`) instead of buttons, because a terminal doesn't have clickable UI elements — this is a good example of how keeping the "brain" (`tutor.py`) separate from the "interface" let two very different front-ends reuse all the same logic without duplicating it.

---

## What I learned building this

- **Personalization doesn't require a custom-trained model.** All of RecaLLAMA's "memory" is just: a JSON file, a moving average formula, and a second prompt that turns numbers into a sentence the model reads before answering. No fine-tuning, no embeddings, no vector database — sometimes the simplest possible data structure is enough.
- **One model can play two different roles in the same app.** The exact same local model that answers questions is also the one silently grading how well you seem to know the topic. Prompting is what separates the two jobs — the analysis call's system prompt explicitly tells it "you are not talking to the student," which is the only thing stopping it from acting like a chatty tutor here too.
- **JSON mode is what makes an LLM output usable as *data*, not just text.** Without `response_format={"type": "json_object"}`, the profiling step would constantly break — the model might add a sentence before the JSON, or produce near-valid JSON with a typo. Forcing strict JSON is what lets `json.loads()` reliably work every time.
- **Separating "engine" from "interface" pays off immediately.** Because `tutor.py` and `learner_profile.py` know nothing about Streamlit or the terminal, building the CLI version after the Streamlit version took almost no extra code — it's the same brain wearing a different face.
- **Streaming plus session state is what makes an AI app feel alive.** A model that "answers" all at once, with the whole page reset between messages, feels clunky by comparison — the placeholder-plus-generator pattern here is a small trick that does a lot of work for perceived quality.
- **A "ChatGPT-style" chat history feature is mostly just a dictionary and a sort.** It's easy to assume saved, resumable conversations need a real database — in practice, one JSON file keyed by a short random ID, sorted by a timestamp string, gets you the entire experience: auto-titled chats, resuming exactly where you left off, and deleting old ones.

---

## Checklist: what you'd need to build something like this yourself

1. **Install Ollama, pull a model** (`ollama pull llama3.2`) — this is your free, local LLM.
2. **Understand the OpenAI Python client can point anywhere** — `OpenAI(base_url=..., api_key=...)` is the core trick that makes "local AI app" possible with almost no new code to learn.
3. **Write one class that talks to the model** (`TechnicalTutor`) — with a normal `ask()` and a streaming `ask_stream()` using `yield`.
4. **Design a second, silent prompt** whose only job is to extract structured tags (topics + confidence) from a conversation, using `response_format={"type": "json_object"}` so you can safely `json.loads()` its output.
5. **Store the result somewhere simple** — a JSON file is genuinely enough for a personal project like this. Update it with a moving average, not a hard overwrite, so noisy single data points don't wreck it.
6. **Turn stored numbers back into a sentence** the model can read — this is the step that closes the loop and makes the *next* answer actually different from the first.
7. **Build a thin interface on top** (Streamlit for a browser UI, or a plain `while True:` loop for a terminal one) that only ever calls into your engine class — never duplicate LLM-calling logic inside the UI code itself.
8. **Let the human correct the machine.** A simple 👍/🤔 (or typed `good`/`bad`) override is a small addition that meaningfully improves how trustworthy the personalization feels over time.
9. **Add saved, resumable conversations the same lightweight way.** A dictionary keyed by a short random ID (`uuid.uuid4().hex[:8]`), a title auto-generated from the first message, and a timestamp to sort by is genuinely all it takes to get a ChatGPT/Claude-style history sidebar - no database required.
