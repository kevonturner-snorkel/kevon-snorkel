import logging
import os
import time
from collections import OrderedDict

from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from slack_sdk import WebClient

from ai import chat
from bot_logging import LOG_FILE, setup_logging
from dispatcher import dispatch
from llm_runtime import LLM_TIMEOUT_FALLBACK, run_llm_with_timeout, run_with_timeout
from resources import RESOURCE_LOOKUP_INTENTS, lookup_resources
from safety import finalize_reply
from static_answers import (
    api_error_response,
    bot_error_response,
    greeting_response,
    always_reply_fallback,
    llm_disabled_response,
    out_of_scope_response,
    terminal_bench_overview_response,
    stb_command_help_response,
    submission_help_response,
    submission_recipients_response,
    submission_aftercare_response,
    team_contacts_response,
    task_idea_approval_response,
    task_quality_response,
    tiny_timing_response,
    troubleshooting_help_response,
    validation_gap_response,
    zip_review_response,
)
from support_engine import (
    clean_mention_text,
    get_active_flow,
    handle_support,
    handle_taskgroup,
    has_active_support_thread,
)
from thread_context import (
    get_context_hint_for_llm,
    record_thread_intent,
    resolve_contextual_followup,
)

load_dotenv()
setup_logging()
log = logging.getLogger("tb3_bot")

ENABLE_LLM = os.getenv("ENABLE_LLM", "true").lower() in ("1", "true", "yes", "on")
ENABLE_REACTIONS = True
ENABLE_THREAD_MESSAGE_HANDLER = os.getenv(
    "ENABLE_THREAD_MESSAGE_HANDLER", "true"
).lower() in ("1", "true", "yes", "on")
ENABLE_SUPPORT_THREAD_FOLLOWUP = True
ENABLE_CONVERSATIONAL_THREADS = os.getenv(
    "ENABLE_CONVERSATIONAL_THREADS", "true"
).lower() in ("1", "true", "yes", "on")
SLACK_API_TIMEOUT_SEC = 10
HANDLER_TIMEOUT_SEC = int(os.getenv("HANDLER_TIMEOUT_SEC", "22"))

BOT_ACTIVE_THREADS: set[str] = set()


def _require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


bot_token = _require_env("SLACK_BOT_TOKEN")
app_token = _require_env("SLACK_APP_TOKEN")

slack_client = WebClient(token=bot_token, timeout=SLACK_API_TIMEOUT_SEC)
app = App(token=bot_token, client=slack_client)

PROCESSED_EVENTS = OrderedDict()
MAX_PROCESSED_EVENTS = 500


def mark_bot_thread(thread_ts: str) -> None:
    if thread_ts:
        BOT_ACTIVE_THREADS.add(thread_ts)


def should_handle_thread_followup(thread_ts: str) -> bool:
    if ENABLE_CONVERSATIONAL_THREADS:
        return True
    return has_active_support_thread(thread_ts) or thread_ts in BOT_ACTIVE_THREADS


def normalize_user_text(text: str) -> str:
    cleaned = clean_mention_text(text)
    if cleaned.strip():
        return cleaned
    return "hello"


def is_duplicate_event(event_id: str | None) -> bool:
    return bool(event_id and event_id in PROCESSED_EVENTS)


def mark_event_processed(event_id: str | None) -> None:
    if not event_id:
        return
    PROCESSED_EVENTS[event_id] = time.time()
    while len(PROCESSED_EVENTS) > MAX_PROCESSED_EVENTS:
        PROCESSED_EVENTS.popitem(last=False)


def safe_add_eyes(client, channel: str, ts: str, logger) -> bool:
    if not ENABLE_REACTIONS:
        return False
    try:
        run_with_timeout(
            lambda: client.reactions_add(channel=channel, timestamp=ts, name="eyes"),
            timeout_sec=SLACK_API_TIMEOUT_SEC,
        )
        logger.info("REACTION_ADDED=eyes")
        return True
    except Exception:
        logger.exception("Failed to add eyes reaction")
        return False


def safe_remove_eyes(client, channel: str, ts: str, logger) -> None:
    if not ENABLE_REACTIONS:
        return
    try:
        run_with_timeout(
            lambda: client.reactions_remove(channel=channel, timestamp=ts, name="eyes"),
            timeout_sec=SLACK_API_TIMEOUT_SEC,
        )
        logger.info("REACTION_REMOVED=eyes")
    except Exception:
        logger.exception("Failed to remove eyes reaction")


