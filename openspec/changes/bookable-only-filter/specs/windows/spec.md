## MODIFIED Requirements

### Requirement: Slot booking availability
The system SHALL compute `bookable` and `blockReason` for every `listWindows` slot at `X-Server-Time` by `createBooking` rules; client clocks MUST NOT be used (REG-QUEUE-2 §1.2, §2.5, §3.3–3.5). Optional `onlyBookable` SHALL default to `false`, preserving the response. If `true`, windows MUST contain only slots bookable for the current user, filtered by this flag, not `taken`; windows with none MUST remain with `slots = []` (§3.3–3.5, §6.1).

#### Scenario: A free slot exactly at the threshold
- **GIVEN** server time 12:00:00Z, a free slot at 14:00:00Z, and the student has no no-shows
- **WHEN** the student calls `listWindows`
- **THEN** the slot has `bookable = true`, `blockReason = null`, and the header is `X-Server-Time: 2026-12-03T12:00:00Z`

#### Scenario: A free slot one second past the threshold
- **GIVEN** server time 12:00:01Z and a free slot at 14:00:00Z
- **WHEN** the student calls `listWindows`
- **THEN** the slot has `bookable = false`, `blockReason = TOO_LATE`

#### Scenario: A taken slot
- **GIVEN** the slot is taken by another student
- **WHEN** the student calls `listWindows`
- **THEN** the slot has `bookable = false`, `blockReason = SLOT_TAKEN`

#### Scenario: Two no-shows
- **GIVEN** the student has `noShowCount = 2`
- **WHEN** they call `listWindows`
- **THEN** every slot has `bookable = false`, `blockReason = NO_SHOW_LIMIT`: `createBooking` makes this check first

#### Scenario: A cancelled window
- **GIVEN** the teacher has cancelled the window
- **WHEN** the student calls `listWindows`
- **THEN** the slots of that window have `bookable = false`, `blockReason = WINDOW_CANCELLED`

#### Scenario: A teacher past the threshold
- **GIVEN** server time 12:00:01Z and a free slot at 14:00:00Z
- **WHEN** the teacher calls `listWindows`
- **THEN** the slot has `bookable = true`: the §3.4 threshold applies to self-booking only

#### Scenario: The flag matches the booking outcome
- **GIVEN** any slot and any moment of server time
- **WHEN** a user calls `listWindows` and then, at the same moment, `createBooking` for that slot with an assignment that has no active booking
- **THEN** `bookable = true` if and only if the response is `201`; otherwise the error `code` equals `blockReason`

#### Scenario: The response is unchanged without the filter
- **GIVEN** a window with four slots, two of them taken, and student Anna with no no-shows more than two hours before the window starts
- **WHEN** Anna calls `listWindows` without `onlyBookable` and then with `onlyBookable = false`
- **THEN** both responses contain the same four slots with unchanged `bookable` and `blockReason` values

#### Scenario: Only bookable slots remain
- **GIVEN** a window with four slots, two of them taken, and student Anna with no no-shows more than two hours before the window starts
- **WHEN** Anna calls `listWindows` with `onlyBookable = true`
- **THEN** the window contains two slots and both have `bookable = true`

#### Scenario: A free but too-late slot is hidden
- **GIVEN** a free slot starts in less than two hours with `bookable = false` and `blockReason = TOO_LATE`, and the same window has another slot with `bookable = true`
- **WHEN** Anna calls `listWindows` with `onlyBookable = true`
- **THEN** the too-late slot is absent and the bookable slot remains

#### Scenario: Slots are hidden when the no-show limit is reached
- **GIVEN** Anna has `noShowCount = 2` and a window has free slots starting in more than two hours, all with `bookable = false` and `blockReason = NO_SHOW_LIMIT`
- **WHEN** Anna calls `listWindows` with `onlyBookable = true`
- **THEN** none of those slots is present in the window

#### Scenario: A window without bookable slots is retained
- **GIVEN** every slot in a window has `bookable = false` for Anna
- **WHEN** Anna calls `listWindows` with `onlyBookable = true`
- **THEN** the response still contains the window and its `slots` list is empty

#### Scenario: An invalid filter value
- **GIVEN** student Anna
- **WHEN** she calls `listWindows` with `onlyBookable = maybe`
- **THEN** the response is `422 VALIDATION_ERROR`
