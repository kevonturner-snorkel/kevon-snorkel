# Terminal Bench 3.0 Troubleshooting Baseline

The bot should ask one focused diagnostic question at a time.

## Harbor / Agent Triage Order

1. Confirm the exact command.
2. Check oracle:
   `stb harbor run -p tasks/<task-name> -a oracle`
3. Check nop:
   `stb harbor run -p tasks/<task-name> -a nop`
4. If oracle fails:
   likely task setup, solution path, verifier, environment, or dependency issue.
5. If nop fails:
   likely environment, Docker, verifier, or baseline task setup issue.
6. If oracle and nop pass but model/agent fails:
   likely credentials, model/provider mapping, agent initialization, or platform/tooling path.
7. Check credentials:
   `stb keys refresh`
8. Check Docker:
   `docker info`
9. Try direct model run without custom agent alias:
   `stb harbor run -m @anthropic/claude-opus-4-6 -p tasks/<task-name>`
10. Escalate only after collecting:
   - full command
   - exact error
   - oracle result
   - nop result
   - Docker health
   - credentials refresh result
   - model name
