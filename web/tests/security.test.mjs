// Checks for the site password gate, the Host allowlist (web/proxy.ts), redirect and link targets
// (web/lib/safe-url.ts) and CSV cells (web/lib/overrides.ts). Run: npm test. Node 22.18 or later runs the .ts
// files directly.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { registerHooks } from "node:module";
import { test } from "node:test";

// The app's imports leave out file extensions (Next.js fills them in); add them for Node.
registerHooks({
  resolve(spec, ctx, next) {
    try {
      return next(spec, ctx);
    } catch (e) {
      if (/^[a-z@]/i.test(spec) && !spec.includes(":")) return next(`${spec}.js`, ctx);
      if (spec.startsWith(".")) return next(`${spec}.ts`, ctx);
      throw e;
    }
  },
});

const PASSWORD = "correct horse battery staple";
process.env.SITE_PASSWORD = PASSWORD;
process.env.ENGINE_SHARED_SECRET = "test-secret";
process.env.APP_ORIGINS = "my-pc.tail1234.ts.net";
const { NextRequest } = await import("next/server");
const { localPath, webUrl } = await import("../lib/safe-url.ts");
const { csvCell } = await import("../lib/overrides.ts");

let run = 0;
/** A fresh copy of proxy.ts, so each test starts with no wrong-password counts. */
async function freshProxy() {
  return (await import(`../proxy.ts?run=${++run}`)).proxy;
}

function request(path, { method = "GET", host = "127.0.0.1:3000", headers = {}, form } = {}) {
  const init = { method, headers: { host, ...headers } };
  if (form) {
    init.body = new URLSearchParams(form);
    init.headers["content-type"] = "application/x-www-form-urlencoded";
  }
  return new NextRequest(`http://127.0.0.1:3000${path}`, init);
}

const unlock = (password, opts = {}) =>
  request("/unlock", { method: "POST", form: { password, next: opts.next ?? "/" }, ...opts });

test("redirect targets must stay on this site", () => {
  for (const bad of ["//evil.example", "/\\evil.example", "/\t/evil.example", "https://evil.example", "javascript:alert(1)", "deals", "", null]) {
    assert.equal(localPath(bad), null, JSON.stringify(bad));
  }
  assert.equal(localPath("/parcels/16121020310000/feasibility?exit=hold#b"), "/parcels/16121020310000/feasibility?exit=hold#b");
});

test("links from data must be http or https", () => {
  for (const bad of ["javascript:alert(1)", " javascript:alert(1)", "data:text/html,<script>1</script>", "/relative", "", null, 7]) {
    assert.equal(webUrl(bad), null, JSON.stringify(bad));
  }
  assert.equal(webUrl("https://www.chicago.gov/apply?id=1"), "https://www.chicago.gov/apply?id=1");
});

test("CSV cells can't run spreadsheet formulas", () => {
  assert.equal(csvCell('=HYPERLINK("http://evil.example")'), `"'=HYPERLINK(""http://evil.example"")"`);
  assert.equal(csvCell("@SUM(A1)"), "'@SUM(A1)");
  assert.equal(csvCell("-2+3"), "'-2+3");
  assert.equal(csvCell("	x"), "'	x");
  assert.equal(csvCell(-275000), "-275000");
  assert.equal(csvCell("Humboldt Park"), "Humboldt Park");
});

test("unknown Host is refused on API routes and pages", async () => {
  const proxy = await freshProxy();
  for (const path of ["/api/lots", "/api/deals", "/", "/unlock"]) {
    assert.equal((await proxy(request(path, { host: "evil.example" }))).status, 421, path);
    assert.equal((await proxy(request(path, { host: "evil.example:3000" }))).status, 421, path);
  }
  for (const host of ["127.0.0.1:3000", "localhost:3000", "[::1]:3000", "my-pc.tail1234.ts.net"]) {
    assert.notEqual((await proxy(request("/api/lots", { host }))).status, 421, host);
  }
  // Fly's health check uses the machine's private address.
  assert.notEqual((await proxy(request("/api/health", { host: "172.19.0.2:3000" }))).status, 421);
});

test("5 wrong passwords from one client, then 429 even for the right one", async () => {
  const proxy = await freshProxy();
  const from = (ip) => ({ headers: { "x-forwarded-for": ip } });
  for (let i = 0; i < 5; i++) assert.equal((await proxy(unlock("nope", from("203.0.113.9")))).status, 401);
  const locked = await proxy(unlock(PASSWORD, from("203.0.113.9")));
  assert.equal(locked.status, 429);
  assert.equal(locked.headers.get("retry-after"), "900");
  // A forged earlier x-forwarded-for entry doesn't give a new allowance: the last entry is the client.
  assert.equal((await proxy(unlock("nope", from("1.2.3.4, 203.0.113.9")))).status, 429);
  // Another client still gets its own tries.
  assert.equal((await proxy(unlock(PASSWORD, from("198.51.100.7")))).status, 303);
});

test("50 wrong passwords in all lock the page for everyone", async () => {
  const proxy = await freshProxy();
  let wrong = 0;
  for (let i = 0; i < 60; i++) {
    const res = await proxy(unlock("nope", { headers: { "x-forwarded-for": `10.0.${i}.1` } }));
    if (res.status === 401) wrong++;
    else assert.equal(res.status, 429);
  }
  assert.equal(wrong, 50);
  assert.equal((await proxy(unlock(PASSWORD, { headers: { "x-forwarded-for": "10.9.9.9" } }))).status, 429);
});

test("unlock never redirects to another site", async () => {
  const proxy = await freshProxy();
  for (const next of ["/\\evil.example", "/\t/evil.example", "//evil.example", "https://evil.example/"]) {
    const res = await proxy(unlock(PASSWORD, { next }));
    assert.equal(res.status, 303);
    const to = new URL(res.headers.get("location"));
    assert.ok(["127.0.0.1:3000", "localhost:3000"].includes(to.host) && to.pathname === "/", `${next} -> ${to}`);
  }
  const to = new URL((await proxy(unlock(PASSWORD, { next: "/deals?stage=lead" }))).headers.get("location"));
  assert.equal(to.pathname + to.search, "/deals?stage=lead");
});

test("gate cookie is Secure over the internet and can't be made from a guessed password", async () => {
  const proxy = await freshProxy();
  const local = await proxy(unlock(PASSWORD));
  assert.doesNotMatch(local.headers.get("set-cookie"), /secure/i);
  const shared = await proxy(unlock(PASSWORD, { host: "my-pc.tail1234.ts.net" }));
  assert.match(shared.headers.get("set-cookie"), /secure/i);

  const cookie = /x25_gate=([0-9a-f]+)/.exec(local.headers.get("set-cookie"))[1];
  const withCookie = (value) => request("/api/lots", { headers: { cookie: `x25_gate=${value}` } });
  assert.notEqual((await proxy(withCookie(cookie))).status, 401);
  // desktop/src/main.js unlockOwnWindow makes the same value for the program's own window.
  assert.equal(cookie, createHash("sha256").update(`x25-gate:test-secret:${PASSWORD}`).digest("hex"));
  // The old cookie was sha256 of the password alone, so anyone could compute it for each guess.
  const guessable = createHash("sha256").update(`x25-gate:${PASSWORD}`).digest("hex");
  assert.equal((await proxy(withCookie(guessable))).status, 401);
});
