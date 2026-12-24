# Issue #5 — line-by-line review

Review target: current uncommitted `bookable-only-filter` implementation and its changed implementation, test, contract, and design files.

## Findings

### Warning

#### 1. Out-of-order reloads can render slots for the wrong switch state
- **severity:** Warning
- **type:** Concurrency
- **location:** `frontend/src/Student.tsx:34-65` (trigger at `frontend/src/Student.tsx:243-247`)

Every switch change starts a new two-request `reload`, but earlier loads are neither cancelled nor prevented from committing after a newer load. If the user toggles quickly and an older `/api/windows` response arrives last, its unconditional `setWindows(w.data)` can show unfiltered slots while the switch is On (or filtered slots while it is Off); a stale overlapping reload can likewise overwrite fresher results after booking or cancellation.

## Other reviewed behavior

No additional changed-line findings. The backend filters the already server-computed `bookable` flag, retains windows with empty slot arrays, and preserves omitted/`false` behavior. The frontend omits the parameter when Off, sends `true` when On, and does not introduce client-side availability filtering. Teacher and assistant rendering paths are unchanged.

## Checks run

- `backend`: `uv run pytest -q tests/test_spec_availability.py` — 38 passed.
- `frontend`: `npm run typecheck` — passed.
- `git diff --check` — passed.
