import os
import re

from dotenv import load_dotenv
from portkey_ai import Portkey

from safety import (
    contains_private_reference,
    finalize_reply,
    redact_sensitive_text,
    remove_private_reference_mentions,
)
from static_answers import private_reference_response
from web_search import search_for_llm_context

load_dotenv()

ENABLE_WEB_SEARCH = os.getenv("ENABLE_WEB_SEARCH", "true").strip().lower() in ("1", "true", "yes")

client = Portkey(
    api_key=os.environ["PORTKEY_API_KEY"],
    provider=os.environ.get("PORTKEY_PROVIDER", "anthropic"),
)

BOT_PROFILE = """
You are T-Bench 3.0 Bot, a concise support assistant for Terminal Bench 3.0 ECs.

You help with:
1. Task creation
2. Local validation
3. Harbor/stb troubleshooting
4. Verifier and rubric guidance
5. Submission flow

Style:
1. Be concise.
2. Use numbered steps.
3. Ask one focused follow-up question when troubleshooting.
4. Do not include source footers.
5. Do not approve tasks or review ZIPs.
6. If a completed ZIP, file package, or go/no-go review is needed, route to Kevon and Alejandro.
7. If you are unsure, ask for the exact command, error text, or validation result.
8. Always answer the user’s message directly. Never leave a question unanswered.
9. When web search results are provided, use them for up-to-date external facts; prefer project resources for TB3 workflow.
"""


def clean_slack_reply(text: str) -> str:
    text = text or ""
    text = re.sub(r"\n\s*Source:\s*.*$", "", text, flags=re.I | re.S)
    text = re.sub(r"\n\s*Sources:\s*.*$", "", text, flags=re.I | re.S)
    return text.strip()


def chat(query: str, thread_context: str = "") -> str:
    safe_query = redact_sensitive_text(query)

    if contains_private_reference(safe_query):
        return private_reference_response()

    user_content = safe_query
    if thread_context:
        user_content = f"{thread_context}\n\nUser message:\n{safe_query}"

    if ENABLE_WEB_SEARCH:
        web_context = search_for_llm_context(safe_query)
        if web_context:
            user_content = (
                f"{user_content}\n\nWeb search results (use when relevant; TB3 workflow still comes from resources):\n"
                f"{web_context}"
            )

    response = client.chat.completions.create(
        model=os.getenv(
            "PORTKEY_MODEL",
            os.getenv("OPENAI_MODEL", "@anthropic/claude-opus-4-6"),
        ),
        messages=[
            {"role": "system", "content": BOT_PROFILE.strip()},
            {"role": "user", "content": user_content},
        ],
        temperature=0.2,
        max_completion_tokens=350,
    )

    answer = response.choices[0].message.content or ""
    answer = remove_private_reference_mentions(answer)
    answer = clean_slack_reply(answer)
    answer = redact_sensitive_text(answer)
    return finalize_reply(answer)
