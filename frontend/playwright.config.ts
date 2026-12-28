import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  testMatch: "**/*.spec.ts",
  timeout: 180_000,
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:8791",
    channel: "chrome",
    viewport: { width: 1440, height: 900 },
    launchOptions: process.env.UWI_NATIVE_GPU==="1" ? {} : { args: ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"] },
    screenshot: "only-on-failure",
  },
  webServer: {
    env: { UWI_BROWSER_TEST: "1" },
    command: "..\\backend\\.venv\\Scripts\\python.exe ..\\scripts\\present.py --test",
    url: "http://127.0.0.1:8791/api/v1/health",
    timeout: 45_000,
  },
});
