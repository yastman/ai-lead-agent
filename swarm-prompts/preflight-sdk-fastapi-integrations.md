## SECRETARY PROMPT PAYLOAD

Task kind: preflight-advisory

Worker type: dependency-verify

OpenCode model: ollama-cloud/deepseek-v4-pro

You are a read-only preflight worker for the FastAPI MVP migration. Do not edit files. Do not implement code. Do not launch other workers.

WORKER_NAME: sdk-fastapi-integrations
REPORT_FILE: logs/PREFLIGHT.sdk-fastapi-integrations.md

Context:

- Repository: /home/user/projects/mvp_for_goal_team
- Accepted plan: logs/SWARM_PLAN.fastapi-mvp.md
- Goal: confirm current SDK/API usage details before implementation workers build Python/FastAPI lead-processing MVP.
- The target app is FastAPI backend + existing React form. Remove amoCRM. Integrations: OpenAI summary, Google Sheets append, Telegram sendMessage.

Required Superpowers:

- none. Rationale: this is a read-only SDK/docs/runtime advisory gate.

Forbidden Superpowers:

- superpowers:test-driven-development
- superpowers:executing-plans

Indexed-tool contract:

- Resolve indexed project with Code Indexer: projects(action="list", query="mvp_for_goal_team").
- Use search_code(project="<project>", mode="cascade", compact=true) for broad repo discovery.
- Use compact find_references/find_callers/find_callees only if needed.
- Use CodeGraph exact source companion if available for exact symbol/source checks.
- Use rg/find only for exact bytes, unindexed files, generated files, or outside-index paths.
- If indexed results look stale, check codeindexer jobs and codeindexer doctor; use doctor --fix or report uncertainty.

Preflight questions to answer:

- Recommended package/API shape for FastAPI app factory, routes, and TestClient tests.
- Recommended Pydantic v2 settings/model patterns for this small app.
- OpenAI Python client or HTTP API shape for Responses API summary with fallback if no key.
- Google Sheets Python client shape for appending rows with service account.
- Telegram Bot API sendMessage call shape and error handling.
- Any plan changes required before implementation workers launch.

Expected artifacts:

- Write a compact Markdown advisory to logs/PREFLIGHT.sdk-fastapi-integrations.md.
- Include exactly these control fields near the top:
  - gate_result: pass | change_required | blocked
  - plan_revision_required: true | false
  - blocked_workers: [...]
  - next_skill: swarm-launch | swarm-plan | ask_user
- Include findings, recommended dependencies, focused implementation notes, and evidence_commands.

Recommended route fields:

- If no plan revision is needed: gate_result: pass, plan_revision_required: false, blocked_workers: [], next_skill: swarm-launch.
- If package/API facts require changing the plan: gate_result: change_required, plan_revision_required: true, next_skill: swarm-plan.
- If credentials or external access are the only missing pieces, do not block; demo mode/fake tests are accepted.

Confidence policy:

- Use pass only when implementation workers can proceed with fake adapters/demo mode and docs-backed package choices.
- Use change_required if the current plan's package/API choices are wrong.
- Use blocked only if implementation cannot proceed without a user decision.

Finish Report Must Include:

- findings
- evidence_commands
- gate_result
- plan_revision_required
- blocked_workers
- next_skill

Wake-up block:
After writing the report, execute exactly:

```bash
WORKER_NAME="sdk-fastapi-integrations"
REPORT_FILE="logs/PREFLIGHT.sdk-fastapi-integrations.md"
ORCH_TARGET="{{ORCH_TARGET}}"
tmux send-keys -t "$ORCH_TARGET" -l "[DONE] $WORKER_NAME $REPORT_FILE"
sleep 0.25
tmux send-keys -t "$ORCH_TARGET" C-m
```

Do not print or summarize the wake-up commands as final text.
