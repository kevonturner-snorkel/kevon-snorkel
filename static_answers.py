def out_of_scope_response() -> str:
    return (
        "I’m focused on Terminal Bench 3.0 support, so I can’t help much with that here.\n\n"
        "If you have a T-Bench task, CLI, validation, or submission question, send it over."
    )


def zip_review_response() -> str:
    return (
        "I can help with guidance, but I can’t fully evaluate task ZIPs, Slack files, or validation packages here.\n\n"
        "For Terminal Bench 3.0, send the completed ZIP, validation evidence, and relevant notes to "
        "Kevon and Alejandro via Slack.\n\n"
        "If you paste the key details, I can help tighten the message before you send it."
    )


def task_idea_approval_response() -> str:
    return (
        "Before building the full task, send your task idea and completed rubrics to Kevon and Alejandro "
        "via Slack and wait for approval.\n\n"
        "Include:\n\n"
        "1. Task goal\n"
        "2. Why it is difficult\n"
        "3. Expected validation approach\n"
        "4. Key risks or dependencies"
    )


def validation_gap_response() -> str:
    return (
        "That means the verifier is not separating the intended failure from the fix yet.\n\n"
        "I’d recalibrate in this order:\n\n"
        "1. Confirm the buggy version fails for the exact behavior your task is meant to test.\n"
        "2. Add or tighten a test that targets that failure directly.\n"
        "3. Run buggy vs. fixed locally several times to check stability.\n"
        "4. Avoid thresholds based only on tiny timing differences; use a stronger behavioral signal if possible.\n\n"
        "Once buggy consistently fails and fixed consistently passes, package the ZIP with validation "
        "evidence for Kevon/Alejandro."
    )


def tiny_timing_response() -> str:
    return (
        "You’re right to recalibrate. Runtimes around a few milliseconds are usually too noisy for a "
        "reliable scalability signal.\n\n"
        "I’d adjust in this order:\n\n"
        "1. Increase workload until single-thread runtime is long enough to measure reliably.\n"
        "2. Prevent dead-code elimination, but avoid relying only on `volatile` if it distorts the real workload.\n"
        "3. Report median or p95 across repeated runs, not one timing.\n"
        "4. Prefer a correctness-backed performance signal over a tiny threshold.\n\n"
        "The key is making the buggy and fixed versions separate consistently on the target environment."
    )


def task_quality_response() -> str:
    return (
        "A strong TB3 task usually has:\n\n"
        "1. A clear, realistic goal with measurable success.\n"
        "2. Multiple interacting constraints so shallow shortcuts fail.\n"
        "3. Verifiers that separate buggy from fixed behavior reliably.\n"
        "4. Validation evidence from oracle, nop, and agent paths.\n"
        "5. Rubrics aligned to what you actually test.\n\n"
        "Send your task idea and completed rubrics to Kevon and Alejandro before full build."
    )


def terminal_bench_overview_response() -> str:
    return (
        "Terminal Bench 3.0 (T-Bench 3.0) is Snorkel’s EC workflow for creating, validating, and "
        "submitting Terminal-Bench tasks.\n\n"
        "1. Propose task ideas and rubrics for approval.\n"
        "2. Build tasks and validate locally with Harbor/stb.\n"
        "3. Submit completed ZIPs and validation evidence to Kevon and Alejandro.\n\n"
        "Share a specific step, command, or error if you want targeted help."
    )


def private_reference_response() -> str:
    return (
        "I can’t share or recreate private reference task ideas or rubric examples.\n\n"
        "I can explain generic TB3 task quality, help with your own idea directionally, or help with "
        "troubleshooting and validation."
    )


def llm_error_response() -> str:
    return (
        "I’m having trouble reaching the model right now.\n\n"
        "For T-Bench help, please share:\n\n"
        "1. What you’re trying to do\n"
        "2. The exact command or file involved\n"
        "3. The error or validation result"
    )


def llm_disabled_response() -> str:
    return (
        "I received your message. LLM answers are temporarily disabled while we stabilize routing.\n\n"
        "I can still help with TaskGroup errors, verifier calibration, timing signals, task-quality "
        "guidance, and submission routing. Paste the exact command and error if you’re stuck."
    )


