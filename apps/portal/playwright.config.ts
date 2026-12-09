import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 45_000,
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: process.env.PORTAL_BASE_URL ?? "http://127.0.0.1:3000",
    channel: "msedge",
    headless: true,
    trace: "retain-on-failure",
  },
});
