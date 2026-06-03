import re
from dataclasses import dataclass
from typing import Literal


Intent = Literal[
    "taskgroup",
    "zip_review",
    "task_idea_approval",
    "validation_gap",
    "tiny_timing",
    "task_quality",
    "api_error",
    "greeting",
    "submission_help",
    "submission_recipients",
    "submission_aftercare",
    "team_contacts",
    "troubleshooting_help",
    "stb_command_help",
    "project_question",
    "out_of_scope",
    "llm",
]


@dataclass
class DispatchResult:
    intent: Intent
    reason: str


def norm(text: str) -> str:
    text = text or ""
    text = re.sub(r"<@[A-Z0-9_]+>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text)
    text = text.strip().lower()
    # Drop duplicate repeated questions in one paste (common in Slack).
    parts = re.split(r"[.?!]\s+", text)
    seen = set()
    kept = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        key = part
        if key in seen:
            continue
        seen.add(key)
        kept.append(part)
    if kept:
        text = ". ".join(kept)
    return text.strip()


def dispatch(text: str) -> DispatchResult:
    t = norm(text)

    if (
        "taskgroup" in t
        or "task group" in t
        or "sub-exception" in t
        or "1 sub-exception" in t
    ):
        return DispatchResult("taskgroup", "TaskGroup known issue")

    if (
        ("buggy" in t and "passing" in t)
        or ("baseline" in t and "fix" in t and ("differentiat" in t or "separat" in t))
        or ("threshold" in t and "not reliably" in t)
        or ("checker" in t and "not reliably" in t)
    ):
        return DispatchResult("validation_gap", "Verifier is not separating buggy/fixed behavior")

    if (
        ("speedup" in t or "scalability" in t or "execution time" in t or "runtime" in t)
        and ("too small" in t or "not meaningful" in t or "compiler" in t or "volatile" in t)
    ):
        return DispatchResult("tiny_timing", "Timing signal is too small/noisy")

    if (
        ("zip" in t or "slack file" in t or "attached file" in t or "validation package" in t)
        and ("review" in t or "approve" in t or "go/no-go" in t or "can i proceed" in t)
    ):
        return DispatchResult("zip_review", "User asks for full package/file review")

    if "completed zip" in t or "final submission package" in t:
        return DispatchResult("zip_review", "Completed submission review")

    if "task idea" in t and ("approve" in t or "start" in t or "build" in t):
        return DispatchResult("task_idea_approval", "Task idea approval")

    if any(
        x in t
        for x in [
            "strong tb3 task",
            "good tb3 task",
            "ideal tb3 task",
            "what makes a strong",
            "task quality",
            "tb3 standard",
            "t-bench standard",
            "tbench standard",
            "bench 3.0 standard",
            "quality standard",
            "quality bar",
            "quality baseline",
        ]
    ) or ("standard" in t and any(x in t for x in ["t-bench", "tbench", "tb3", "terminal bench"])):
        return DispatchResult("task_quality", "Task-quality / standards guidance")

    if any(
        x in t
        for x in [
            "task-idea (1)",
            "rubrics (1)",
            "private task idea",
            "private reference",
        ]
    ):
        return DispatchResult("out_of_scope", "Private reference request")

    if any(
        phrase in t
        for phrase in [
            "api error",
            "api_error",
            "exiting with api",
            "api failure",
            "api request failed",
            "keep failing",
            "runs failing",
            "run keeps failing",
        ]
    ):
        return DispatchResult("api_error", "API error troubleshooting")

    if t in ("hi", "hello", "hey") or re.match(r"^(hi|hello|hey)\b", t):
        return DispatchResult("greeting", "Short greeting")

    if re.search(r"\bwho is (kevon|alejandro)\b", t) or "who are kevon" in t:
        return DispatchResult("team_contacts", "Reviewer contacts")

    if any(
        phrase in t
        for phrase in [
            "next step",
            "next steps",
            "what happens after",
            "after i submit",
            "after submission",
            "once i submit",
            "submitted my task",
            "after a task is submitted",
        ]
    ) and ("submit" in t or "submission" in t or "submitted" in t):
        return DispatchResult("submission_aftercare", "Post-submission workflow")

    if any(
        phrase in t
        for phrase in [
            "who do i send",
            "who to send",
            "send them to",
            "send it to",
            "where do i send",
            "who receives",
            "who gets the zip",
            "who should i send",
            "send to who",
            "send to whom",
        ]
    ):
        return DispatchResult("submission_recipients", "Who receives submissions")

    if ("submit" in t or "submission" in t) and ("task" in t or "how" in t):
        if not (("review" in t or "approve" in t) and ("zip" in t or "package" in t)):
            return DispatchResult("submission_help", "How to submit a task")

    if "troubleshoot" in t or "help me debug" in t or "help debug" in t:
        return DispatchResult("troubleshooting_help", "General troubleshooting")

    if "what command" in t or "which command" in t or "stb command" in t:
        return DispatchResult("stb_command_help", "stb command guidance")

    if any(
        x in t
        for x in [
            "terminal bench",
            "t-bench",
            "tbench",
            "tb3",
            "harbor",
            "stb",
            "oracle",
            "nop",
            "task.toml",
            "verifier",
            "rubric",
            "what is tbench",
            "what is terminal bench",
        ]
    ):
        return DispatchResult("project_question", "Project-related question")

    if any(x in t for x in ["cake recipe", "recipe", "weather", "sports", "movie recommendation"]):
        return DispatchResult("out_of_scope", "Out-of-scope ask")

    return DispatchResult("llm", "Fallback")
