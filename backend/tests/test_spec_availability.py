"""Change openspec/changes/archive/2026-11-30-add-availability-flags: availability flags in responses.

Scenarios — one test each (name = spec__requirement__scenario). The expectations are written as
numbers from the reglament (7200 seconds, §3.4, §4.1), not by calling app.rules: a test must not
compute the answer with the function it checks. The last tests are consistency: the GET flag matches
the POST outcome at the same moment of server time.
"""

from datetime import UTC, datetime, timedelta

import pytest
from conftest import ANNA, ASSIST, BORIS, TEACHER

THU = ("2026-12-03T14:00:00Z", "2026-12-03T15:00:00Z")
SLOT = "2026-12-03T14:00:00Z"
SLOT_T = datetime(2026, 12, 3, 14, 0, 0, tzinfo=UTC)


def _slot(api, user: str, slot_id: str) -> tuple[dict, str]:
    r = api.call("GET", "/api/windows?from=2026-12-01&to=2026-12-10", user)
    assert r.status_code == 200, r.text
    for w in r.json():
        for s in w["slots"]:
            if s["id"] == slot_id:
                return s, r.headers.get("X-Server-Time", "")
    raise AssertionError(f"no slot {slot_id}")


def _my(api, user: str, booking_id: str) -> dict:
    r = api.call("GET", "/api/bookings/my", user)
    assert r.status_code == 200, r.text
    return next(b for b in r.json() if b["id"] == booking_id)


# ---- windows: Slot booking availability -----------------------------------------------------


def test_windows__availability__exactly_on_boundary(api):
    w = api.window(*THU)
    sid = api.slot_at(w, SLOT)
    api.at("2026-12-03T12:00:00Z")
    s, server_time = _slot(api, ANNA, sid)
    assert (s["bookable"], s["blockReason"]) == (True, None)
    assert server_time == "2026-12-03T12:00:00Z"


def test_windows__availability__one_second_late(api):
    w = api.window(*THU)
    sid = api.slot_at(w, SLOT)
    api.at("2026-12-03T12:00:01Z")
    s, _ = _slot(api, ANNA, sid)
    assert (s["bookable"], s["blockReason"]) == (False, "TOO_LATE")


def test_windows__availability__taken_slot(api):
    w = api.window(*THU)
    sid = api.slot_at(w, SLOT)
    assert api.book(BORIS, sid).status_code == 201
    s, _ = _slot(api, ANNA, sid)
    assert (s["bookable"], s["blockReason"]) == (False, "SLOT_TAKEN")


def test_windows__availability__two_no_shows(api):
    api.past_no_shows(ANNA, ["hw-1", "hw-2"])
    w = api.window(*THU)
    for sid in (api.slot_at(w, SLOT), w["slots"][1]["id"]):
        s, _ = _slot(api, ANNA, sid)
        assert (s["bookable"], s["blockReason"]) == (False, "NO_SHOW_LIMIT")


def test_windows__availability__cancelled_window(api):
    w = api.window(*THU)
    r = api.call("POST", f"/api/windows/{w['id']}/cancel", TEACHER, json={})
    assert r.status_code == 200, r.text
    s, _ = _slot(api, ANNA, api.slot_at(w, SLOT))
    assert (s["bookable"], s["blockReason"]) == (False, "WINDOW_CANCELLED")


def test_windows__availability__teacher_after_threshold(api):
    w = api.window(*THU)
    sid = api.slot_at(w, SLOT)
    api.at("2026-12-03T12:00:01Z")
    s, _ = _slot(api, TEACHER, sid)
    assert (s["bookable"], s["blockReason"]) == (True, None)


def test_windows__availability__assistant(api):
    """An assistant cannot book: the flag is false, the reason is the same code POST answers with."""
    w = api.window(*THU)
    sid = api.slot_at(w, SLOT)
    api.at("2026-12-03T12:00:00Z")
    s, _ = _slot(api, ASSIST, sid)
    assert (s["bookable"], s["blockReason"]) == (False, "FORBIDDEN")
    r = api.book(ASSIST, sid, "hw-3")
    assert (r.status_code, r.json()["code"]) == (403, "FORBIDDEN")


# ---- windows: bookable-only filtering ---------------------------------------------------------


def _four_slots_two_taken(api) -> dict:
    w = api.window(*THU)
    for slot, assignment in zip(w["slots"][:2], ("hw-1", "hw-2"), strict=True):
        assert api.book(BORIS, slot["id"], assignment).status_code == 201
    return w


def _windows(api, user: str, only_bookable: str | None = None) -> list[dict]:
    url = "/api/windows?from=2026-12-01&to=2026-12-10"
    if only_bookable is not None:
        url += f"&onlyBookable={only_bookable}"
    r = api.call("GET", url, user)
    assert r.status_code == 200, r.text
    return r.json()


def test_windows__bookable_only__default_response_is_unchanged(api):
    w = _four_slots_two_taken(api)
    without = next(w0 for w0 in _windows(api, ANNA) if w0["id"] == w["id"])
    disabled = next(w0 for w0 in _windows(api, ANNA, "false") if w0["id"] == w["id"])
    assert len(without["slots"]) == 4
    assert disabled == without