def always_reply_fallback() -> str:
    return (
        "I’m here for Terminal Bench 3.0 support.\n\n"
        "Share what you’re trying to do, the exact command or file, and any error or validation result — "
        "I’ll help you narrow it down."
    )


def bot_error_response() -> str:
    return (
        "I hit a bot-side error while processing that, but I’m still here.\n\n"
        "Please send:\n\n"
        "1. What you’re trying to do\n"
        "2. The exact command or file involved\n"
        "3. The error message or validation result"
    )


def greeting_response() -> str:
    return (
        "Hi — I’m the T-Bench 3.0 support bot.\n\n"
        "I can help with TaskGroup errors, verifier calibration, Harbor/stb commands, task quality, "
        "and submission routing. Paste your command and error for the fastest help."
    )


def team_contacts_response() -> str:
    return (
        "**Kevon** and **Alejandro** are the Terminal Bench 3.0 reviewers for this program.\n\n"
        "Send them completed task ZIPs, validation evidence, and short notes on Slack. "
        "I can help with troubleshooting and packaging guidance; they handle approval and final review."
    )


def submission_aftercare_response() -> str:
    return (
        "After you submit a completed task package to Kevon and Alejandro:\n\n"
        "1. They review completeness (prompt, environment, verifier, rubric, evidence).\n"
        "2. They check alignment with T-Bench 3.0 quality standards.\n"
        "3. You get approval or specific revision requests.\n"
        "4. Approved work moves toward benchmark integration.\n\n"
        "If you have not submitted yet, finish oracle/nop/agent validation and send the ZIP plus evidence."
    )


def submission_recipients_response() -> str:
    return (
        "Send completed task packages to **Kevon and Alejandro** on Slack.\n\n"
        "Include:\n\n"
        "1. Completed ZIP\n"
        "2. Validation evidence (oracle, nop, agent as required)\n"
        "3. Short notes on anything non-obvious\n\n"
        "I can help you tighten the message before you send it."
    )


def submission_help_response() -> str:
    return (
        "To submit a completed task for Terminal Bench 3.0:\n\n"
        "1. Finish local validation (oracle, nop, and agent paths as required).\n"
        "2. Package the completed ZIP plus validation evidence and notes.\n"
        "3. Send the ZIP, evidence, and context to Kevon and Alejandro via Slack.\n\n"
        "If you paste your task path and what you’ve validated so far, I can help tighten the message."
    )


def troubleshooting_help_response() -> str:
    return (
        "Happy to help troubleshoot. Start with:\n\n"
        "1. The exact `stb` or Harbor command you ran.\n"
        "2. The full error block (redact keys).\n"
        "3. Whether oracle and nop pass on the same task path.\n\n"
        "For TaskGroup wrapper errors, mention the bot with the full error and task path."
    )


def stb_command_help_response() -> str:
    return (
        "Useful `stb` commands to try next:\n\n"
        "1. `stb login` — refresh your session.\n"
        "2. `stb keys refresh` — refresh credentials (do not paste raw keys).\n"
        "3. `stb harbor run -p <task-path> -a oracle` — task/solution check.\n"
        "4. `stb harbor run -p <task-path> -a nop` — environment baseline.\n\n"
        "Paste the command you ran and the exact error if one of these fails."
    )


def api_error_response() -> str:
    return (
        "An API error usually points to credentials, model routing, or service availability.\n\n"
        "Try this order:\n\n"
        "1. Run `stb login` if your session may have expired.\n"
        "2. Run `stb keys refresh` (do not paste raw keys).\n"
        "3. Run `stb keys show` to confirm keys are present.\n"
        "4. Retry the exact failing `stb harbor run` command and paste the full error if it still fails."
    )


def api_error_command_followup_response(failing_command: str) -> str:
    return (
        "In this API-error thread, run these in order:\n\n"
        "1. `stb keys refresh`\n"
        "2. `stb keys show`\n"
        f"3. Retry the exact failing command: `{failing_command}`\n\n"
        "Please do not paste raw key values."
    )
