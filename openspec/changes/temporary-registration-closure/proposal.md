# temporary-registration-closure — pause booking for one window

## Status

Planning artifact only. The change is blocked by the owner decision in `docs/product/PRD.md`, open
question 6. The active reglament (`REG-QUEUE-2`) has no clause for a reversible registration
closure, so this proposal does not add a requirement, contract field or implementation.

## Intended scenario and boundaries

A teacher selects one existing window and temporarily closes registration with a reason. The window
is not cancelled. A student still sees the window, but cannot create a booking in any of its slots.
The window header, slots and refusal must use a distinct «Registration closed» state rather than
«Window cancelled», «Taken», or an unrelated time/no-show restriction. After the teacher reopens the
window, available slots follow the ordinary booking rules again.

The scenario excludes bulk actions, notifications, approvals and moving existing bookings.

## State-transition matrix to complete after the owner decision

| Actor | Current state | Action | Next state | API data/refusal | Existing bookings |
| --- | --- | --- | --- | --- | --- |
| Teacher | open | close with reason | unresolved | unresolved | unresolved |
| Student | temporarily closed | list the schedule | unresolved | unresolved | unresolved |
| Student | temporarily closed | book an available slot | unresolved | unresolved | unresolved |
| Teacher | temporarily closed | reopen | unresolved | unresolved | unresolved |
| Any role | cancelled | close or reopen | out of scope unless owner decides | existing cancellation semantics | unchanged |

## Owner decisions required

1. Is this a new reglament clause, and what are its exact permissions and invariants?
2. Can only a teacher close/reopen any window, and are repeated or concurrent requests idempotent?
3. Do active bookings remain active, cancellable and attendable; may closure affect a running window?
4. Is the reason mandatory, who can see it, what length is allowed, and does it survive reopening?
5. Which explicit window/slot fields and error code distinguish closure from cancellation, occupancy,
   `TOO_LATE` and `NO_SHOW_LIMIT`?
6. Which operations expose the state, and what happens to a stale booking request after close/reopen?

## Expected impact after approval

- OpenSpec deltas for windows and booking, with Given/When/Then scenarios for permissions,
  existing bookings, close, refusal and reopen.
- An OpenAPI version bump and generated clients/models, with one machine-readable closure state and
  a mapped error code if the owner chooses one.
- A separate `design/state-map.md` row and screen treatment for the window, slots and refusal.
- Backend/frontend implementation and tests only after the above sources agree.
