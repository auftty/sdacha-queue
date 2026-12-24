# Issue #5 — Cross-file tracer review

## Verdict

The bookable-only implementation satisfies the requested backend filtering and role-isolation behavior. One concrete frontend concurrency regression remains: overlapping `reload` calls can commit an older response after a newer toggle response, leaving the displayed slots inconsistent with the switch. The new browser scenario also does not exercise turning the filter back off or booking while it is on.

## Findings

### 1. An older reload can overwrite the response for the latest switch state

- **Severity:** Warning
- **Type:** Concurrency
- **Location:** `frontend/src/Student.tsx:34-59,61-65,247`
- **Description:** `reload` captures `onlyBookable`, but it has no abort handling or request-generation guard before `setBookings(my.data)` and `setWindows(w.data)`. Every switch change starts another `reload`, while earlier initial-load, toggle, booking, or cancellation reloads remain live. For example, the initial unfiltered request can still be awaiting `/api/bookings/my` or `/api/windows` when the user turns the switch on; if that older request finishes last, the UI shows the switch as **On** but renders the older unfiltered windows. Rapid On → Off changes have the symmetric failure: a delayed `onlyBookable=true` response can leave filtered data under **Off**. A booking completion can also invoke the older `reload` closure while a toggle reload is in flight. This is a user-visible cross-state regression and can expose slots that the current switch state says are hidden. Only the latest requested state should be allowed to commit, for example through an increasing request ID or cancellation, with the same protection applied to error/loading state.

### 2. The new end-to-end scenario does not cover the requested booking and reverse-toggle paths

- **Severity:** WeakWarning
- **Type:** Test
- **Location:** `frontend/e2e/flows.spec.ts:87-130`
- **Description:** The added scenario verifies initial omission, `onlyBookable=true`, filtered rendering, and an empty retained window, but stops after checking the switch on. It never turns the switch off and never selects/books a slot while filtering is enabled. The pre-existing booking scenario at `frontend/e2e/flows.spec.ts:24-84` runs only with the switch off, while the teacher scenario at `frontend/e2e/flows.spec.ts:133-174` does not exercise the new query parameter or an assistant role. Thus the ordinary booking-after-toggle behavior and reverse reload path requested for this review have no regression coverage, and the stale-response race above would not be detected. Add an On → book → verify booking/My bookings flow and an On → Off → verify all slots return flow; a delayed-response test would cover the concurrency case directly.

## Requested six checks

1. **Backend filters by computed `bookable`: Pass.** `GET /api/windows` passes `onlyBookable` to `Service.list_windows` (`backend/app/main.py:133-142`). `Service._window_out` computes each slot through `rules.booking_block` (`backend/app/service.py:106-143`), and only then does `list_windows` filter `w["slots"]` on `s["bookable"]` (`backend/app/service.py:220-224`). `create_booking` independently calls the same rule function at `backend/app/service.py:321-330`.
2. **Empty windows retained: Pass.** The backend mutates only each window's `slots` array and returns the original `windows` list (`backend/app/service.py:220-224`). The student UI still maps every open window and displays the empty-state text when `slots.length === 0` (`frontend/src/Student.tsx:150-181`). Cancelled windows retain their separate cancelled rendering.
3. **Omitted parameter and `false` preserve behavior: Pass.** FastAPI defaults `onlyBookable` to `False` (`backend/app/main.py:138`), the service defaults `only_bookable` to `False` (`backend/app/service.py:203`), and the backend tests compare omitted and explicit `false` responses (`backend/tests/test_spec_availability.py:118-123`).
4. **Frontend omits Off and sends true On: Pass.** The query spread adds `onlyBookable: true` only when the switch is on (`frontend/src/Student.tsx:46-48`). The generated contract type is optional (`frontend/src/api/schema.d.ts:566-579`), matching `api/openapi.yaml:114-126`.
5. **Frontend renders server availability without deriving it: Pass.** Slot variants come from `slotView` using the returned slot flags; the new filtering is entirely server-side. The header's pre-existing `filter((s) => !s.taken && s.bookable).length` at `frontend/src/Student.tsx:174` only counts returned flags and does not decide bookability from browser time or client rules.
6. **Ordinary booking/cancellation and other roles: Mostly pass, subject to Finding 1.** Successful booking clears selection and reloads; cancellation reloads both bookings and windows (`frontend/src/Student.tsx:72-114`). With filtering on, the booked slot disappearing from the grid does not remove its My bookings card, and windows remain available for host lookup. `App` routes only students to `Student` and both teachers and assistants to `TeacherDay` (`frontend/src/App.tsx:139-165`). `TeacherDay` reads `/api/schedule/day`, not `/api/windows` (`frontend/src/TeacherDay.tsx:42`), so the new switch does not alter teacher/assistant screen behavior. The direct API remains role-aware because filtering uses each viewer's computed `bookable` value; assistants are not granted booking capability.

## Validation notes

- Passed: `python3 tools/check_refs.py`.
- Passed: strict OpenSpec validation (6 items).
- Passed: Redocly lint for `api/openapi.yaml`.
- Passed: backend — 106 tests, 12 subtests, Ruff lint and formatting checks.
- Passed: frontend typecheck, ESLint, and 28 Vitest tests.
- Browser suite could not start because port 5173 was already occupied and Playwright is configured with `reuseExistingServer: false`; this was an environment/startup failure, not a test assertion failure.