def safe_post_message(client, channel: str, thread_ts: str, text: str, logger) -> bool:
    try:
        run_with_timeout(
            lambda: client.chat_postMessage(
                channel=channel,
                thread_ts=thread_ts,
                text=finalize_reply(text),
            ),
            timeout_sec=SLACK_API_TIMEOUT_SEC,
        )
        logger.info("POSTED_RESPONSE thread_ts=%s", thread_ts)
        mark_bot_thread(thread_ts)
        return True
    except Exception:
        logger.exception("chat_postMessage failed channel=%s thread_ts=%s", channel, thread_ts)
        return False


def llm_response_or_fallback(text: str, thread_ts: str, logger) -> str:
    if not ENABLE_LLM:
        logger.info("LLM_SKIPPED reason=disabled")
        return always_reply_fallback()

    context_hint = get_context_hint_for_llm(thread_ts)

    try:
        logger.info("HANDLED_BY=llm text=%s context=%s", text[:200], bool(context_hint))
        llm_timeout = int(os.getenv("LLM_TIMEOUT_SEC", "18"))
        response = run_llm_with_timeout(
            lambda: chat(text, thread_context=context_hint),
            timeout_sec=llm_timeout,
        )

        if response == LLM_TIMEOUT_FALLBACK:
            logger.error("LLM_TIMEOUT after %ss", llm_timeout)
            return response

        if not response or not response.strip():
            logger.error("LLM_EMPTY_RESPONSE")
            return always_reply_fallback()

        logger.info("LLM_OK chars=%s", len(response))
        return response.strip()

    except Exception:
        logger.exception("LLM_EXCEPTION")
        return always_reply_fallback()


def _reply(thread_ts: str, intent: str, response: str) -> str:
    record_thread_intent(thread_ts, intent)
    return response


def resolve_response(thread_ts: str, text: str, logger) -> str:
    support_response = handle_support(thread_ts, text)
    if support_response:
        logger.info("HANDLED_BY=support_engine")
        flow = get_active_flow(thread_ts) or "taskgroup"
        return _reply(thread_ts, flow, support_response)

    contextual = resolve_contextual_followup(thread_ts, text)
    if contextual:
        logger.info("HANDLED_BY=thread_context")
        return _reply(thread_ts, "submission_recipients", contextual)

    result = dispatch(text)
    logger.info("HANDLED_BY=%s reason=%s", result.intent, result.reason)
    intent = result.intent

    if result.intent == "taskgroup":
        taskgroup_response = handle_taskgroup(thread_ts, text)
        if taskgroup_response:
            return _reply(thread_ts, intent, taskgroup_response)

    if result.intent == "api_error":
        started = handle_support(thread_ts, text, intent="api_error")
        return _reply(thread_ts, intent, started or api_error_response())

    if result.intent == "validation_gap":
        started = handle_support(thread_ts, text, intent="validation_gap")
        return _reply(thread_ts, intent, started or validation_gap_response())

    static_map = {
        "tiny_timing": tiny_timing_response,
        "zip_review": zip_review_response,
        "task_idea_approval": task_idea_approval_response,
        "out_of_scope": out_of_scope_response,
        "stb_command_help": stb_command_help_response,
        "submission_help": submission_help_response,
        "submission_recipients": submission_recipients_response,
        "submission_aftercare": submission_aftercare_response,
        "team_contacts": team_contacts_response,
        "troubleshooting_help": troubleshooting_help_response,
        "greeting": greeting_response,
    }

    if intent in static_map:
        return _reply(thread_ts, intent, static_map[intent]())

    if intent in RESOURCE_LOOKUP_INTENTS:
        resource_answer = lookup_resources(text, intent=intent)
        if resource_answer:
            logger.info("HANDLED_BY=resources intent=%s", intent)
            return _reply(thread_ts, intent, resource_answer)

    if intent == "task_quality":
        return _reply(thread_ts, intent, task_quality_response())

    if intent == "project_question":
        logger.info("HANDLED_BY=resources_fallback intent=project_question")
        return _reply(thread_ts, intent, terminal_bench_overview_response())

    logger.info("HANDLED_BY=llm_fallback routed_intent=%s", intent)
    return _reply(thread_ts, "llm", llm_response_or_fallback(text, thread_ts, logger))


def deliver_response(client, channel: str, thread_ts: str, text: str, logger) -> None:
    response = bot_error_response()
    try:
        response = resolve_response(thread_ts, text, logger)
    except Exception:
        logger.exception("resolve_response failed")
        response = bot_error_response()

    if not (response or "").strip():
        logger.error("EMPTY_RESPONSE_AFTER_RESOLVE")
        response = bot_error_response()

    if not safe_post_message(client, channel, thread_ts, response, logger):
        logger.error("PRIMARY_POST_FAILED")
        safe_post_message(client, channel, thread_ts, bot_error_response(), logger)


