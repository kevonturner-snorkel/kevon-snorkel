"""Local TB3 resource docs — checked before LLM fallback."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from dispatcher import norm

ROOT = Path(__file__).resolve().parent

RESOURCE_PATHS = [
    ROOT / "Task-Quality-Baseline.md",
    ROOT / "Troubleshooting-Baseline.md",
    ROOT / "troubleshooting_guide.md",
    ROOT / "Terminal-Bench 3.0 readme.txt",
    ROOT / "Terminus 3.0 Guidelines.txt",
]

INTENT_FILE_BOOST: dict[str, list[str]] = {
    "task_quality": ["task-quality", "quality-baseline", "guidelines"],
    "troubleshooting_help": ["troubleshooting", "baseline", "guide"],
    "submission_help": ["readme", "guidelines"],
    "stb_command_help": ["troubleshooting", "baseline", "guide"],
    "project_question": [],
    "api_error": ["troubleshooting", "baseline", "guide"],
}

STOPWORDS = {
    "the",
    "and",
    "for",
    "what",
    "how",
    "are",
    "you",
    "your",
    "this",
    "that",
    "with",
    "from",
    "about",
    "when",
    "where",
    "does",
    "can",
    "trying",
    "understand",
    "please",
    "help",
    "bench",
    "terminal",
}


@dataclass
class ResourceChunk:
    source: str
    title: str
    body: str
    keywords: set[str]


_CHUNKS: list[ResourceChunk] | None = None
_MAX_REPLY_CHARS = 2800


def _tokenize(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]{3,}", (text or "").lower()) if w not in STOPWORDS}


def _clean_doc_text(text: str) -> str:
    text = text or ""
    text = re.sub(r"[\uE000-\uF8FF]", "", text)  # private-use artifacts from pasted docs
    text = re.sub(r"#+\s*", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _split_into_chunks(source: str, text: str) -> list[ResourceChunk]:
    chunks: list[ResourceChunk] = []
    sections = re.split(r"(?m)^##\s+", text)
    if len(sections) <= 1:
        sections = re.split(r"\n{2,}", text)

    for i, section in enumerate(sections):
        section = section.strip()
        if len(section) < 80:
            continue
        lines = section.splitlines()
        title = lines[0].strip()[:120] if lines else source
        body = _clean_doc_text(section)
        if len(body) < 80:
            continue
        keywords = _tokenize(f"{title} {body}")
        chunks.append(ResourceChunk(source=source, title=title, body=body, keywords=keywords))

    if not chunks and len(text.strip()) >= 80:
        body = _clean_doc_text(text)
        chunks.append(
            ResourceChunk(
                source=source,
                title=source,
                body=body[:4000],
                keywords=_tokenize(body),
            )
        )
    return chunks


def _load_chunks() -> list[ResourceChunk]:
    global _CHUNKS
    if _CHUNKS is not None:
        return _CHUNKS

    loaded: list[ResourceChunk] = []
    for path in RESOURCE_PATHS:
        if not path.is_file():
            continue
        raw = path.read_text(encoding="utf-8", errors="ignore")
        source = path.name
        loaded.extend(_split_into_chunks(source, raw))

    _CHUNKS = loaded
    return _CHUNKS


def _file_boost(intent: str | None, source: str) -> float:
    if not intent:
        return 1.0
    hints = INTENT_FILE_BOOST.get(intent, [])
    if not hints:
        return 1.0
    source_l = source.lower()
    if any(h in source_l for h in hints):
        return 2.0
    return 1.0


INTENT_MIN_SCORE: dict[str, float] = {
    "task_quality": 2.0,
    "project_question": 2.0,
    "troubleshooting_help": 2.5,
    "submission_help": 2.5,
    "stb_command_help": 2.5,
    "api_error": 2.5,
}

INTENT_QUERY_EXPAND: dict[str, set[str]] = {
    "task_quality": {"quality", "strong", "verifier", "realistic", "robust"},
    "project_question": {"terminal", "bench", "benchmark", "contributing", "harbor"},
    "troubleshooting_help": {"harbor", "oracle", "docker", "credentials", "command"},
    "api_error": {"harbor", "oracle", "credentials", "docker", "keys"},
}


def lookup_resources(query: str, intent: str | None = None, min_score: float | None = None) -> str | None:
    """Return best matching resource excerpt, or None to fall through to LLM."""
    q_norm = norm(query)
    q_tokens = _tokenize(q_norm)
    if "standard" in q_norm:
        q_tokens |= {"quality", "strong", "verifier", "baseline"}
    if intent in INTENT_QUERY_EXPAND:
        q_tokens |= INTENT_QUERY_EXPAND[intent]
    if not q_tokens:
        return None

    threshold = min_score if min_score is not None else INTENT_MIN_SCORE.get(intent, 3.0)

    best: ResourceChunk | None = None
    best_score = 0.0

    for chunk in _load_chunks():
        overlap = len(q_tokens & chunk.keywords)
        if overlap == 0:
            continue
        score = overlap * _file_boost(intent, chunk.source)
        if score > best_score:
            best_score = score
            best = chunk

    if not best or best_score < threshold:
        return None

    body = best.body.strip()
    title = (best.title or "").strip()
    if title and title != best.source:
        title_prefix = title.lower()[: min(len(title), 60)]
        if not body.lower().startswith(title_prefix):
            body = f"{title}\n\n{body}"
    reply = body.strip()
    if len(reply) > _MAX_REPLY_CHARS:
        reply = reply[: _MAX_REPLY_CHARS - 3].rstrip() + "..."
    return reply


# Intents that should search local docs before short canned static replies.
RESOURCE_LOOKUP_INTENTS = frozenset(
    {
        "project_question",
        "task_quality",
        "troubleshooting_help",
        "stb_command_help",
        "api_error",
        "llm",
    }
)


def reload_resources() -> None:
    """Clear cache (for tests)."""
    global _CHUNKS
    _CHUNKS = None
