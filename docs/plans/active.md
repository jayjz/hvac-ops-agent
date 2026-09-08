# Active execution record — M0

Status: in progress (September 8, 2026). This is a recovery record, not a
release claim. M1+ are not authorized.

## Preservation and baseline

- Initial checkout: `main` at `9130ce8e2488f062a39dbd8d9ee64f63791e0e58`.
- Pre-existing untracked files: `CLAIMS.md`, `ENGINEERING.md`, `FIRST_TASK.md`,
  `PROJECT.md`, `ROADMAP.md`, and `repomix-output.xml`. No reset, clean, stash,
  switch, commit, or external mutation was performed. The checkout remains on
  `main` because a switch could collide with these user-owned files; all edits
  remain reviewable in the working tree.
- Environment: Python 3.11.15; pip 24.0 in the shared Hermes environment.
  `python -m pip check` reports that `hermes-agent 0.18.2` requires
  `openai==2.24.0` while the environment has `openai 3.8.0`.
- Baseline commands: `python -m pytest tests/ -q` stopped in collection because
  `tests/test_ar_date_handling.py` imports missing `streamlit_app`. `ruff check
  .` reported 9 violations. `mypy core tests --config-file mypy.ini` reported
  8 errors. `python -m compileall -q api core ui utils views app.py cli.py`
  succeeded.

## Verified M0 findings

1. Python resolves `core.agents.specialists` to the split package, leaving the
   legacy `core/agents/specialists.py` as an incompatible, dead duplicate.
2. The selected inventory and risk specialists are abstract `pass` classes;
   the default orchestrator cannot construct them.
3. Streamlit synthetic mode returns `_build_synthetic_result`, a static success
   dictionary, without calling the orchestrator.
4. Mongo reads silently substitute fixture/hard-coded records after an error or
   empty result; specialists then claim `mongo_synced=True`.
5. The purported E2E test constructs result models rather than executing the
   orchestrator. The scheduler reports fixed 0.88/0.45 metrics and approved
   actions report orders/reminders as executed despite only logging "Would".

## M0 execution sequence

- [x] Record preservation state, environment, and baseline failures.
- [x] Establish canonical contracts, provenance, and deterministic specialists.
- [x] Route synthetic mode through the actual orchestrator and replace the fake
  E2E test with a full-path test using only a fake source boundary.
- [x] Correct action, ROI, synchronization, CI, and startup claims.
- [x] Re-run and record all local M0 gates; update the claims ledger with results.

## Final M0 verification (September 8, 2026)

- `python -m pytest tests/ -q --basetemp .pytest-work` — **21 passed**.
  The explicit base temp is required in this environment because its default
  shared temp root denies pytest writes. The test suite covers a genuine
  full-path shortage and unavailable-live-source result.
- `ruff check .` — **All checks passed**.
- `mypy core tests --config-file mypy.ini` — **Success: no issues found in 27
  source files**.
- `python -m compileall -q api core ui utils views app.py cli.py` — **exit 0**.
- A clean temporary Python 3.11 environment was created under the system temp
  directory. Initial dependency download was sandbox-blocked; after approval,
  pip downloaded dependencies but twice terminated while installing them, with
  no packages registered in the clean environment. Consequently `import app`
  reports missing `streamlit`; clean-install and UI/API import smoke are
  **not verified**. The shared environment must not be treated as a substitute
  because it has an unrelated `hermes-agent`/OpenAI version conflict.

## M0 boundary and next task

M0 implementation is complete pending only the environment-level clean-install
recheck. M1 has not been started. The next bounded task is to reproduce the
temporary-environment pip termination on a normal developer/CI runner, then
run `streamlit run app.py` and API import/smoke checks from that clean install.
