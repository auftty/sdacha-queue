/**
 * End-to-end scenarios: the real UI → real HTTP → the real backend with a pinned clock
 * (SERVER_NOW = 13:30 MSK, 3 December). Backend demo data: windows for 4 December; the test
 * creates its own "today" windows through the API, as a teacher would.
 */
import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

const API = "http://127.0.0.1:8010";
const SHOTS = "test-results/shots"; // relative to frontend/; test-results/ is in .gitignore

async function asTeacher(request: APIRequestContext, path: string, data: unknown) {
  const r = await request.post(`${API}${path}`, { data, headers: { "X-User-Id": "u-te-1" } });
  expect(r.ok(), `${path}: ${r.status()} ${await r.text()}`).toBeTruthy();
  return r.json();
}

async function login(page: Page, name: string) {
  await page.goto("/");
  await page.getByRole("button", { name: new RegExp(`^${name} ·`) }).click();
}

test("student: booking, «already booked for the assignment» refusal, cancellation", async ({ page, request }) => {
  // The "today" window 15:00–16:00 MSK: at 13:30 the 15:00 slot is closed (1.5 h), 15:30 is exactly 2 h — open (§3.4).
  const today = await asTeacher(request, "/api/windows", {
    startsAt: "2026-12-03T12:00:00Z",
    endsAt: "2026-12-03T13:00:00Z",
    slotMinutes: 30,
    hostId: "u-as-1",
  });

  await login(page, "Anna Smirnova");
  await expect(page.getByTestId("server-time")).toContainText("13:30");

  // Server flags on screen: closed / exactly at the boundary — open.
  await expect(page.getByTestId(`slot-${today.id}-1500`)).toHaveAttribute("data-variant", "closed");
  await expect(page.getByTestId(`slot-${today.id}-1530`)).toHaveAttribute("data-variant", "free");

  // 1. Booking for 4 December 15:30, HW-3.
  await page.getByTestId("slot-w-1-1530").click();
  await page.getByLabel("Assignment").selectOption({ label: "HW-3. Interpolation" });
  const created = page.waitForResponse((r) => r.url().endsWith("/api/bookings") && r.request().method() === "POST");
  await page.getByRole("button", { name: "Book 15:30" }).click();
  const ok = await created;
  expect(ok.status()).toBe(201);
  expect(ok.request().headers()["x-user-id"]).toBe("u-st-1");
  const booking = await ok.json();
  await expect(page.getByTestId("banner")).toContainText("You are booked");
  await expect(page.getByTestId("slot-w-1-1530")).toHaveAttribute("data-variant", "mine");
  await expect(page.getByTestId(`booking-${booking.id}`)).toHaveAttribute("data-variant", "active");

  // 2. A second slot for the same assignment → 409 ASSIGNMENT_ALREADY_BOOKED (§3.2).
  await page.getByTestId("slot-w-1-1600").click();
  await page.getByLabel("Assignment").selectOption({ label: "HW-3. Interpolation" });
  const refused = page.waitForResponse((r) => r.url().endsWith("/api/bookings") && r.request().method() === "POST");
  await page.getByRole("button", { name: "Book 16:00" }).click();
  const no = await refused;
  expect(no.status()).toBe(409);
  expect((await no.json()).code).toBe("ASSIGNMENT_ALREADY_BOOKED");
  const banner = page.getByTestId("banner");
  await expect(banner).toContainText("You are already booked for “HW-3. Interpolation”");
  await expect(banner).toContainText("ASSIGNMENT_ALREADY_BOOKED · reglament §3.2");
  await page.screenshot({ path: `${SHOTS}/student-409.png`, fullPage: true, animations: "disabled" });

  // «Go to the booking» moves the focus to the existing booking card.
  await banner.getByRole("button", { name: "Go to the booking at 15:30" }).click();
  const card = page.getByTestId(`booking-${booking.id}`);
  await expect(card).toBeFocused();

  // 3. Cancellation through the confirmation inside the card.
  await card.getByRole("button", { name: "Cancel booking" }).click();
  const cancelled = page.waitForResponse((r) => r.url().endsWith(`/api/bookings/${booking.id}/cancel`));
  await card.getByRole("button", { name: "Yes, cancel" }).click();
  expect((await cancelled).status()).toBe(200);
  await expect(card).toHaveAttribute("data-variant", "cancelled");
  await expect(card).toContainText("You cancelled the booking");
  await expect(page.getByTestId("slot-w-1-1530")).toHaveAttribute("data-variant", "free");
  // The banner «cancel the booking at 15:30 first» is stale after the cancellation and must disappear.
  await expect(page.getByTestId("banner")).toHaveCount(0);
  // Now the same booking at 16:00 goes through.
  const again = page.waitForResponse((r) => r.url().endsWith("/api/bookings") && r.request().method() === "POST");
  await page.getByRole("button", { name: "Book 16:00" }).click();
  expect((await again).status()).toBe(201);
  await expect(page.getByTestId("slot-w-1-1600")).toHaveAttribute("data-variant", "mine");
  await page.screenshot({ path: `${SHOTS}/student-after-cancel.png`, fullPage: true, animations: "disabled" });
});

