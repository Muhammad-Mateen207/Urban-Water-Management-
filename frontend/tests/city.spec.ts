import { expect, test, type Page } from "@playwright/test";
import type { Snapshot } from "../src/api/snapshot";

const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true });
async function openMap(page: Page) {
  await page.goto("/");
  await expect(page.locator("canvas")).toBeVisible({ timeout: 15000 });
  await expect(page.locator(".marker").first()).toHaveAttribute("style", /left:/, {timeout:30000});
}

test("city opens with locally served assets and a synthetic population", async ({page}) => {
  const errors: string[] = [];
  page.on("pageerror", err => errors.push(err.message));
  page.on("console", msg => { if (msg.type() === "error") errors.push(msg.text()); });
  page.on("request", req => {
    if (new URL(req.url()).hostname !== "127.0.0.1") errors.push(req.url());
  });
  const data: Snapshot = await (await page.request.get("/api/v1/snapshot")).json();
  await openMap(page);
  await expect(page.locator(".stats strong")).toHaveText(["100", String(data.households.reduce((n,h) => n+h.occupants,0))]);
  await expect(page.locator(".zone")).toHaveCount(3);
  await button(page, "City guide").click();
  await expect(page.getByRole("dialog")).toContainText("synthetic Day 0 snapshot");
  await button(page, "Close guide").click();
  await expect(page.locator(".location").first()).toContainText("Coastal City");
  for (const [zone, count] of [["E-9", 34], ["F-11", 33], ["I-8", 33]] as const) {
    await button(page, "Focus " + zone).click();
    await expect(page.getByRole("status")).toContainText(zone);
    await expect(page.getByRole("status")).toContainText(count + " houses highlighted");
    await button(page, "Clear zone highlight").click();
  }
  expect(await page.locator(".panel").evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
  await page.screenshot({path: "test-results/overview.png"});
  await button(page, "Golden hour").click();
  await expect(button(page,"Daylight")).toBeVisible();
  await page.screenshot({path: "test-results/golden.png"});
  await button(page,"Daylight").click();
  await expect(button(page, "Golden hour")).toBeVisible();
  const city = button(page, "F-11");
  const initial = (await city.boundingBox())!.x;
  await button(page, "Auto orbit").click();
  await expect.poll(async () => Math.abs((await city.boundingBox())!.x - initial)).toBeGreaterThan(5);
  await button(page, "Pause orbit").click();
  await expect(button(page, "Auto orbit")).toHaveAttribute("aria-pressed","false");
  expect(errors).toEqual([]);
});

test("ray-pick every roof and compare all 100 profiles with FastAPI", async ({page}) => {
  test.setTimeout(300_000);
  const data: Snapshot = await (await page.request.get("/api/v1/snapshot")).json();
  await openMap(page);
  await button(page, "Top view").click();
  await button(page, "Zone labels").click();
  const canvas = (await page.locator("canvas").boundingBox())!;
  // North-up orthographic overview. Click actual WebGL coordinates, without search or DOM proxies.
  const pixels = Math.min((canvas.width - 270) / 208, (canvas.height - 96) / 188);
  const visited = new Set();
  for (const home of data.households) {
    await page.mouse.click(canvas.x + (canvas.width + 270) / 2 + home.x * pixels,
      canvas.y + canvas.height / 2 - 10 + home.z * pixels);
    const details = page.locator(".details");
    await expect(details.locator("h2")).toHaveText(home.id);
    await expect(details.locator(".location")).toHaveText(home.zone);
    await expect(details.locator("dd")).toHaveText([String(home.occupants), home.income_group,
      "PKR " + home.daily_income_paisa / 100, "PKR " + home.water_budget_paisa / 100,
      home.essential_l_per_person + " L"]);
    await expect(details.locator("progress")).toHaveAttribute("value", String(home.opening_stock_l));
    await expect(details.locator("progress")).toHaveAttribute("max", String(home.storage_capacity_l));
    visited.add(home.id);
    if (visited.size === 1) await page.screenshot({ path: "test-results/selected.png" });
  }
  expect(visited.size).toBe(100);
});

test("camera gestures, reset, zone focus, search and reload", async ({page}) => {
  await openMap(page);
  const marker = button(page, "E-9");
  const start = (await marker.boundingBox())!;
  const position = async () => (await marker.boundingBox())!;
  await page.mouse.move(850, 500);
  await page.mouse.down();
  await page.mouse.move(945, 480, {steps: 3});
  await page.mouse.up();
  await expect.poll(async () => Math.abs((await position()).x - start.x)).toBeGreaterThan(10);
  const rotated = await position();
  await page.mouse.down({button:"right"});
  await page.mouse.move(885, 480, {steps: 3});
  await page.mouse.up({button:"right"});
  await expect.poll(async () => Math.abs((await position()).x - rotated.x)).toBeGreaterThan(30);
  const panned = await position();
  await page.mouse.wheel(0, -180);
  await expect.poll(async () => Math.abs((await position()).x - panned.x)).toBeGreaterThan(1);
  await button(page, "Reset view").click();
  await expect.poll(async () => Math.abs((await position()).x - start.x)).toBeLessThan(1);
  await button(page, "Focus E-9").click();
  await expect(page.getByRole("status")).toContainText("34 houses highlighted");
  await expect(page.locator("main canvas")).toBeVisible();
  await expect(page.locator("main")).not.toHaveAttribute("data-moving","true");
  await expect.poll(async () => Math.abs((await position()).x - start.x)).toBeGreaterThan(20);
  const search = page.getByPlaceholder("Search household ID");
  await search.fill("hh-027");
  await search.press("Enter");
  await expect(page.locator(".details h2")).toHaveText("HH-027");
  await expect(page.locator("main")).not.toHaveAttribute("data-moving","true");
  await expect(page.locator(".pin")).toBeInViewport();
  await page.screenshot({ path:"test-results/focus.png" });
  await button(page, "Golden hour").click();
  await expect(page.locator(".details h2")).toHaveText("HH-027");
  await page.screenshot({ path:"test-results/focus-golden.png" });
  await page.reload();
  await expect(page.locator(".stats strong").first()).toHaveText("100");
});

test("snapshot failure and recovery", async ({page}) => {
  await page.route("**/api/v1/snapshot", route => route.abort(), {times: 1});
  await page.goto("/");
  await expect(page.getByRole("alert")).toContainText("City unavailable");
  await button(page,"Try again").click();
  await expect(page.locator("canvas")).toBeVisible();
  await page.goto("/?seed=-1");
  await expect(page.getByRole("alert")).toContainText("seed between");
});

test("narrow layouts and touch inspection", async ({browser}) => {
  const page = await browser.newPage({hasTouch:true, viewport:{width:320,height:640}});
  try {
    await openMap(page);
    for (const [width, height] of [[320,640],[390,844],[768,1024],[1024,768]] as const) {
      await page.setViewportSize({width,height});
      await expect(page.locator("canvas")).toHaveJSProperty("clientWidth",width);
      await expect(button(page,"Reset view")).toBeInViewport({ratio:1});
      await page.screenshot({path:"test-results/view-" + width + ".png"});
    }
    await page.setViewportSize({width:390,height:844});
    await button(page,"Top view").tap();
    await button(page,"Zone labels").tap();
    const canvas = (await page.locator("canvas").boundingBox())!;
    const data: Snapshot = await (await page.request.get("/api/v1/snapshot")).json();
    const first = data.households[0]!;
    await page.touchscreen.tap(canvas.width/2 + first.x * canvas.width/208,
      canvas.y + canvas.height/2 + 20 + first.z * canvas.width/208);
    await expect(page.locator(".details h2")).toHaveText(first.id);
    await button(page,"Hide panel").tap();
    await button(page,"Reset view").tap();
    await button(page,"City overview").tap();
    expect(await page.locator(".panel").evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
    await page.getByPlaceholder("Search household ID").fill("HH-100");
    await page.locator(".results button").tap();
    await button(page,"HH-100").tap();
    await expect(page.locator(".details h2")).toHaveText("HH-100");
  } finally { await page.close(); }
});
