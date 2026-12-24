# Issue #5 — AI-slop hygiene review

## Scope

Reviewed the uncommitted bookable-only implementation and tests in:

- `backend/app/main.py`
- `backend/app/service.py`
- `backend/tests/test_spec_availability.py`
- `frontend/src/Student.tsx`
- `frontend/e2e/flows.spec.ts`

Supporting contract, generated schema, design, and OpenSpec files were also checked against the Issue #5 acceptance criteria and existing repository conventions.

## Findings

No AI-slop hygiene findings.

The implementation is small and follows the existing data flow: FastAPI passes the optional query parameter to `Service.list_windows`, the service filters the already serialized slots by their server-computed `bookable` flag, and the student screen renders the returned arrays without adding a second availability calculation. No production logic was duplicated, no unrelated feature was introduced, and no fixture backdoor or test-only production branch was added. The diff contains only additive tests; no existing assertion or scenario was weakened or deleted.

## Acceptance-criteria test assessment

All six requested behaviors have meaningful coverage:

1. **Two of four occupied/free slots remain; omitted filter preserves four.** `test_windows__bookable_only__only_bookable_slots_remain` checks the exact count and that every survivor is bookable. `test_windows__bookable_only__default_response_is_unchanged` checks four slots without the parameter and exact response equality between omitted and explicit `false`.
2. **Filtering uses `bookable`, including `TOO_LATE` and `NO_SHOW_LIMIT`.** The dedicated too-late test identifies the excluded slot by ID and checks the seven remaining slots; the no-show test requires an empty slot list rather than merely checking occupancy.
3. **An unavailable window remains with `slots = []`.** `test_windows__bookable_only__empty_window_is_retained` explicitly checks both window identity and the empty list.
4. **Enabling the switch reloads and renders the filtered server result.** The Playwright scenario observes the `onlyBookable=true` request and verifies the resulting taken/closed slot removal using real backend responses. The source contains no new client-side filtering of slot availability.
5. **The switch starts off and the initial request omits the parameter.** The same scenario checks both the unchecked switch and the absence of `onlyBookable` in the initial request, then checks unfiltered slot counts.
6. **A filtered-empty window stays visible with an explanation.** The Playwright scenario checks the empty window, zero slot elements, and the exact explanatory copy.

The integration test cannot, by its nature, distinguish server filtering from a hypothetical second client-side filter that produces the same DOM; inspection of `Student.tsx` confirms that no such duplicate calculation exists. This is not a gap in the requested behavioral coverage.

## Verification notes

- Reference, strict OpenSpec, and Redocly validation passed.
- Backend: 106 tests and 12 subtests passed; Ruff lint and formatting checks passed.
- Frontend: TypeScript, ESLint, and 28 unit tests passed.
- `git diff --check` passed.
- Playwright could not start because an existing Vite process was already listening on port 5173 while the project configuration requires `reuseExistingServer: false`. The E2E scenario was therefore reviewed statically but not executed in this review; this is an environment limitation, not a hidden test failure.
