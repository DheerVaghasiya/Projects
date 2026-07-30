"""
profile.py

Tracks what the learner knows, per topic, in a small local JSON file.
No database, no server - just a file next to the project, so the whole
"memory" of the tutor is one human-readable JSON file you can open and read.

Mastery is stored as a 0-100 score per topic:
    0-30   -> weak / just starting out
    30-70  -> in progress
    70-100 -> strong

Scores are updated with a simple moving average each time a topic comes up,
so one unusually easy or hard question doesn't swing the score wildly -
it nudges it, the way a real skill assessment would.
"""

import json
import os
import time

DEFAULT_PROFILE_PATH = "profile.json"


def _empty_profile():
    return {"topics": {}, "total_questions": 0}


class LearnerProfile:
    def __init__(self, path: str = DEFAULT_PROFILE_PATH):
        self.path = path
        self.data = self._load()

    def _load(self) -> dict:
        if os.path.exists(self.path):
            try:
                with open(self.path, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, OSError):
                return _empty_profile()
        return _empty_profile()

    def save(self) -> None:
        with open(self.path, "w") as f:
            json.dump(self.data, f, indent=2)

    # --- Recording knowledge ---

    def update_topic(self, topic: str, level_score: int) -> None:
        """
        Blend a new observed mastery estimate into the running score for a topic.
        First time we see a topic, its score is just the observed level.
        After that, we weight 70% old score / 30% new observation, so the
        profile evolves gradually rather than jumping around.
        """
        topic = topic.strip().lower()
        if not topic:
            return
        topics = self.data["topics"]
        existing = topics.get(topic)
        if existing:
            new_score = round(existing["mastery"] * 0.7 + level_score * 0.3)
            times_asked = existing.get("times_asked", 0) + 1
        else:
            new_score = level_score
            times_asked = 1
        topics[topic] = {
            "mastery": max(0, min(100, new_score)),
            "times_asked": times_asked,
            "last_seen": time.strftime("%Y-%m-%d"),
        }
        self.data["total_questions"] += 1
        self.save()

    def adjust_topics(self, topic_names: list[str], delta: int) -> None:
        """
        Manually nudge a set of topics up or down, e.g. after the learner
        clicks "I understood this" (+15) or "still confused" (-15).
        This lets the learner correct the tutor's own guesses directly.
        """
        for name in topic_names:
            name = name.strip().lower()
            if not name:
                continue
            existing = self.data["topics"].get(name, {"mastery": 50, "times_asked": 0})
            new_mastery = max(0, min(100, existing["mastery"] + delta))
            self.data["topics"][name] = {
                "mastery": new_mastery,
                "times_asked": existing.get("times_asked", 0),
                "last_seen": time.strftime("%Y-%m-%d"),
            }
        self.save()

    def manual_set(self, topic: str, mastery: int) -> None:
        """Directly set a topic's mastery score, e.g. via a CLI/UI override."""
        topic = topic.strip().lower()
        mastery = max(0, min(100, mastery))
        existing = self.data["topics"].get(topic, {"times_asked": 0})
        self.data["topics"][topic] = {
            "mastery": mastery,
            "times_asked": existing.get("times_asked", 0),
            "last_seen": time.strftime("%Y-%m-%d"),
        }
        self.save()

    def reset(self) -> None:
        self.data = _empty_profile()
        self.save()

    # --- Reading knowledge back out ---

    def strengths(self, n: int = 5) -> list[tuple[str, int]]:
        topics = self.data["topics"]
        return sorted(
            [(t, d["mastery"]) for t, d in topics.items() if d["mastery"] >= 70],
            key=lambda pair: -pair[1],
        )[:n]

    def weaknesses(self, n: int = 5) -> list[tuple[str, int]]:
        topics = self.data["topics"]
        return sorted(
            [(t, d["mastery"]) for t, d in topics.items() if d["mastery"] <= 45],
            key=lambda pair: pair[1],
        )[:n]

    def in_progress(self, n: int = 5) -> list[tuple[str, int]]:
        topics = self.data["topics"]
        return sorted(
            [(t, d["mastery"]) for t, d in topics.items() if 45 < d["mastery"] < 70],
            key=lambda pair: -pair[1],
        )[:n]

    def all_topics_sorted(self) -> list[tuple[str, int]]:
        return sorted(self.data["topics"].items(), key=lambda kv: -kv[1]["mastery"])

    def summary_text(self) -> str:
        """
        A plain-English summary of the learner's current profile, meant to be
        injected straight into the tutor's system prompt so the model can
        adapt its explanations accordingly.
        """
        if not self.data["topics"]:
            return "No history yet - this is a brand new learner with no tracked topics."

        lines = [
            f"This learner has asked {self.data['total_questions']} question(s) so far, "
            f"across {len(self.data['topics'])} distinct topic(s)."
        ]

        strong = self.strengths()
        if strong:
            lines.append(
                "Topics they're already strong in (skip the basics, go faster and deeper here): "
                + ", ".join(f"{t} ({m}/100)" for t, m in strong)
            )

        mid = self.in_progress()
        if mid:
            lines.append(
                "Topics at an in-progress, intermediate level (some scaffolding still helps): "
                + ", ".join(f"{t} ({m}/100)" for t, m in mid)
            )

        weak = self.weaknesses()
        if weak:
            lines.append(
                "Topics they're still finding difficult (explain slowly, from first principles, "
                "with extra concrete examples): " + ", ".join(f"{t} ({m}/100)" for t, m in weak)
            )

        return "\n".join(lines)
