## SECRETARY PROMPT PAYLOAD

Task kind: implementation-intake

Worker type: research

OpenCode model: ollama-cloud/deepseek-v4-pro

MARKDOWN_ONLY_INTAKE

You are a secretary-pro intake worker. Produce a compact Markdown brief for Codex control-plane routing. Do not implement code. Do not edit files. Do not launch other workers.

Repository: /home/user/projects/mvp_for_goal_team

User goal:
Prepare implementation handoff for converting the current project into the test-assignment MVP:

- backend should be Python/FastAPI monolith;
- keep the existing React form as UI client;
- remove amoCRM;
- keep abandoned/draft lead capture;
- implement Google Sheets table write and Telegram bot notification;
- use TDD;
- use the local files `Тестове завдання AI.md`, `lead_processing_mvp_summary_tz.md`, and `task.md` as source material.

Known accepted direction:

- FastAPI backend + existing React form.
- amoCRM fully removed from tracked code and docs.
- Google Sheets is the table/Excel target.
- Telegram notifications for both submitted and draft/abandoned leads.
- AI summary uses real OpenAI when configured and deterministic fallback in demo mode.
- No DB for MVP; Google Sheets is persistence.
- TDD required before production implementation.

Required Search Contract:

- Use Code Indexer first for broad/semantic discovery: projects(action="list", query="mvp_for_goal_team"), then search_code(project="<project>", mode="cascade", compact=true).
- Use compact find_references/find_callers/find_callees when needed.
- Use CodeGraph companion only for exact symbol bodies or quick impact if available.
- Use rg/find only for exact-byte checks, unindexed files, generated files, or outside-index paths.
- If indexed results look stale, check jobs/doctor and report uncertainty instead of guessing.

Expected artifacts:

- One compact Markdown intake report under 40 lines.
- Include confidence, task_kind, summary, top_facts, duplicate_scan, recommended_order, parallel_candidates, blockers_or_needs_user, risks, focused_checks, evidence_commands.
- Because user requested implementation via swarm, include `next_skill: swarm-plan`.

Recommended route fields:

- recommended_route: swarm-plan
- next_skill: swarm-plan
- handoff_reason: implementation requires decomposition, file reservations, TDD waves, and worker launch planning.

Confidence policy:

- Use high only if repo state and source files are consistent enough for planning.
- Use medium if there are uncertainties but no user decision is needed.
- Use low if architecture or required integrations are contradictory.

Wake-up block:
After writing the report to `logs/INTAKE.fastapi-mvp.md`, execute exactly:

```bash
WORKER_NAME="intake-fastapi-mvp"
REPORT_FILE="logs/INTAKE.fastapi-mvp.md"
ORCH_TARGET="{{ORCH_TARGET}}"
tmux send-keys -t "$ORCH_TARGET" -l "[DONE] $WORKER_NAME $REPORT_FILE"
sleep 0.25
tmux send-keys -t "$ORCH_TARGET" C-m
```

Do not print or summarize the wake-up commands as final text.
