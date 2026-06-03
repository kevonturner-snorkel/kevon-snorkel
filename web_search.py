"""Lightweight web search context for LLM fallback."""

from __future__ import annotations

import logging
import os
import re

import httpx

logger = logging.getLogger("tb3_bot")

_ENABLED = os.getenv("ENABLE_WEB_SEARCH", "true").strip().lower() in ("1", "true", "yes")
_TIMEOUT = float(os.getenv("WEB_SEARCH_TIMEOUT_SEC", "6"))
_MAX_CHARS = int(os.getenv("WEB_SEARCH_MAX_CHARS", "1800"))


def _enabled() -> bool:
    return _ENABLED


def _ddg_instant(query: str) -> list[str]:
    lines: list[str] = []
    with httpx.Client(timeout=_TIMEOUT, follow_redirects=True) as client:
        resp = client.get(
            "https://api.duckduckgo.com/",
            params={
                "q": query,
                "format": "json",
                "no_html": 1,
                "skip_disambig": 1,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    if data.get("AbstractText"):
        src = data.get("AbstractSource") or data.get("AbstractURL") or ""
        line = data["AbstractText"]
        if src:
            line = f"{line} ({src})"
        lines.append(line)

    for item in data.get("RelatedTopics") or []:
        if isinstance(item, dict) and item.get("Text"):
            lines.append(item["Text"])
        elif isinstance(item, dict):
            for sub in item.get("Topics") or []:
                if isinstance(sub, dict) and sub.get("Text"):
                    lines.append(sub["Text"])
        if len(lines) >= 6:
            break

    return lines


def _ddg_lite(query: str) -> list[str]:
    lines: list[str] = []
    with httpx.Client(timeout=_TIMEOUT, follow_redirects=True) as client:
        resp = client.get(
            "https://lite.duckduckgo.com/lite/",
            params={"q": query},
            headers={"User-Agent": "tb3-support-bot/1.0"},
        )
        resp.raise_for_status()
        html = resp.text

    for match in re.finditer(
        r'class="result-link"[^>]*>([^<]+)</a>.*?class="result-snippet"[^>]*>([^<]+)',
        html,
        flags=re.S,
    ):
        title = re.sub(r"\s+", " ", match.group(1)).strip()
        snippet = re.sub(r"\s+", " ", match.group(2)).strip()
        if title and snippet:
            lines.append(f"{title}: {snippet}")
        if len(lines) >= 5:
            break

    return lines


def search_web(query: str) -> str:
    if not _enabled():
        return ""

    q = re.sub(r"\s+", " ", (query or "").strip())[:220]
    if not q:
        return ""

    lines: list[str] = []
    try:
        lines = _ddg_instant(q)
        if len(lines) < 2:
            lines.extend(_ddg_lite(q))
    except Exception:
        logger.exception("web_search failed query=%s", q[:80])
        return ""

    if not lines:
        return ""

    text = "\n".join(f"- {line}" for line in lines[:6])
    return text[:_MAX_CHARS]


def search_for_llm_context(query: str) -> str:
    return search_web(query)