def run_with_eyes(
    client,
    channel: str,
    ts: str,
    thread_ts: str,
    text: str,
    logger,
    *,
    event_kind: str,
) -> None:
    logger.info(
        "HANDLER_START kind=%s channel=%s ts=%s thread_ts=%s text=%s",
        event_kind,
        channel,
        ts,
        thread_ts,
        text[:300],
    )
    try:
        safe_add_eyes(client, channel, ts, logger)
        run_with_timeout(
            lambda: deliver_response(client, channel, thread_ts, text, logger),
            timeout_sec=HANDLER_TIMEOUT_SEC,
        )
        logger.info("HANDLER_DONE kind=%s thread_ts=%s", event_kind, thread_ts)
    except Exception:
        logger.exception("HANDLER_TIMEOUT_OR_ERROR kind=%s thread_ts=%s", event_kind, thread_ts)
        safe_post_message(client, channel, thread_ts, bot_error_response(), logger)
    finally:
        safe_remove_eyes(client, channel, ts, logger)


@app.event("app_mention")
def handle_app_mention(event, body, say, client, logger):
    del say

    channel = None
    ts = None

    try:
        if event.get("bot_id") or event.get("subtype") == "bot_message":
            return

        event_id = (body or {}).get("event_id")
        if is_duplicate_event(event_id):
            logger.info("SKIP_DUPLICATE event_id=%s kind=app_mention", event_id)
            return

        channel = event["channel"]
        ts = event["ts"]
        thread_ts = event.get("thread_ts") or ts
        text = normalize_user_text(event.get("text", ""))

        logger.info(
            "EVENT_RECEIVED kind=app_mention event_id=%s thread_ts=%s channel=%s",
            event_id,
            thread_ts,
            channel,
        )

        run_with_eyes(
            client, channel, ts, thread_ts, text, logger, event_kind="app_mention"
        )
        mark_event_processed(event_id)

    except Exception:
        logger.exception("app_mention outer error")
        if channel and ts:
            safe_post_message(
                client,
                channel,
                event.get("thread_ts") or ts,
                bot_error_response(),
                logger,
            )
            safe_remove_eyes(client, channel, ts, logger)


@app.event("message")
def handle_thread_message(event, body, say, client, logger):
    del say

    if not (ENABLE_THREAD_MESSAGE_HANDLER or ENABLE_SUPPORT_THREAD_FOLLOWUP):
        return

    if event.get("bot_id") or event.get("subtype") == "bot_message":
        return

    thread_ts = event.get("thread_ts")
    if not thread_ts:
        return

    if not should_handle_thread_followup(thread_ts):
        logger.debug("THREAD_SKIP_NO_CONTEXT thread_ts=%s", thread_ts)
        return

    raw_text = event.get("text", "") or ""
    if "<@" in raw_text:
        logger.info("THREAD_SKIP_HAS_MENTION thread_ts=%s (app_mention will handle)", thread_ts)
        return

    channel = None
    ts = None

    try:
        event_id = (body or {}).get("event_id")
        if is_duplicate_event(event_id):
            logger.info("SKIP_DUPLICATE event_id=%s kind=thread_message", event_id)
            return

        channel = event["channel"]
        ts = event["ts"]
        text = normalize_user_text(raw_text)

        logger.info(
            "EVENT_RECEIVED kind=thread_message event_id=%s thread_ts=%s",
            event_id,
            thread_ts,
        )

        run_with_eyes(
            client,
            channel,
            ts,
            thread_ts,
            text,
            logger,
            event_kind="thread_message",
        )
        mark_event_processed(event_id)

    except Exception:
        logger.exception("thread_message outer error")
        if channel and ts:
            safe_post_message(client, channel, thread_ts, bot_error_response(), logger)
            safe_remove_eyes(client, channel, ts, logger)


if __name__ == "__main__":
    llm_status = "on" if ENABLE_LLM else "off"
    print(f"Starting T-Bench bot runtime v16 (resources first, LLM+web search)", flush=True)
    print(f"Logging to {LOG_FILE}", flush=True)
    log.info("startup llm=%s thread_messages=%s", llm_status, ENABLE_THREAD_MESSAGE_HANDLER)

    auth = app.client.auth_test()
    print(
        f"Slack auth_test OK: team={auth.get('team')} user={auth.get('user')} "
        f"bot_id={auth.get('bot_id')}",
        flush=True,
    )
    log.info("auth_test ok team=%s user=%s", auth.get("team"), auth.get("user"))

    SocketModeHandler(app, app_token).start()
