// A fresh browser session per attempt. Only the proxy origin is permitted.
const http = require("node:http");
const {chromium} = require("playwright-core");
const origin = "http://proxy:8080";
const credentials = {email: "forge-journey@example.com", password: process.env.JOURNEY_PASSWORD};
const key = "forge-journey-v1";
let last, stage;
let registered = false, lastSuccess = false;
let successes = 0, failures = 0;

async function check() {
  stage = "browser";
  const browser = await chromium.launch({
    executablePath: "/usr/bin/chromium", timeout: 10000,
    args: ["--disable-background-networking", "--disable-dev-shm-usage",
           "--unsafely-treat-insecure-origin-as-secure=" + origin]
  });
  try {
    const page = await browser.newPage({serviceWorkers: "block"});
    page.setDefaultTimeout(7000);
    await page.route("**/*", route => {
      const request = route.request();
      if (new URL(request.url()).origin !== origin) return route.abort();
      // Fail closed if Studio ever stops sending the bounded key.
      if (request.method() === "POST" && request.url() === origin + "/api/generate" &&
          request.headers()["idempotency-key"] !== key) return route.abort();
      return route.continue();
    });
    await page.addInitScript(k => {crypto.randomUUID = () => k;}, key);
    stage = "studio";
    if ((await page.goto(origin + "/studio")).status() !== 200) throw Error();
    stage = "authentication";
    if (!registered) {
      const register = await page.request.post(origin + "/api/auth/register",
        {data: credentials, maxRedirects: 0, timeout: 7000});
      if (register.status() !== 200) throw Error();
      registered = true;
    }
    await page.fill("[name=email]", credentials.email);
    await page.fill("[name=password]", credentials.password);
    await page.click("button[value=login]");
    await page.waitForSelector("#dashboard");
    stage = "submission";
    await page.fill("#prompt", "Synthetic local observability check");
    const [response] = await Promise.all([
      page.waitForResponse(r => r.url() === origin + "/api/generate" && r.request().method() === "POST"),
      page.click("#generate button")
    ]);
    if (response.status() !== 202) throw Error();
    stage = "tracking";
    const job = await response.json();
    if (!/^[0-9a-f-]{36}$/.test(job.job_id) || job.status_url !== "/api/jobs/" + job.job_id) throw Error();
    const result = await page.request.get(origin + job.status_url, {
      headers: {Authorization: await response.request().headerValue("authorization")},
      maxRedirects: 0, timeout: 7000
    });
    if (result.status() !== 200 || (await result.json()).id !== job.job_id) throw Error();
    stage = "tracked";
  } finally {
    await browser.close();
  }
}

async function run() {
  const start = Date.now();
  try {
    await check();
    successes++;
  } catch {
    failures++;
    if (stage === "tracked") stage = "browser";
  }
  lastSuccess = stage === "tracked";
  last = Date.now() / 1000;
  console.log(JSON.stringify({timestamp: new Date().toISOString(), service: "journey",
    level: stage === "tracked" ? "INFO" : "ERROR", event: "journey", stage, duration_ms: Date.now()-start}));
  setTimeout(run, 20000);
}

http.createServer((req, res) => {
  if (req.url !== "/metrics") return res.writeHead(404).end();
  res.setHeader("Content-Type", "text/plain; version=0.0.4");
  res.end("# TYPE forge_journey_checks_total counter\n" +
    'forge_journey_checks_total{result="success"} ' + successes + "\n" +
    'forge_journey_checks_total{result="failure"} ' + failures + "\n" +
    (last ? "# TYPE forge_journey_success gauge\nforge_journey_success " + Number(lastSuccess) +
      "\n# TYPE forge_journey_last_check_seconds gauge\nforge_journey_last_check_seconds " + last + "\n" : ""));
}).listen(9102);
run();