def test_windows__bookable_only__only_bookable_slots_remain(api):
    w = _four_slots_two_taken(api)
    filtered = next(w0 for w0 in _windows(api, ANNA, "true") if w0["id"] == w["id"])
    assert len(filtered["slots"]) == 2
    assert all(s["bookable"] is True for s in filtered["slots"])


def test_windows__bookable_only__too_late_free_slot_is_hidden(api):
    w = api.window("2026-12-03T14:00:00Z", "2026-12-03T16:00:00Z")
    late = api.slot_at(w, SLOT)
    api.at("2026-12-03T12:00:01Z")
    filtered = next(w0 for w0 in _windows(api, ANNA, "true") if w0["id"] == w["id"])
    assert late not in {s["id"] for s in filtered["slots"]}
    assert len(filtered["slots"]) == 7
    assert all(s["bookable"] is True for s in filtered["slots"])


def test_windows__bookable_only__no_show_limit_slots_are_hidden(api):
    api.past_no_shows(ANNA, ["hw-1", "hw-2"])
    w = api.window(*THU)
    filtered = next(w0 for w0 in _windows(api, ANNA, "true") if w0["id"] == w["id"])
    assert filtered["slots"] == []


def test_windows__bookable_only__empty_window_is_retained(api):
    w = api.window(*THU)
    for slot, assignment in zip(w["slots"], ("hw-1", "hw-2", "hw-3", "lab-1"), strict=True):
        assert api.book(BORIS, slot["id"], assignment).status_code == 201
    filtered = next(w0 for w0 in _windows(api, ANNA, "true") if w0["id"] == w["id"])
    assert filtered["id"] == w["id"]
    assert filtered["slots"] == []


@pytest.mark.parametrize("value", ["maybe", "null"])
def test_windows__bookable_only__invalid_value(api, value):
    r = api.call("GET", f"/api/windows?from=2026-12-01&to=2026-12-10&onlyBookable={value}", ANNA)
    assert r.status_code == 422
    assert r.json()["code"] == "VALIDATION_ERROR"


# ---- booking: Cancellation availability flag -------------------------------------------------


def test_booking__cancellable__exactly_two_hours(api):
    b = api.book(ANNA, api.slot_at(api.window(*THU), SLOT)).json()
    api.at("2026-12-03T12:00:00Z")
    got = _my(api, ANNA, b["id"])
    assert (got["cancellable"], got["cancelBlockReason"]) == (True, None)


def test_booking__cancellable__one_fifty_nine_fifty_nine(api):
    b = api.book(ANNA, api.slot_at(api.window(*THU), SLOT)).json()
    api.at("2026-12-03T12:00:01Z")
    got = _my(api, ANNA, b["id"])
    assert (got["cancellable"], got["cancelBlockReason"]) == (False, "TOO_LATE")


def test_booking__cancellable__host_after_threshold(api):
    b = api.book(ANNA, api.slot_at(api.window(*THU), SLOT)).json()
    api.at("2026-12-03T13:30:00Z")
    r = api.call("GET", "/api/schedule/day?date=2026-12-03", ASSIST)
    assert r.status_code == 200, r.text
    entry = next(e for e in r.json()["entries"] if e["booking"] and e["booking"]["id"] == b["id"])
    assert (entry["booking"]["cancellable"], entry["booking"]["cancelBlockReason"]) == (True, None)


def test_booking__cancellable__cancelled_booking(api):
    b = api.book(ANNA, api.slot_at(api.window(*THU), SLOT)).json()
    assert api.cancel(ANNA, b["id"]).status_code == 200
    got = _my(api, ANNA, b["id"])
    assert (got["cancellable"], got["cancelBlockReason"]) == (False, "BOOKING_NOT_ACTIVE")


# ---- consistency: the GET flag = the POST outcome at the same moment ----------------------


# lead = 60 / 0 / -60 for a teacher: booking in the last minute — yes, onto a started slot — no (D-21).
@pytest.mark.parametrize("lead", [7201, 7200, 7199, 3600, 60, 0, -60])
@pytest.mark.parametrize("user", [ANNA, TEACHER])
def test_consistency__bookable_matches_create_booking(api, lead, user):
    w = api.window(*THU)
    sid = api.slot_at(w, SLOT)
    api.at((SLOT_T - timedelta(seconds=lead)).isoformat())
    s, _ = _slot(api, user, sid)
    r = api.book(user, sid, "hw-3", student=ANNA if user == TEACHER else None)
    assert s["bookable"] == (r.status_code == 201), (s, r.text)
    if not s["bookable"]:
        assert r.json()["code"] == s["blockReason"]


@pytest.mark.parametrize("lead", [7201, 7200, 7199, 3600, 0, -60])
def test_consistency__cancellable_matches_cancel_booking(api, lead):
    b = api.book(ANNA, api.slot_at(api.window(*THU), SLOT)).json()
    api.at((SLOT_T - timedelta(seconds=lead)).isoformat())
    got = _my(api, ANNA, b["id"])
    r = api.cancel(ANNA, b["id"])
    assert got["cancellable"] == (r.status_code == 200), (got, r.text)
    if not got["cancellable"]:
        assert r.json()["code"] == got["cancelBlockReason"]
