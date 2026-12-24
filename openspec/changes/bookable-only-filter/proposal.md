# bookable-only-filter — students can hide slots they cannot book

## Why

The student screen currently shows every slot, including taken slots and slots closed to the current
student by the two-hour limit or the no-show restriction. The server already computes `Slot.bookable`
and `Slot.blockReason` using the same rules as `createBooking`, but neither `listWindows` nor the
student screen offers a way to hide unavailable slots (Issue #5; REG-QUEUE-2 §3.3–3.5, §6.1).

## What Changes

- `listWindows` accepts an optional boolean `onlyBookable` query parameter, defaulting to `false`.
- Without the parameter, or with `onlyBookable=false`, the response is unchanged.
- With `onlyBookable=true`, each window contains only slots whose server-computed `bookable` is
  `true` for the current user. Filtering does not use `taken` as a substitute for availability.
- A window with no bookable slots remains in the response with an empty `slots` list.
- The student screen gets a "Bookable only" switch, initially off, which reloads the server response
  with the filter. The client does not calculate booking availability itself.
- A window left empty by the filter remains visible and explains that no bookable slots are available.
- Teacher and assistant screens do not change. Sorting, other filters and persisting the switch are
  out of scope.

## Impact

- Specification `windows`: modify the existing `Slot booking availability` requirement; do not add a
  duplicate requirement.
- Contract `api/openapi.yaml`: add the query parameter and bump `info.version`; `Window`, `Slot` and
  `ErrorCode` do not change.
- Backend: pass the parameter through `list_windows`, filter the serialized slots by `bookable`, and
  add scenario tests including `TOO_LATE`, `NO_SHOW_LIMIT`, empty windows and invalid values.
- Design and frontend: add the switch and the per-window empty state, regenerate the API schema, and
  cover the switch with a student-screen test.
