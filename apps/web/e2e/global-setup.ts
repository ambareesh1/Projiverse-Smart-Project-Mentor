/**
 * Waits for Docker Compose stack (API + web) before Playwright tests run.
 */
export default async function globalSetup(): Promise<void> {
  const apiBase = process.env.E2E_API_BASE_URL ?? "http://localhost:8000";
  const webBase = process.env.E2E_WEB_BASE_URL ?? "http://localhost:3000";
  const maxAttempts = 60;
  const delayMs = 2_000;

  for (let attempt = 1; attempt <= maxAttempts; attempt += 1) {
    try {
      const [apiHealth, webHealth] = await Promise.all([
        fetch(`${apiBase}/health`),
        fetch(webBase),
      ]);
      if (apiHealth.ok && webHealth.ok) {
        return;
      }
    } catch {
      // stack still starting
    }
    await new Promise((resolve) => setTimeout(resolve, delayMs));
  }

  throw new Error(
    `Stack not ready after ${maxAttempts} attempts. ` +
      `Ensure \`make stack-up-e2e\` is running (API: ${apiBase}, web: ${webBase}).`,
  );
}
