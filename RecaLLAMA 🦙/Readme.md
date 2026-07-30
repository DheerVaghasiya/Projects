# 🦙 RecaLLAMA

**A technical tutor that remembers what you know - and teaches you accordingly.**

Ask it a question once, and it doesn't just answer - it quietly learns something about you.
Ask about the same topic again next week, and it remembers whether you struggled with it or
breezed through it, and adjusts how deep it goes. All of it running locally through **Ollama**,
with zero API keys and zero data ever leaving your machine.

> The name is a pun on **recall** (memory) + **llama** (the open-weight model family Ollama runs) -
> a tutor built to *recall* what you've learned, powered by a *llama*.

---

## Why this exists

Most "AI tutor" demos are stateless: you ask a question, you get an answer, and the next
question starts from zero - the model has no idea you already asked about decorators
yesterday, or that generators still trip you up. That's fine for a one-off answer, but it's
not how a real tutor works. A real tutor remembers your strengths, adjusts pacing around your
weak spots, and stops re-explaining things you've already got.

RecaLLAMA grew out of the Week 1 exercise from Ed Donner's LLM Engineering course (build a tool
that explains technical questions, using OpenAI and Ollama). This project takes that idea and
gives it an actual memory.

## What it does

- 💬 **Chat-style tutoring**, in a Streamlit web app or a plain terminal - ask anything technical:
  a line of code, a concept, an error message.
- 🗂️ **Saved chat history, like ChatGPT/Claude.** Every conversation is automatically saved and
  titled from its first message, shows up in a sidebar (or via `list`/`load` in the terminal),
  and can be resumed exactly where you left off - or deleted when you don't need it anymore.
- 🧠 **Builds a learning profile of you, automatically.** After every answer, a quick background
  step tags which topics the question touched and how comfortable you seemed with each,
  purely from *how you asked* (a "what is X" question reads very differently from a nuanced
  edge-case question about the same topic).
- 🎯 **Personalizes every future answer** using that profile - topics you're strong in get
  explained faster and in more depth; topics you're weak in get slowed down, broken into more
  steps, and grounded with more examples.
- 👍🤔 **You can correct it directly** - a quick "I understood this well" / "still fuzzy on this"
  after any answer nudges your profile in the right direction, so the tutor's guesses about you
  get more accurate over time instead of just trusting its own inference.
- 📊 **A visible dashboard** of your strengths, in-progress topics, and weak spots, right in the
  sidebar - so it doubles as a lightweight, self-updating skills map.
- 🔒 **Fully local and free** - no API key, no internet dependency, no per-question cost.

## How it works

RecaLLAMA rests on two ideas layered on top of each other:

**1. Ollama speaks the same language as OpenAI.** Ollama exposes an OpenAI-compatible API, so
the standard `openai` Python client can talk to a model running on your own laptop just by
pointing `base_url` at `http://localhost:11434/v1` instead of OpenAI's servers. Nothing else
about the code changes.

**2. Every answer is followed by a silent "profiling" call.** This is the part that makes it
personalized rather than just local:

```
┌──────────────┐    1. question    ┌───────────────────┐    3. tagged topics   ┌────────────────────┐
│  You (app.py │ ───────────────►  │   tutor.py          │ ─────────────────►  │  learner_profile.py │
│  or cli.py)  │                   │  (TechnicalTutor)    │                     │  (LearnerProfile)    │
│              │ ◄───────────────  │  builds personalized │ ◄─────────────────  │  stores/reads         │
└──────┬───────┘  2. streamed      │  prompt + streams     │   4. profile used    │  profile.json         │
       │             answer         │  answer, then runs a  │      next time       │                      │
       │                            │  quick analysis call  │                     │                      │
       │                            └───────────────────┘                       └────────────────────┘
       │
       │ every message saved
       ▼
┌────────────────────┐
│   chat_store.py       │   the same conversation history shown in the
│  (ChatStore)          │   sidebar, so you can pick up any past chat
│  conversations.json    │   right where you left off
└────────────────────┘
```

Step by step:
1. You ask a question. Before sending it, the tutor pulls your current profile summary
   ("strong in X, weak in Y") and folds it directly into the system prompt.
2. The model streams back an answer, already adapted to what it knows about you.
3. A second, quick, non-streaming call asks the same model to tag 1-4 topics the question
   touched on and estimate your familiarity with each, based only on how the question was
   phrased. This step is invisible to you - it never appears in the chat.
4. Those tags update `profile.json` using a moving average (so one unusually easy or hard
   question doesn't wildly swing your score) - and the updated profile is what gets used the
   *next* time you ask something.

Because both the tutoring model and the profiling model are just Ollama calls, this entire
loop runs offline, for free, using only your own compute.

### Project structure

```
recallama/
├── app.py               # Streamlit chat UI + learning profile dashboard
├── cli.py                # Terminal UI with the same personalization
├── tutor.py               # Core engine: prompt building, streaming, profiling calls
├── learner_profile.py      # Reads/writes profile.json, computes strengths/weaknesses
├── chat_store.py           # Reads/writes conversations.json - saved chat history
├── requirements.txt
├── .gitignore             # profile.json and conversations.json are excluded - personal to you
└── README.md
```

## Setup

**1. Install Ollama** (one-time): https://ollama.com/download

**2. Pull a model** (one-time, per model):
```bash
ollama pull llama3.2
```

**3. Clone this project and install Python dependencies:**
```bash
git clone https://github.com/DheerVaghasiya/recallama.git
cd recallama
pip install -r requirements.txt
```

## Usage

### Streamlit app (recommended)
```bash
streamlit run app.py
```
Opens a chat window in your browser, with your learning profile visible in the sidebar as you go.

Use **➕ New chat** in the sidebar to start a fresh conversation - your past ones stay listed
below it, click any of them to resume, or the 🗑️ next to it to delete.

### Terminal version
```bash
python cli.py
python cli.py --model qwen2.5:14b   # use a different model
```
Type `profile` anytime to see your current strengths/weaknesses, `good`/`bad` to correct the
tutor's last guess, `new` to start a fresh conversation, `list` to see your saved conversations,
`load <n>` to resume one by its number, or `exit` to quit.

## Example session

```
You: what is a list comprehension?
Tutor: A list comprehension is a compact way to build a list in one line...

You: profile
  1 question(s) tracked so far.
  Still building: list comprehensions (25/100)

You: what's the difference between a generator expression and a list comprehension
     in terms of memory, and when would a generator actually cause a bug?
Tutor: [notices you're now asking a nuanced comparative question, adjusts pace up,
        moves faster past the basics, focuses on the memory/laziness distinction]

You: profile
  2 question(s) tracked so far.
  In progress: list comprehensions (46/100), generators (58/100)
```

## Possible next steps

- [ ] "Compare models" mode - ask two local models the same question side by side
- [ ] Export your profile + a study plan targeting your weakest topics
- [ ] Save conversations to markdown, ready to drop into a learning journal
- [ ] Optional hosted-model fallback for questions that need extra reasoning power
- [ ] Multiple named profiles, for tracking different subjects separately

## Credits

Built as part of my 730-day learning project, growing out of the Week 1 exercise from
Ed Donner's [LLM Engineering course](https://github.com/ed-donner/llm_engineering).

