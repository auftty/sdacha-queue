### User story

As a student, I want to hide slots I cannot book so that I do not have to browse windows containing occupied or closed slots.

### Basis in the reglament

§6.1 (the student sees slot occupancy); booking rights are defined by §3.3–3.5, as in the `Slot.bookable` flag.

### Acceptance criteria

**GIVEN:** a window with 4 slots, 2 occupied, student Anna, and more than 2 hours before the start  
**WHEN:** Anna requests windows with the “bookable only” filter  
**THEN:** the window contains 2 slots, both with `bookable = true`; without the filter it still contains 4

**GIVEN:** a slot starts in less than 2 hours (it is free, but `bookable = false`, `blockReason = TOO_LATE`) or Anna has two no-shows (`NO_SHOW_LIMIT`)  
**WHEN:** she requests windows with the filter  
**THEN:** those slots are hidden as well: filtering uses `bookable`, not `taken`

**GIVEN:** all slots in a window are unavailable to Anna  
**WHEN:** she requests windows with the filter  
**THEN:** the window remains in the response with an empty `slots` list: the student can see that the window exists but has no places

**GIVEN:** Anna is on the student screen  
**WHEN:** she enables the “Bookable only” switch  
**THEN:** the list matches the server response with the filter; the client does not calculate availability itself

**GIVEN:** Anna opens the student screen  
**WHEN:** the window list is loaded  
**THEN:** the switch is initially off, and the list corresponds to a request without the `onlyBookable` parameter

**GIVEN:** the filter is enabled and a window has no bookable slots  
**WHEN:** the student screen displays the server response  
**THEN:** the window remains visible and shows a clear empty state explaining that no bookable slots are available

### Expected contract

`GET /api/windows` accepts an optional boolean query parameter `onlyBookable` (default `false`). The `Window` and `Slot` shapes do not change. Without the parameter, the response does not change, so existing clients continue to work.

The `onlyBookable` parameter and switch apply only to the student screen. Teacher and assistant screens remain unchanged.

An invalid `onlyBookable` value is handled according to the project's general query-parameter validation rule.

The change must be reflected in the existing `Slot booking availability` requirement in `openspec/specs/windows/spec.md`; do not create a duplicate requirement.

### Checks

Cover the scenarios above with backend tests and a test of the switch on the student screen. Tests must confirm unchanged behavior without the parameter, filtering by `bookable`, handling of `TOO_LATE` and `NO_SHOW_LIMIT`, retaining a window with empty `slots`, and the switch's initially disabled state.

### Out of scope

Sorting, filters by host or date, and persisting the setting between sessions.