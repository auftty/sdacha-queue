## What

Closes #5. Students can enable **Bookable only** in **New booking** to hide slots that are not
bookable for them while keeping windows with no matching slots visible. The server filters slots by
the existing `Slot.bookable` flag; teacher and assistant screens are unchanged.

## Why

The student screen previously required browsing taken and closed slots. The change implements
REG-QUEUE-2 §3.3–3.5 and §6.1 without changing the booking rules, and uses the server-computed
availability flags rather than the client clock.

## Spec change

- OpenSpec change: `openspec/changes/bookable-only-filter/`, modifying the existing
  `Slot booking availability` requirement without duplicating it.
- Contract `api/openapi.yaml`: added optional `onlyBookable: boolean = false` to `listWindows`;
  `Window` and `Slot` are unchanged; version bumped from `0.2.1` to `0.3.0`.
- Generated code regenerated: `backend/scripts/gen.sh` (no model diff) and `frontend npm run gen`
  (`frontend/src/api/schema.d.ts` updated).
- Design: the switch and filtered empty-window state are documented in `design/state-map.md` and
  `design/screens/student.html`; student screenshots were regenerated.
- Student help: `docs/help/help-01.md` explains the switch and the retained empty windows.

## How it was verified

- [x] `python3 tools/check_refs.py` — 0 trace errors.
- [x] `npx -y @fission-ai/openspec@2.2.0 validate --all --strict` — 6/6 passed.
- [x] `npx -y @redocly/cli@2.85.0 lint api/openapi.yaml` — passed.
- [x] `cd backend && uv run pytest -q` — 106 tests and 12 subtests passed, including new default,
  `bookable`, `TOO_LATE`, `NO_SHOW_LIMIT`, empty-window and invalid-value scenarios.
- [x] Red run before implementation — six new backend tests failed because filtering and validation
  were missing; the new student E2E failed because the switch was absent. The unchanged-default test
  passed before implementation as expected.
- [x] Backend Ruff lint and format checks — passed.
- [x] Frontend typecheck, ESLint and Vitest — 28 tests passed.
- [x] Playwright E2E — 3/3 passed, including the new switch scenario and the existing booking and
  teacher scenarios.
- [x] `python3 design/check_contrast.py` — 21/21 pairs passed.
- [x] `python3 design/check_tokens.py` — 87 variables, no divergences.
- [x] `cd design && npm run shoot` — screenshots regenerated; overflow, target-size and keyboard
  focus checks passed.
- [x] Help/tool tests — 16/16 passed.

## Not done / risks

- Review found a frontend concurrency risk: overlapping `reload()` calls can commit out of order,
  so a delayed older response can temporarily show slots for the previous switch state.
- The new E2E does not cover turning the filter back off or booking while the filter is enabled;
  the existing booking scenario covers booking with the filter off.
- Sorting, host/date filters and persistence of the switch are out of scope.
