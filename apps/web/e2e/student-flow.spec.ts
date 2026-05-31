/**
 * Playwright E2E — student full-stack journey against Docker Compose.
 *
 * Prerequisites:
 *   make stack-up-e2e          # postgres + redis + api (AI_MOCK_MODE) + web
 *   cd apps/web && npm run test:e2e
 *
 * See docs/e2e-test-plan.md
 */

import path from "node:path";

import { test, expect } from "@playwright/test";

const FIXTURE_ZIP = path.join(__dirname, "fixtures", "shop-demo.zip");

test.describe.configure({ mode: "serial" });

test.describe("Student React + FastAPI + PostgreSQL journey", () => {
  let projectId: string;

  test("E2E-01: upload sample ZIP and reach processing page", async ({ page }) => {
    await page.goto("/projects/new");
    await expect(page.getByRole("heading", { name: /upload your project/i })).toBeVisible();

    await page.locator('input[type="file"]').setInputFiles(FIXTURE_ZIP);
    await expect(page.getByText(/shop-demo\.zip/i)).toBeVisible();

    await page.getByRole("button", { name: /upload & analyze/i }).click();
    await page.waitForURL(/\/projects\/[0-9a-f-]+\/processing/, { timeout: 60_000 });

    const match = page.url().match(/\/projects\/([0-9a-f-]+)\/processing/);
    expect(match).not.toBeNull();
    projectId = match![1];
  });

  test("E2E-02: processing completes with learn CTA", async ({ page }) => {
    test.skip(!projectId, "Requires project from upload step");

    await page.goto(`/projects/${projectId}/processing`);
    await expect(page.getByRole("heading", { name: /your project is ready/i })).toBeVisible({
      timeout: 180_000,
    });
    await expect(page.getByRole("link", { name: /start learning/i })).toBeVisible();
  });

  test("E2E-03: learn page shows core sections", async ({ page }) => {
    test.skip(!projectId, "Requires completed project");

    await page.goto(`/projects/${projectId}/learn`);
    await expect(page.getByRole("navigation", { name: /learning sections/i })).toBeVisible({
      timeout: 30_000,
    });

    for (const label of ["Overview", "Frontend", "Backend", "Database"]) {
      await expect(
        page.getByRole("navigation", { name: /learning sections/i }).getByText(label, {
          exact: true,
        }),
      ).toBeVisible();
    }
  });

  test("E2E-05: ask how frontend talks to backend", async ({ page }) => {
    test.skip(!projectId, "Requires completed project");

    await page.goto(`/projects/${projectId}/ask`);
    await page
      .getByPlaceholder(/example: explain login flow/i)
      .fill("Explain how frontend talks to backend");
    await page.getByRole("button", { name: /^ask$/i }).click();

    await expect(page.getByText(/frontend|fetch|api|backend|mock answer/i)).toBeVisible({
      timeout: 60_000,
    });
  });
});

test.describe("Failure UX", () => {
  test("shows validation error for non-ZIP upload", async ({ page }) => {
    await page.goto("/projects/new");
    await page.locator('input[type="file"]').setInputFiles({
      name: "readme.txt",
      mimeType: "text/plain",
      buffer: Buffer.from("not a zip"),
    });
    await expect(page.getByText(/\.zip|zip only|invalid/i)).toBeVisible();
  });
});
