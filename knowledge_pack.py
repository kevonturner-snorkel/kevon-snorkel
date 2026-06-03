import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List


SAFE_RESOURCE_FILES = [
    {
        "path": "Terminus 3.0 Guidelines.txt",
        "source_type": "project_guidelines",
        "priority": 5,
    },
    {
        "path": "Troubleshooting-Baseline.md",
        "source_type": "troubleshooting",
        "priority": 4,
    },
    {
        "path": "Task-Quality-Baseline.md",
        "source_type": "task_quality",
        "priority": 4,
    },
    {
        "path": "Terminal-Bench 3.0 readme.txt",
        "source_type": "public_background",
        "priority": 1,
    },
]

PRIVATE_REFERENCE_FILES = {
    "rubrics (1).txt",
    "Task-Idea (1).txt",
}


GLOBAL_PROJECT_CONTEXT = """
Project context:
Terminal Bench 3.0 / T-Bench 3.0 is a Snorkel EC task-creation workflow for contributors creating, testing, validating, and internally submitting Terminal-Bench tasks.

Core workflow:
1. ECs calibrate on guidelines and rubrics.
2. ECs propose task ideas and rubrics.
3. ECs wait for approval from Kevon and Alejandro before full development.
4. ECs create task files, environment, tests, oracle solution, and validation evidence.
5. ECs validate locally with Harbor/stb checks.
6. ECs submit completed ZIPs, validation evidence, and relevant notes to Kevon and Alejandro via Slack.
7. The team reviews and requests revisions if needed.

Support behavior:
1. The bot should help answer project, task, CLI, Harbor, Docker, validation, and troubleshooting questions.
2. The bot should not approve task ideas.
3. The bot should not fully review task ZIPs or Slack files.
4. The bot should route task approval, completed ZIP review, and go/no-go decisions to Kevon and Alejandro.
5. The bot should ask one focused diagnostic question at a time for troubleshooting.
6. The bot should use numbered steps instead of dash bullets.
7. The bot should not include source footers in Slack replies.

Private reference rule:
Private task examples and private rubric references may inform internal development of generic baselines, but they must not be quoted, recreated, or exposed to ECs.
""".strip()


@dataclass
class KnowledgeChunk:
    source_name: str
    source_type: str
    priority: int
    text: str
    terms: set[str]


@dataclass
class KnowledgePack:
    loaded_at: float
    global_context: str
    chunks: List[KnowledgeChunk]
    loaded_files: List[str]


_PACK: KnowledgePack | None = None


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1")


def tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-zA-Z0-9_\-]{3,}", (text or "").lower())
    stop = {
        "the", "and", "for", "with", "that", "this", "from", "into", "your",
        "you", "are", "can", "will", "should", "task", "tasks", "bench",
        "terminal", "tbench", "terminus", "please", "help",
    }
    return {word for word in words if word not in stop}


def chunk_text(text: str, max_chars: int = 1100) -> List[str]:
    paragraphs = re.split(r"\n\s*\n", text or "")
    chunks = []
    current = ""

    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        if len(current) + len(paragraph) + 2 > max_chars:
            if current:
                chunks.append(current)
            current = paragraph
        else:
            current = f"{current}\n\n{paragraph}".strip()

    if current:
        chunks.append(current)

    return chunks


def build_knowledge_pack(force: bool = False) -> KnowledgePack:
    global _PACK

    if _PACK is not None and not force:
        return _PACK

    chunks: List[KnowledgeChunk] = []
    loaded_files: List[str] = []

    for cfg in SAFE_RESOURCE_FILES:
        path = Path(cfg["path"])

        if not path.exists():
            continue

        if path.name in PRIVATE_REFERENCE_FILES:
            continue

        text = read_text(path)
        loaded_files.append(path.name)

        for chunk in chunk_text(text):
            chunks.append(
                KnowledgeChunk(
                    source_name=path.name,
                    source_type=cfg["source_type"],
                    priority=int(cfg["priority"]),
                    text=chunk,
                    terms=tokenize(chunk),
                )
            )

    _PACK = KnowledgePack(
        loaded_at=time.time(),
        global_context=GLOBAL_PROJECT_CONTEXT,
        chunks=chunks,
        loaded_files=loaded_files,
    )

    return _PACK


def get_knowledge_pack() -> KnowledgePack:
    return build_knowledge_pack(force=False)


def retrieve_snippets(query: str, top_k: int = 3, max_chars: int = 3000) -> List[Dict[str, str]]:
    pack = get_knowledge_pack()
    query_terms = tokenize(query)

    if not query_terms:
        return []

    scored = []

    for chunk in pack.chunks:
        overlap = query_terms.intersection(chunk.terms)
        if not overlap:
            continue

        score = len(overlap) + (0.15 * chunk.priority)
        scored.append((score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)

    results = []
    used_chars = 0

    for score, chunk in scored:
        if used_chars >= max_chars:
            break

        snippet = chunk.text[:1200]
        used_chars += len(snippet)

        results.append(
            {
                "source_name": chunk.source_name,
                "source_type": chunk.source_type,
                "text": snippet,
                "score": str(round(score, 3)),
            }
        )

        if len(results) >= top_k:
            break

    return results


def get_tiny_hint(query: str, max_chars: int = 400) -> str:
    """Small optional hint for LLM fallback — not full RAG injection."""
    snippets = retrieve_snippets(query, top_k=1, max_chars=max_chars)
    if not snippets:
        return ""
    snippet = snippets[0]["text"][:max_chars].strip()
    return snippet


def get_compact_context(query: str) -> str:
    """Legacy helper; prefer get_tiny_hint for Slack replies."""
    return get_tiny_hint(query, max_chars=400)
