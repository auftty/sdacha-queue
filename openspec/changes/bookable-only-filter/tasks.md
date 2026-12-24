# Tasks

## 1. Specification and contract
- [x] 1.1 Modify `Slot booking availability` in this delta with the filtering scenarios and § references
- [x] 1.2 Add `onlyBookable` to `listWindows` in `api/openapi.yaml` and bump `info.version`
- [x] 1.3 Run `tools/check_refs.py`, strict OpenSpec validation and Redocly lint

## 2. Backend
- [x] 2.1 Add red scenario tests for unchanged default behavior, filtering by `bookable`, `TOO_LATE`, `NO_SHOW_LIMIT`, retained empty windows and invalid parameter values
- [x] 2.2 Pass `onlyBookable` through `app.main.list_windows` and filter serialized slots in `Service.list_windows` without dropping windows
- [x] 2.3 Regenerate backend models and run the backend checks

## 3. Design and frontend
- [x] 3.1 Add the switch and the filtered per-window empty state to the student design and state map
- [x] 3.2 Regenerate the frontend API schema
- [x] 3.3 Add a red student-screen test for the initially off switch, the request parameter, server-driven rendering and the empty window
- [x] 3.4 Implement the switch and empty state without client-side availability calculations; leave teacher and assistant screens unchanged
- [x] 3.5 Run the frontend checks and the full repository checks
