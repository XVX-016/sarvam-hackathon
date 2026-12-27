# Contributing to Unstuck

Start with the [local setup](README.md#run-locally). Use synthetic data and leave Google in demo mode. Keep provider credentials out of automated tests.

## Before opening a change

1. Fetch upstream main and check the working tree. Preserve other contributors' edits.
2. Reproduce the problem and add a focused regression test. For new tools, document the trigger, approval rule, receipt and failure behavior.
3. From `backend/`, run `python -m unittest tests.test_workflow tests.test_workflow_safety tests.test_ownership -v`.
4. From `frontend/`, run `npm ci` and `npm run build`. Follow [the CI workflow](.github/workflows/verify.yml) for the Chromium setup, temporary database and both browser suites.
5. Check `git diff --check` and the staged files. Include expected behavior, actual test results and known limitations in the review. Report sensitive findings [privately](SECURITY.md).

## Release and recovery

- Keep `DEMO_MODE=true` and `UNSTUCK_LOCAL_AUTH=false` on public hosts. Use the same-origin proxy described in the [README](README.md). Do not enable real Google credentials on a public demo.
- Before schema changes, take a consistent private SQLite backup and verify restoration on a disposable copy. Retain the previous build and account for the separate review database.
- Check the backend and frontend deployment revisions independently. A successful Actions artifact only proves packaging. Confirm both health routes, then create a fictional checklist, reload and verify the result. In a separate browser profile, confirm its history excludes that task and a direct task link cannot open it.
- If verification fails, pause public access if privacy is affected. Restore the last compatible application builds and verify the smoke tests again. Never overwrite a live database or replay external actions as a routine rollback.
