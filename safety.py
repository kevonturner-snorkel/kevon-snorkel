import re


SENSITIVE_PATTERNS = [
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}\b"), "[redacted-api-key]"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{20,}\b"), "[redacted-slack-token]"),
    (re.compile(r"\bxapp-[A-Za-z0-9\-]{20,}\b"), "[redacted-slack-app-token]"),

    # Add client-specific names, internal project names, or points of contact here if needed.
    # Example:
    # (re.compile(r"\bSpecific Client Name\b", re.I), "[client]"),
    # (re.compile(r"\bInternal Project Codename\b", re.I), "[internal-project]"),

    # Leave emails and UUIDs visible for now if ECs need to share them for troubleshooting.
    # Uncomment these later if needed:
    # (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[redacted-email]"),
    # (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "[redacted-id]"),
]


PRIVATE_REFERENCE_TERMS = [
    "Task-Idea (1).txt",
    "rubrics (1).txt",
    "private task idea",
    "private rubric reference",
]


def contains_private_reference(text: str) -> bool:
    lowered = (text or "").lower()
    return any(term.lower() in lowered for term in PRIVATE_REFERENCE_TERMS)


def remove_private_reference_mentions(text: str) -> str:
    cleaned = text or ""
    for term in PRIVATE_REFERENCE_TERMS:
        cleaned = cleaned.replace(term, "internal reference")
    return cleaned


def redact_sensitive_text(text: str) -> str:
    redacted = text or ""
    for pattern, replacement in SENSITIVE_PATTERNS:
        redacted = pattern.sub(replacement, redacted)
    return redacted


def clean_slack_reply(text: str) -> str:
    import re

    text = text or ""
    text = re.sub(r"\n\s*Source:\s*.*$", "", text, flags=re.I | re.S)
    text = re.sub(r"\n\s*Sources:\s*.*$", "", text, flags=re.I | re.S)
    text = re.sub(r"^\s*Source:\s*.*$", "", text, flags=re.I | re.M)
    return text.strip()


def finalize_reply(text: str, max_words: int = 120) -> str:
    text = clean_slack_reply(redact_sensitive_text(text or ""))
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words]).rstrip() + "…"
