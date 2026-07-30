"""
tutor.py

Core engine for RecaLLAMA.

Wraps Ollama's OpenAI-compatible API so the UI layers (app.py, cli.py) don't
need to care about model calls, streaming, or how personalization is injected
into the prompt. This module also owns the "silent profiling" step: after
every answer, it makes a quick second call asking the model to tag which
topics the question touched on and how comfortable the learner seemed with
each - that's what feeds LearnerProfile.
"""

import json
from openai import OpenAI

DEFAULT_SYSTEM_PROMPT = """You are a patient, encouraging technical tutor helping a student \
who is actively learning software engineering, data science, and AI/ML.

When answering a question:
- Explain the *purpose* of the code or concept, not just what it literally does.
- Break complex ideas into small, numbered steps.
- Use a short, concrete analogy when it genuinely helps understanding.
- If the question involves code, walk through it piece by piece.
- Keep the tone friendly and direct - no unnecessary filler or over-praising.
- If something is ambiguous, state your assumption and answer anyway.

Respond in Markdown."""

ANALYSIS_SYSTEM_PROMPT = """You are a silent profiling assistant working behind the scenes \
of a tutoring app. You are NOT talking to the student - you are analyzing one question-and-answer \
exchange to update the student's learning profile.

Given the student's question and the answer they were given:
1. Identify 1-4 short, lowercase, general topic tags the question is really about \
(e.g. "list comprehensions", "generators", "flask routing", "attention mechanism"). \
Use consistent, general names so the same topic is tagged the same way across different questions.
2. For each topic, estimate the student's CURRENT familiarity based only on how the question \
was phrased and what it assumed - not on the answer itself. Score 0-100:
   - 0-30: asked a very basic "what is X" / "what does this mean" question, likely new to this
   - 35-65: asked about a specific mechanism, a "why" question, or a minor variation - has some grounding
   - 70-100: asked a nuanced, edge-case, or comparative question - clearly already comfortable

Respond with ONLY valid JSON, nothing else, in exactly this shape:
{"topics": [{"name": "topic name", "estimated_level": 55}]}
"""


class TechnicalTutor:
    """
    A thin wrapper around an Ollama-served model, using the OpenAI-compatible
    /v1 API that Ollama exposes locally. No API key or internet connection
    is required - everything runs on your own machine.
    """

    def __init__(
        self,
        model: str = "llama3.2",
        base_url: str = "http://localhost:11434/v1",
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
    ):
        self.model = model
        self.system_prompt = system_prompt
        # Ollama doesn't check the api_key at all, but the OpenAI client
        # requires some non-empty string to be passed in.
        self.client = OpenAI(base_url=base_url, api_key="ollama")

    # --- Prompt building ---

    def _build_messages(
        self,
        question: str,
        history: list[dict] | None = None,
        profile_summary: str | None = None,
    ) -> list[dict]:
        system_content = self.system_prompt
        if profile_summary:
            system_content += (
                "\n\n---\n"
                "Here is what you currently know about THIS learner, based on their "
                "history with you:\n"
                f"{profile_summary}\n\n"
                "Use this to adapt your explanation: move quickly over things they're "
                "already strong in (don't re-explain basics they've clearly got), slow "
                "down and add more grounding for things they're weak in, and where it "
                "genuinely helps, connect the new topic to something they already know.\n"
                "---"
            )
        messages = [{"role": "system", "content": system_content}]
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": question})
        return messages

    # --- Asking questions ---

    def ask(
        self,
        question: str,
        history: list[dict] | None = None,
        profile_summary: str | None = None,
    ) -> str:
        """Ask a question and get the full answer back in one go (no streaming)."""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=self._build_messages(question, history, profile_summary),
        )
        return response.choices[0].message.content

    def ask_stream(
        self,
        question: str,
        history: list[dict] | None = None,
        profile_summary: str | None = None,
    ):
        """
        Ask a question and yield the answer piece by piece as it's generated.

        Usage:
            for chunk in tutor.ask_stream("What is a decorator?", profile_summary=summary):
                print(chunk, end="", flush=True)
        """
        stream = self.client.chat.completions.create(
            model=self.model,
            messages=self._build_messages(question, history, profile_summary),
            stream=True,
        )
        for chunk in stream:
            content = chunk.choices[0].delta.content
            if content:
                yield content

    # --- Personalization: analyzing the exchange afterwards ---

    def analyze_interaction(self, question: str, answer: str) -> dict | None:
        """
        Make a quick, separate call asking the model to tag the topics covered
        in this exchange and estimate the learner's familiarity with each.
        Returns a dict like {"topics": [{"name": ..., "estimated_level": ...}]}
        or None if the model didn't return usable JSON (fails silently -
        this step should never break the actual tutoring experience).
        """
        prompt = f"Student's question:\n{question}\n\nAnswer they were given:\n{answer[:800]}"
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
            )
            result = response.choices[0].message.content
            parsed = json.loads(result)
            if isinstance(parsed.get("topics"), list):
                return parsed
            return None
        except Exception:
            return None

    def update_profile_from_interaction(self, question: str, answer: str, profile) -> list[str]:
        """
        Runs analyze_interaction() and feeds the result into a LearnerProfile.
        Returns the list of topic names that were touched (handy for showing
        "was this helpful?" feedback buttons tied to those exact topics).
        """
        analysis = self.analyze_interaction(question, answer)
        if not analysis:
            return []
        touched = []
        for topic in analysis.get("topics", []):
            name = topic.get("name")
            level = topic.get("estimated_level")
            if name and isinstance(level, (int, float)):
                profile.update_topic(name, int(level))
                touched.append(name.strip().lower())
        return touched

    def list_available_models(self) -> list[str]:
        """Return names of models currently pulled and available in Ollama."""
        try:
            models = self.client.models.list()
            return sorted(m.id for m in models.data)
        except Exception:
            return []