test("student: bookable-only switch uses the server response and retains an empty window", async ({ page, request }) => {
  const bookable = await asTeacher(request, "/api/windows", {
    startsAt: "2026-12-04T12:00:00Z",
    endsAt: "2026-12-04T13:00:00Z",
    slotMinutes: 15,
    hostId: "u-as-1",
  });
  for (const [i, assignmentId] of ["hw-1", "hw-2"].entries()) {
    const r = await request.post(`${API}/api/bookings`, {
      data: { slotId: bookable.slots[i].id, assignmentId },
      headers: { "X-User-Id": "u-st-2" },
    });
    expect(r.ok()).toBeTruthy();
  }
  const tooLate = await asTeacher(request, "/api/windows", {
    startsAt: "2026-12-03T11:00:00Z",
    endsAt: "2026-12-03T12:00:00Z",
    slotMinutes: 15,
    hostId: "u-as-1",
  });

  const initialResponse = page.waitForResponse((r) => r.url().includes("/api/windows?"));
  await login(page, "Anna Smirnova");
  const initial = await initialResponse;
  expect(new URL(initial.url()).searchParams.has("onlyBookable")).toBe(false);

  const filter = page.getByRole("switch", { name: /Bookable only/ });
  await expect(filter).not.toBeChecked();
  const bookableCard = page.getByTestId(`window-${bookable.id}`);
  const lateCard = page.getByTestId(`window-${tooLate.id}`);
  await expect(bookableCard.locator("[data-testid^='slot-']")).toHaveCount(4);
  await expect(lateCard.locator("[data-testid^='slot-']")).toHaveCount(4);

  const filteredResponse = page.waitForResponse(
    (r) => r.url().includes("/api/windows?") && new URL(r.url()).searchParams.get("onlyBookable") === "true",
  );
  await filter.check();
  await filteredResponse;
  await expect(filter).toBeChecked();
  await expect(bookableCard.locator("[data-testid^='slot-']")).toHaveCount(2);
  await expect(bookableCard.locator("[data-variant='free']")).toHaveCount(2);
  await expect(lateCard).toBeVisible();
  await expect(lateCard.locator("[data-testid^='slot-']")).toHaveCount(0);
  await expect(lateCard).toContainText("No bookable slots in this window. Turn off “Bookable only” to see all slots.");
});

test("teacher: marking a no-show in the day schedule", async ({ page, request }) => {
  // The "today" window 13:00–14:00 MSK with three bookings — from the backend demo data (app/db.py seed_demo):
  // the bookings were made in the morning. Nobody books a started slot retroactively (D-21).
  const r = await request.get(`${API}/api/windows?from=2026-12-03&to=2026-12-03`, { headers: { "X-User-Id": "u-te-1" } });
  expect(r.ok()).toBeTruthy();
  const w = (await r.json()).find((x: { hostId: string; startsAt: string }) => x.hostId === "u-te-1" && x.startsAt === "2026-12-03T10:00:00Z");
  expect(w, "demo window for today 13:00 MSK").toBeTruthy();

  await login(page, "Egor Kulikov");
  await expect(page.getByRole("heading", { name: "Day schedule" })).toBeVisible();
  await expect(page.getByLabel("Date")).toHaveValue("2026-12-03");

  const row = page.getByTestId(`row-${w.id}-1315`);
  await expect(row).toHaveAttribute("data-variant", "due");
  await expect(page.getByTestId(`row-${w.id}-1330`)).toHaveAttribute("data-variant", "now");
  await expect(page.getByTestId(`row-${w.id}-1345`)).toHaveAttribute("data-variant", "empty");

  const put = page.waitForResponse((r) => r.url().includes("/attendance") && r.request().method() === "PUT");
  // The segment's transparent input lies above the label (design/components.css .seg input) — a user click
  // lands on it. The test does the same: the radio button by its accessible name.
  await row.getByRole("radio", { name: "No-show" }).click();
  const res = await put;
  expect(res.status()).toBe(200);
  expect(res.request().postDataJSON()).toEqual({ attendance: "no_show" });
  expect((await res.json()).attendance).toBe("no_show");
  await expect(row.getByRole("radio", { name: "No-show" })).toBeChecked();
  await expect(page.locator("section", { has: row }).getByText(/no-shows 1/)).toBeVisible();
  await page.screenshot({ path: `${SHOTS}/teacher-no-show.png`, fullPage: true, animations: "disabled" });
});
