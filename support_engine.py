import re
import time
from dataclasses import dataclass, field
from typing import Dict, Optional

from static_answers import (
    api_error_command_followup_response,
    api_error_response,
    validation_gap_response,
)


@dataclass
class ThreadState:
    thread_ts: str
    flow: str
    stage: str = "open"
    task_path: str = "tasks/<task-name>"
    model: str = "@anthropic/claude-opus-4-6"
    failing_command: str = "stb harbor run -p <task-path> -a terminus -m <model>"
    facts: Dict[str, str] = field(default_factory=dict)
    updated_at: float = field(default_factory=time.time)


THREAD_STATES: Dict[str, ThreadState] = {}


def clean_mention_text(text: str) -> str:
    text = text or ""
    text = re.sub(r"<@[A-Z0-9_]+>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def has_active_support_thread(thread_ts: str) -> bool:
    return thread_ts in THREAD_STATES


def get_active_flow(thread_ts: str) -> Optional[str]:
    state = THREAD_STATES.get(thread_ts)
    return state.flow if state else None


def is_taskgroup_message(text: str) -> bool:
    lowered = (text or "").lower()
    return (
        "taskgroup" in lowered
        or "task group" in lowered
        or "sub-exception" in lowered
        or "1 sub-exception" in lowered
    )


def is_api_error_message(text: str) -> bool:
    lowered = (text or "").lower()
    return any(
        phrase in lowered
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
    )


def is_api_command_followup(text: str) -> bool:
    lowered = (text or "").lower()
    return (
        "what command" in lowered
        or "which command" in lowered
        or "stb command" in lowered
        or "what stb" in lowered
    )


def extract_task_path(text: str) -> str:
    match = re.search(r"(?:-p|--path)\s+([^\s]+)", text or "")
    return match.group(1) if match else "tasks/<task-name>"


def extract_model(text: str) -> str:
    match = re.search(r"(?:-m|--model)\s+([^\s]+)", text or "")
    return match.group(1) if match else "@anthropic/claude-opus-4-6"


def extract_harbor_command(text: str) -> str:
    match = re.search(r"(stb harbor run[^\n`]+)", text or "", flags=re.IGNORECASE)
    if match:
        return match.group(1).strip().rstrip(".")
    return f"stb harbor run -p {extract_task_path(text)} -a terminus -m {extract_model(text)}"


def parse_taskgroup_followup(text: str) -> Dict[str, str]:
    lowered = (text or "").lower()
    facts = {}

    if "oracle" in lowered:
        if any(
            phrase in lowered
            for phrase in [
                "reward = 1.0",
                "reward=1.0",
                "working perfectly",
                "oracle works",
                "oracle: working",
                "oracle passed",
                "oracle pass",
            ]
        ):
            facts["oracle"] = "pass"
        elif any(
            phrase in lowered
            for phrase in ["oracle failed", "oracle fail", "oracle error"]
        ):
            facts["oracle"] = "fail"

    if "nop" in lowered:
        if any(
            phrase in lowered
            for phrase in [
                "ran fine",
                "nop works",
                "nop passed",
                "nop pass",
                "nop: ran fine",
            ]
        ):
            facts["nop"] = "pass"
        elif any(
            phrase in lowered
            for phrase in ["nop failed", "nop fail", "nop error"]
        ):
            facts["nop"] = "fail"

    if "maximum refresh limit" in lowered:
        facts["credentials"] = "refresh_limit"

    if "not authorized" in lowered or "missing credentials" in lowered:
        facts["credentials"] = "missing_or_unauthorized"

    if "stb keys refresh" in lowered and any(
        phrase in lowered for phrase in ["worked", "success", "ok", "fine"]
    ):
        facts["keys_refresh"] = "pass"

    return facts


def start_taskgroup_flow(thread_ts: str, text: str) -> str:
    task_path = extract_task_path(text)
    model = extract_model(text)

    THREAD_STATES[thread_ts] = ThreadState(
        thread_ts=thread_ts,
        flow="taskgroup_error",
        stage="awaiting_oracle_nop",
        task_path=task_path,
        model=model,
        facts={"original_error": text},
    )

    return (
        "Sorry you’re hitting that. This looks like a wrapper error, not the root cause.\n\n"
        "Please run these two checks and reply with the results:\n\n"
        f"1. `stb harbor run -p {task_path} -a oracle`\n"
        f"2. `stb harbor run -p {task_path} -a nop`\n\n"
        "That tells us whether the task/Docker environment is healthy or whether the "
        "failure is isolated to the Terminus agent/model path."
    )


def continue_taskgroup_flow(state: ThreadState, text: str) -> Optional[str]:
    state.facts.update(parse_taskgroup_followup(text))
    state.updated_at = time.time()

    oracle = state.facts.get("oracle")
    nop = state.facts.get("nop")

    if state.stage == "awaiting_oracle_nop":
        if oracle == "pass" and nop == "pass":
            state.stage = "awaiting_credentials_direct_model"
            return (
                "Thanks — that’s helpful. Since oracle and nop both pass, the task and Docker "
                "environment look healthy.\n\n"
                "Next, please run these two checks:\n\n"
                "1. `stb keys refresh`\n"
                f"2. `stb harbor run -m {state.model} -p {state.task_path}`\n\n"
                "Reply with the exact output. Please redact any key values if they appear."
            )

        if oracle == "fail":
            state.stage = "awaiting_oracle_error"
            return (
                "Since oracle is failing, this is likely a task, solution, verifier, or "
                "environment issue rather than a Terminus-agent issue.\n\n"
                "Please paste the first error block from:\n\n"
                f"1. `stb harbor run -p {state.task_path} -a oracle`"
            )

        if nop == "fail":
            state.stage = "awaiting_nop_error"
            return (
                "Since nop is failing, this may be an environment, Docker, or verifier "
                "baseline issue.\n\n"
                "Please paste the first error block from:\n\n"
                f"1. `stb harbor run -p {state.task_path} -a nop`"
            )

        return (
            "I still need the oracle and nop results before we can isolate this.\n\n"
            f"1. `stb harbor run -p {state.task_path} -a oracle`\n"
            f"2. `stb harbor run -p {state.task_path} -a nop`"
        )

    if state.stage == "awaiting_credentials_direct_model":
        credentials = state.facts.get("credentials")

        if credentials == "refresh_limit":
            state.stage = "escalate_credentials"
            return (
                "That’s a credential limit issue, so it needs ops/admin help.\n\n"
                "Please send Kevon/Alejandro:\n\n"
                "1. Your platform email\n"
                "2. The exact `stb keys refresh` error\n"
                "3. Whether this is blocking active work\n\n"
                "Please do not paste raw API key values."
            )

        if credentials == "missing_or_unauthorized":
            return (
                "This looks credential-related.\n\n"
                "Please run:\n\n"
                "1. `stb login`\n"
                "2. `stb keys refresh`\n\n"
                "Then retry the model command and share the exact error if it still fails."
            )

        if is_taskgroup_message(text):
            state.stage = "escalate_agent_model_path"
            return (
                "Thanks — since oracle and nop passed, and the direct model run still hits "
                "TaskGroup, this looks isolated to agent/model initialization.\n\n"
                "Please escalate with:\n\n"
                f"1. Task path: `{state.task_path}`\n"
                f"2. Model: `{state.model}`\n"
                "3. Oracle result\n"
                "4. Nop result\n"
                "5. `stb keys refresh` result\n"
                "6. Full failing command and error"
            )

        return (
            "Please share the output from both checks:\n\n"
            "1. `stb keys refresh`\n"
            f"2. `stb harbor run -m {state.model} -p {state.task_path}`\n\n"
            "Please redact any key values if they appear."
        )

    return None


def start_api_error_flow(thread_ts: str, text: str) -> str:
    failing_command = extract_harbor_command(text)
    THREAD_STATES[thread_ts] = ThreadState(
        thread_ts=thread_ts,
        flow="api_error",
        stage="awaiting_retry",
        failing_command=failing_command,
        task_path=extract_task_path(text),
        model=extract_model(text),
        facts={"original_error": text},
    )
    return api_error_response()


def continue_api_error_flow(state: ThreadState, text: str) -> Optional[str]:
    state.updated_at = time.time()

    if is_api_command_followup(text):
        return api_error_command_followup_response(state.failing_command)

    if "keys refresh" in text.lower() or "keys show" in text.lower():
        return (
            "Thanks — share the output from `stb keys refresh` and `stb keys show` "
            "(redact key values), then retry:\n\n"
            f"1. `{state.failing_command}`"
        )

    return api_error_command_followup_response(state.failing_command)


def start_validation_gap_flow(thread_ts: str) -> str:
    THREAD_STATES[thread_ts] = ThreadState(
        thread_ts=thread_ts,
        flow="validation_gap",
        stage="open",
    )
    return validation_gap_response()


def continue_validation_gap_flow(state: ThreadState, text: str) -> Optional[str]:
    state.updated_at = time.time()
    if any(word in text.lower() for word in ["buggy", "fixed", "verifier", "threshold", "checker"]):
        return validation_gap_response()
    return None


def handle_support(thread_ts: str, text: str, intent: Optional[str] = None) -> Optional[str]:
    state = THREAD_STATES.get(thread_ts)
    if state:
        if state.flow == "taskgroup_error":
            return continue_taskgroup_flow(state, text)
        if state.flow == "api_error":
            return continue_api_error_flow(state, text)
        if state.flow == "validation_gap":
            return continue_validation_gap_flow(state, text)

    if is_taskgroup_message(text) or intent == "taskgroup":
        return start_taskgroup_flow(thread_ts, text)

    if is_api_error_message(text) or intent == "api_error":
        return start_api_error_flow(thread_ts, text)

    if intent == "validation_gap":
        return start_validation_gap_flow(thread_ts)

    return None


# Backwards-compatible aliases for tests and main imports.
def handle_taskgroup(thread_ts: str, text: str) -> Optional[str]:
    state = THREAD_STATES.get(thread_ts)
    if state and state.flow == "taskgroup_error":
        return continue_taskgroup_flow(state, text)
    if is_taskgroup_message(text):
        return start_taskgroup_flow(thread_ts, text)
    return None


def has_active_taskgroup_thread(thread_ts: str) -> bool:
    state = THREAD_STATES.get(thread_ts)
    return bool(state and state.flow == "taskgroup_error")
