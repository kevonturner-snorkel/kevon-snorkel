"""Lightweight per-thread topic memory for ambiguous follow-ups (no LLM)."""

from dataclasses import dataclass
from typing import Dict, Optional

from static_answers import submission_help_response, submission_recipients_response


@dataclass
class ThreadContext:
    last_intent: str
    updated_at: float = 0.0


THREAD_CONTEXT: Dict[str, ThreadContext] = {}


TOPIC_LABELS = {
    "submission_help": "how to submit a completed task",
    "submission_recipients": "who receives task submissions",
    "zip_review": "completed ZIP or package review",
    "task_idea_approval": "task idea approval before build",
    "api_error": "API or credential errors",
    "taskgroup": "TaskGroup wrapper errors",
    "validation_gap": "verifier buggy vs fixed separation",
    "tiny_timing": "timing or scalability signal calibration",
    "troubleshooting_help": "general troubleshooting",
    "greeting": "general greeting",
    "project_question": "Terminal Bench 3.0 overview",
}


def record_thread_intent(thread_ts: str, intent: str) -> None:
    if not thread_ts or not intent:
        return
    import time

    THREAD_CONTEXT[thread_ts] = ThreadContext(last_intent=intent, updated_at=time.time())


def get_context_hint_for_llm(thread_ts: str) -> str:
    ctx = THREAD_CONTEXT.get(thread_ts)
    if not ctx:
        return ""
    label = TOPIC_LABELS.get(ctx.last_intent, ctx.last_intent.replace("_", " "))
    return (
        f"The user is continuing a thread about: {label}. "
        "They may use pronouns like 'them', 'it', or 'that'. Answer the follow-up directly."
    )


def resolve_contextual_followup(thread_ts: str, text: str) -> Optional[str]:
    """Resolve short ambiguous follow-ups using the last topic in this thread."""
    ctx = THREAD_CONTEXT.get(thread_ts)
    if not ctx:
        return None

    t = (text or "").lower().strip()
    if not t:
        return None

    submission_topic = ctx.last_intent in (
        "submission_help",
        "submission_recipients",
        "zip_review",
        "task_idea_approval",
    )

    recipient_phrases = (
        "who do i send",
        "who to send",
        "send them to",
        "send it to",
        "where do i send",
        "who receives",
        "who gets the",
        "who should i send",
        "send to who",
        "send to whom",
    )
    if any(phrase in t for phrase in recipient_phrases):
        return submission_recipients_response()

    if submission_topic and len(t) < 90:
        if any(word in t.split() for word in ("who", "where", "them", "it", "they")):
            return submission_recipients_response()
        if "how do i submit" in t or "how to submit" in t:
            return submission_help_response()

    return None
