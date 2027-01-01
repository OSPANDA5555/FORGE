const indicator = document.querySelector("#status");

async function checkHealth() {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 4000);
  let healthy = false;
  try {
    const response = await fetch("/health", {
      cache: "no-store",
      signal: controller.signal,
    });
    const body = await response.json();
    healthy = response.ok && body.status === "ok" && body.scope === "application";
  } catch {
    // Network errors, timeouts and malformed responses all fail the check.
  } finally {
    clearTimeout(timer);
    indicator.dataset.state = healthy ? "ok" : "error";
    indicator.textContent = healthy ? "API online" : "API unavailable";
    setTimeout(checkHealth, 10000);
  }
}

checkHealth();
