# AGENTS.md — Unstuck

Project: Unstuck. FastAPI backend, Next.js frontend, SQLite, Sarvam APIs.
Deadline: submit by 29 Dec 2026, 8 PM IST.

## Scope
- Build only the current milestone. P0 before P1. No new features without asking.
- No agent frameworks, queues, vector databases or auth system.

## Code
- All Sarvam calls go through backend/app/sarvam/. All side effects go through tools/.
- Every tool has a mock with the same interface, selected by DEMO_MODE=true.
- Typed inputs and outputs (Pydantic). Set timeouts and handle 429 and 503.
- Check current Sarvam docs (docs.sarvam.ai/llms.txt) before writing an API call. Do not guess parameters.

## Safety
- Never commit .env, tokens or real personal data. The repo is public.
- Do not add an email send function.

## Workflow
- One small task at a time. Run tests before saying it works.
- Show real command output. Do not claim success without it.
- Commit after each working step, with a clear message.
