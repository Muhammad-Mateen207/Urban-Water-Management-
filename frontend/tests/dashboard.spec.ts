import { expect, test } from "@playwright/test";

test("stale API route shows a useful status and automatically recovers", async ({page}) => {
  let stale = true;
  await page.route("**/api/v1/config/capabilities", route => stale
    ? route.fulfill({status:404, contentType:"application/json", body:'{"detail":"Not Found"}'})
    : route.continue());
  const unavailable=page.waitForResponse(r=>r.url().endsWith("/api/v1/config/capabilities") && r.status()===404);
  await page.goto("/");
  await unavailable;
  await expect(page.locator("canvas")).toBeVisible({timeout:15_000});
  await expect(page.getByRole("alert")).toContainText("older build",{timeout:30_000});
  const toast = (await page.locator(".opsToast").boundingBox())!;
  const header = (await page.locator(".appHeader").boundingBox())!;
  expect(toast.y).toBeGreaterThan(header.y + header.height);
  await expect(page.locator(".opsStatus")).toContainText("API unavailable");
  await expect(page.getByRole("button",{name:"Step day"})).toBeDisabled();
  stale = false;
  await expect(page.getByRole("button",{name:"Step day"})).toBeEnabled({timeout:30_000});
  await expect(page.locator(".opsStatus")).toContainText("Day 0");
  await expect(page.locator(".opsToast")).toHaveCount(0);
});

test("header dock and viewport controls remain usable at desktop and narrow widths", async ({page}) => {
  await page.goto("/");
  await expect(page.getByRole("button",{name:"Step day"})).toBeEnabled({timeout:30_000});
  for (const [width,height] of [[1440,900],[768,900],[390,844],[320,640]] as const) {
    await page.setViewportSize({width,height});
    const header = (await page.locator(".appHeader").boundingBox())!;
    const canvas = (await page.locator("canvas").boundingBox())!;
    const views = (await page.locator(".styleTools").boundingBox())!;
    const dock = (await page.locator(".opsBar").boundingBox())!;
    expect(canvas.y).toBeGreaterThanOrEqual(header.y + header.height - 1);
    expect(views.y + views.height).toBeLessThanOrEqual(header.y + header.height + 1);
    expect(dock.y + dock.height).toBeLessThanOrEqual(header.y + header.height + 1);
    expect(views.x + views.width).toBeLessThanOrEqual(dock.x + 1);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    await expect(page.getByRole("button",{name:"Operations"})).toBeInViewport();
    await page.getByRole("button",{name:"Operations"}).click();
    await expect(page.getByRole("tab",{name:"overview"})).toBeVisible();
    const panel = (await page.locator(".opsPanel").boundingBox())!;
    const playback = (await page.locator(".cityBar").boundingBox())!;
    expect(panel.y + panel.height).toBeLessThanOrEqual(playback.y);
    expect(panel.x).toBeGreaterThanOrEqual(0);
    expect(panel.x + panel.width).toBeLessThanOrEqual(width + 1);
    await page.getByRole("button",{name:"Operations"}).click();
  }
  await page.getByRole("button",{name:"Pause"}).click();
  await expect(page.getByRole("button",{name:"Step day"})).toBeDisabled();
  await expect(page.locator(".opsStatus")).toContainText("paused");
  await page.getByRole("button",{name:"Resume"}).click();
  await expect(page.getByRole("button",{name:"Step day"})).toBeEnabled();
});
