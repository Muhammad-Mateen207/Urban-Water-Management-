import { expect, test } from "@playwright/test";

test("capture the Phase 7 audit states from a supervised mock run", async ({ page }) => {
  test.setTimeout(180_000);
  await page.goto("/");
  await expect(page.locator("canvas")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByRole("button", { name: "Step day" })).toBeEnabled({ timeout: 30_000 });
  await page.screenshot({ path: "test-results/phase7-audit-city.png" });

  await page.getByRole("button", { name: "Operations" }).click();
  await page.getByRole("tab", { name: "configuration" }).click();
  await page.getByLabel("Scenario").selectOption("combined");
  await page.screenshot({ path: "test-results/phase7-audit-configuration.png" });
  await Promise.all([
    page.waitForEvent("load"),
    page.getByRole("button", { name: "Start new run with these settings" }).click(),
  ]);
  await expect(page.getByRole("button", { name: "Step day" })).toBeEnabled({ timeout: 30_000 });
  const runId = await page.evaluate(() => localStorage.getItem("urban-water-current-run"));
  expect(runId).toBeTruthy();
  const url = `/api/v1/runs/${runId}`;
  const before = await (await page.request.get(url + "/snapshot")).json();

  await page.getByRole("button", { name: "Step day" }).click();
  await page.screenshot({ path: "test-results/phase7-audit-active.png" });
  await expect.poll(async () => (await (await page.request.get(url)).json()).status, { timeout: 45_000 }).toBe("pending_review");
  const pending = await (await page.request.get(url)).json();
  expect((await (await page.request.get(url + "/snapshot")).json()).stocks).toEqual(before.stocks);
  expect(new Set(pending.pending.workflow.messages.map((message: { from_role: string }) => message.from_role))).toEqual(
    new Set(["coordinator", "household", "tanker", "government", "community", "fairness"]),
  );

  await page.getByRole("button", { name: "Operations" }).click();
  await page.getByRole("tab", { name: "agents" }).click();
  await expect(page.locator(".messageRecord")).toHaveCount(pending.pending.workflow.messages.length, { timeout: 30_000 });
  await page.screenshot({ path: "test-results/phase7-audit-agents.png" });
  await page.getByRole("tab", { name: "supervisor" }).click();
  await expect(page.getByRole("button", { name: "Approve and execute" })).toBeEnabled();
  await page.screenshot({ path: "test-results/phase7-audit-review.png" });

  await page.getByRole("button", { name: "Approve and execute" }).click();
  await expect.poll(async () => (await (await page.request.get(url)).json()).day, { timeout: 30_000 }).toBe(1);
  const after = await (await page.request.get(url + "/snapshot")).json();
  expect(after.latest.transfers.length).toBeGreaterThan(0);
  expect(Object.keys(after.latest.tanker_routes).length).toBeGreaterThan(0);
  expect(after.metrics.water_balance_residual_l).toBe(0);
  await expect(page.locator(".deliveryBanner")).toContainText("Day 1 committed");
  await page.getByRole("button", { name: "Operations" }).click();
  await page.screenshot({ path: "test-results/phase7-audit-delivery-start.png" });
  await page.waitForTimeout(1800);
  await page.screenshot({ path: "test-results/phase7-audit-delivery-progress.png" });

  const home = after.latest.transfers.find((item: { destination: string }) => item.destination.startsWith("HH-"))?.destination;
  expect(home).toBeTruthy();
  await page.getByPlaceholder("Search household ID").fill(home);
  await page.getByPlaceholder("Search household ID").press("Enter");
  await expect(page.locator(".details h2")).toHaveText(home);
  await expect(page.locator(".waterOutcome")).toContainText("consumed");
  await page.screenshot({ path: "test-results/phase7-audit-household.png" });
});
