// Run with local Chrome and playwright-core. No request bodies, URLs with queries or headers logged.
const {chromium} = require("playwright-core");
const {randomBytes} = require("node:crypto");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const origin = "http://127.0.0.1:8000";
const after = !process.argv.includes("--observe");
const credentials = {email: "studio-" + randomBytes(8).toString("hex") + "@example.com",
  password: randomBytes(24).toString("hex")};

async function inspect(browser) {
  const context = await browser.newContext({viewport:{width:1280,height:900}});
  let offsite = false;
  await context.route("**/*", route => {
    if (new URL(route.request().url()).origin === origin) return route.continue();
    offsite = true;
    return route.abort();
  });
  const page = await context.newPage();
  const responses = [];
  page.on("response", response => responses.push(response));
  page.setDefaultTimeout(10000);
  console.log(new Date().toISOString(), "Chrome /studio");
  const headers = (await page.goto(origin + "/studio")).headers();
  const csp = headers["content-security-policy"] || "absent";
  console.log("CSP", csp);
  for (const name of ["x-content-type-options", "x-frame-options", "referrer-policy"])
    console.log(name, headers[name]);
  const fallback = await browser.newPage({javaScriptEnabled:false});
  await fallback.goto(origin + "/studio");
  const method = await fallback.locator("#access").getAttribute("method") || "GET (HTML default)";
  const disabled = await fallback.locator("[name=password]").isDisabled();
  console.log("Without JavaScript, form method", method, "password input disabled", disabled);
  await fallback.close();
  if (after) {
    assert.equal(method,"post");
    assert(disabled && csp.includes("form-action 'none'") && csp.includes("connect-src 'self'"));
  }
  for (const name of ["email","password"]) await page.fill('[name="' + name + '"]', credentials[name]);
  await page.click("button[value=register]");
  await page.waitForSelector("#dashboard");
  const reg = responses.find(r => r.url() === origin + "/api/auth/register");
  const duplicate = await page.request.post(origin + "/api/auth/register",
    {data:credentials, maxRedirects:0});
  const same = reg.status() === duplicate.status() && await reg.text() === await duplicate.text();
  console.log("New registration", reg.status(), "same account", duplicate.status(), "identical status and body", same);
  if (after) assert(same && reg.status() === 200);
  assert.equal(await page.innerText("#available"), "100");
  const storage = await page.evaluate(() => [localStorage.length,sessionStorage.length]);
  assert(storage.every(n => !n) && !(await context.cookies()).length);
  const login = responses.find(r => r.url() === origin + "/api/auth/login");
  const token = (await login.json()).access_token;
  assert(token && login.headers()["cache-control"] === "no-store");
  await page.click("#logout");
  assert(await page.locator("#dashboard").isHidden());
  assert.equal(await page.textContent("#email"), "");
  await page.reload();
  await page.waitForSelector("#access");
  assert(await page.locator("#dashboard").isHidden());
  console.log("PASS memory-only sign-in, empty local/session storage and cookies, logout and reload");
  const paths = new Set();
  for (const response of responses) {
    const req = response.request();
    const url = new URL(req.url());
    assert(url.origin === origin && ![credentials.password,token].some(v => req.url().includes(v)));
    paths.add(req.method() + " " + url.pathname + " " + response.status());
    if (url.pathname.startsWith("/api/")) {
      assert.equal(response.headers()["cache-control"], "no-store");
      continue;
    }
    if (["/studio","/studio.js","/style.css","/status.js"].includes(url.pathname)) {
      const asset = await context.request.get(response.url(), {maxRedirects:0});
      const source = await asset.text();
      const filename = url.pathname === "/studio" ? "/index.html" : url.pathname;
      assert(source === fs.readFileSync("frontend" + filename, "utf8"));
      assert(!/postgres(ql)?:\/\/|redis:\/\/|JWT_SECRET|_PASSWORD|:9090|:6379|:5432|:910[012]|Bearer eyJ|\.innerHTML\s*=/.test(source));
    }
  }
  assert(!offsite);
  console.log([...paths].sort().join("\n"));
  console.log("PASS same origin, served assets match source, sampled exposure checks");
}

(async () => {
  const browser = await chromium.launch({channel:"chrome",args:["--disable-background-networking"]});
  try { await inspect(browser); } finally { await browser.close(); }
})().catch(e => {
  console.error("Studio check failed",e.name,e.stack.split("\n").find(l => l.includes("studio-check.cjs:")));
  process.exitCode = 1;
});
