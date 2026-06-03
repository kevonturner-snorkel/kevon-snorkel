# Troubleshooting: unhandled errors in a TaskGroup

This is usually a wrapper/surface error, not the root cause.

Triage order:
1. Ask the EC to run oracle:
   `stb harbor run -p tasks/<task-name> -a oracle`
2. Ask the EC to run nop:
   `stb harbor run -p tasks/<task-name> -a nop`
3. If both pass, the task and Docker environment are likely healthy.
4. Then check credentials:
   `stb keys refresh`
5. Then run the model directly without the custom agent alias:
   `stb harbor run -m @anthropic/claude-opus-4-6 -p tasks/<task-name>`
6. If direct model run still fails with TaskGroup, escalate as agent/model initialization issue.
7. If oracle fails, ask for oracle logs and inspect task setup, solution path, verifier, and environment.
8. If nop fails, ask for nop logs and Docker health.

Escalation packet:
- task path
- full command
- full error output
- oracle result
- nop result
- `stb keys refresh` result
- Docker health summary
- model name

Do not ask ECs to paste raw API keys in Slack.
