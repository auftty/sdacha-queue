# Tasks

## 0. Owner decision gate

- [ ] 0.1 Decide whether the active reglament needs a new clause; do not infer one from this proposal
- [ ] 0.2 Decide permissions, existing-booking behaviour, running-window behaviour, reason lifetime,
  idempotency/concurrency and the API/error representation
- [ ] 0.3 Record the approved decision in `docs/product/owner-decisions.md` or the approved reglament
  edition

## 1. Specification and design

- [ ] 1.1 Replace the unresolved matrix in `proposal.md` with the approved state transitions
- [ ] 1.2 Add or modify the `windows` and `booking` OpenSpec requirements with Given/When/Then
  scenarios and the approved §N.M or D-NN source
- [ ] 1.3 Add distinct `WindowHeader`, slot and refusal rows to `design/state-map.md` and update
  the relevant screen/design artifact
- [ ] 1.4 Run `python3 tools/check_refs.py` and strict OpenSpec validation

## 2. Contract and implementation

- [ ] 2.1 Update `api/openapi.yaml`, including the version, fields and ErrorCode mapping if needed
- [ ] 2.2 Regenerate backend models and the frontend client; do not hand-edit generated files
- [ ] 2.3 Add red tests for close, student refusal, existing bookings and reopen before implementation
- [ ] 2.4 Implement backend and frontend only after the specification, design and contract agree
- [ ] 2.5 Run the complete repository checks from `AGENTS.md`

This change must not add bulk closure, notifications, approvals or booking moves.
